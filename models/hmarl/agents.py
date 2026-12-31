"""Hierarchical multi-agent PPO for SFC orchestration.

  Meta agent (one per site, acts every `meta_interval` bins)
      chooses slice priority when cores run short (6 orders) x placement (pack / spread)
  Worker agents (one per slice, act every bin; shared weights + slice id)
      adjust the tuned rule's replica target by -2..+2

Workers earn their own slice's cost plus the shared server cost, the meta agent the
whole site's cost. The reward is
the cost saved against the tuned rule running side by side on the SAME traffic, so
0 means "as good as the rule". The twin does not depend on the agent's actions, so it
only removes traffic noise from the reward; it does not change the optimal policy.
"""
import numpy as np
import torch
import torch.nn as nn

from models.baselines.controllers import rollout, rule_target
from models.hmarl.sfc_env import NUM_META, PRIORITIES, SFCEnv
from utils.common import BINS_PER_DAY, seed_everything


def mlp(i, h, o, gain):
    net = nn.Sequential(nn.Linear(i, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh(), nn.Linear(h, o))
    nn.init.orthogonal_(net[-1].weight, gain)
    nn.init.zeros_(net[-1].bias)
    return net


class ActorCritic(nn.Module):
    def __init__(self, obs, hidden, actions, default, bias):
        super().__init__()
        self.pi, self.v = mlp(obs, hidden, actions, 0.01), mlp(obs, hidden, 1, 1.0)
        with torch.no_grad():
            self.pi[-1].bias[default] = bias          # start close to the rule

    def forward(self, x):
        return torch.distributions.Categorical(logits=self.pi(x)), self.v(x).squeeze(-1)


def gae(reward, value, last_value, gamma, lam):
    """Generalised advantage estimation over axis 0 (episodes are truncated, not ended)."""
    adv, run, nxt = np.zeros_like(reward), 0.0, last_value
    for t in reversed(range(len(reward))):
        run = reward[t] + gamma * nxt - value[t] + gamma * lam * run
        adv[t], nxt = run, value[t]
    return adv


class HMARL:
    def __init__(self, cfg, rule, rule_meta, use_meta=True):
        self.cfg, self.h, self.rule, self.use_meta = cfg, cfg["hmarl"], np.asarray(rule, float), use_meta
        self.rule_meta = int(rule_meta)
        self.offsets = np.array(self.h["offsets"])
        d = cfg["orchestration"]["provision_delay"]
        own, site, plan, S = 8 + 2 * d, 4, 4, 3
        self.worker = ActorCritic(own + site + plan + S, self.h["hidden"], len(self.offsets), int(np.argmin(abs(self.offsets))), self.h["rule_bias"])
        self.meta = ActorCritic(S * own + site, self.h["hidden"], NUM_META, self.rule_meta, self.h["rule_bias"] + 1)

    # ---- observations ----------------------------------------------------
    def local_obs(self, env, fc):
        """-> rule target (B, S), per-slice features (B, S, own), site features (B, 4)."""
        t, s = env.t, env.site
        mu, sd = fc.mu[t, s, :, :env.delay], fc.sigma[t, s, :, :env.delay]
        exact = (mu + self.rule[0][:, None] * sd).max(-1) / (self.rule[1] * env.rho_max)
        base = np.maximum(1, np.ceil(exact - 1e-6))
        past = [env.demand[t - i, s] / 4 for i in range(3)]
        own = np.stack([*past, env.ready / 4, env.total / 4, base / 4, (base - env.total) / 2, (base - exact) * 2], -1)
        own = np.concatenate([own, mu / 4, sd], -1)
        ang = 2 * np.pi * (t % BINS_PER_DAY) / BINS_PER_DAY
        site = np.stack([np.sin(ang), np.cos(ang), 1 - env.used.mean(1) / env.cores, (env.used > 0).mean(1)], -1)
        return base, own, site

    @staticmethod
    def worker_obs(own, site, meta):
        """Adds site state, the meta agent's current plan and the slice id."""
        B, S, _ = own.shape
        rank = np.argsort(PRIORITIES[meta // 2], 1)                    # 0 = served first
        plan = np.concatenate([np.eye(3)[rank], np.repeat((meta % 2)[:, None, None], S, 1)], -1)
        x = [own, np.repeat(site[:, None], S, 1), plan, np.broadcast_to(np.eye(S), (B, S, S))]
        return torch.as_tensor(np.concatenate(x, -1), dtype=torch.float32)

    @staticmethod
    def meta_obs(own, site):
        return torch.as_tensor(np.concatenate([own.reshape(len(own), -1), site], -1), dtype=torch.float32)

    # ---- acting ----------------------------------------------------------
    def policy(self, fc):
        """Greedy policy for evaluation."""
        state = {"i": 0, "meta": None, "off": None}

        @torch.no_grad()
        def act(env):
            base, own, site = self.local_obs(env, fc)
            if state["i"] % self.h["meta_interval"] == 0:
                state["meta"] = (self.meta(self.meta_obs(own, site))[0].probs.argmax(-1).numpy()
                                 if self.use_meta else np.full(env.B, self.rule_meta))
            if state["i"] % self.h["worker_interval"] == 0:
                dist, _ = self.worker(self.worker_obs(own, site, state["meta"]))
                state["off"] = self.offsets[dist.probs.argmax(-1).numpy()]
            state["i"] += 1
            return base + state["off"], state["meta"]
        return act

    # ---- training --------------------------------------------------------
    def train(self, demand, fc, lo, hi, seed, log=print):
        seed_everything(seed)
        h, rng = self.h, np.random.default_rng(seed)
        env, twin = SFCEnv(self.cfg, demand), SFCEnv(self.cfg, demand)
        n, T, K, J = h["num_envs"], h["rollout"], h["meta_interval"], h["worker_interval"]
        assert T % K == 0 and K % J == 0
        params = [*self.worker.parameters(), *self.meta.parameters()]
        opt = torch.optim.Adam(params, lr=h["learning_rate"])
        price = self.cfg["orchestration"]["cost"]["server"]
        history = []
        for up in range(h["updates"]):
            for g in opt.param_groups:
                g["lr"] = h["learning_rate"] * (1 - up / h["updates"])
            if up % h["episode_rollouts"] == 0:                         # long episodes: placement has memory
                span = T * h["episode_rollouts"] + self.cfg["prediction"]["output_window"] + 1
                site, t0 = rng.integers(0, 4, n), rng.integers(lo, hi - span, n)
                env.reset(site, t0)
                twin.reset(site, t0)
            W, M, total = [], [], 0.0                                # worker and meta transitions
            for t in range(T):
                with torch.no_grad():
                    base, own, obs_site = self.local_obs(env, fc)
                    if t % K == 0:
                        mo = self.meta_obs(own, obs_site)
                        dist, v = self.meta(mo)
                        a = dist.sample() if self.use_meta else torch.full((n,), self.rule_meta)
                        meta = a.numpy()
                        M.append([mo, a, dist.log_prob(a), v.numpy(), np.zeros(n)])
                    if t % J == 0:
                        wo = self.worker_obs(own, obs_site, meta)
                        dist, v = self.worker(wo)
                        a = dist.sample()
                        off = self.offsets[a.numpy()]
                        W.append([wo, a, dist.log_prob(a), v.numpy(), np.zeros((n, 3))])
                r = env.step(base + off, meta)
                q = twin.step(np.maximum(1, rule_target(twin, fc, *self.rule)), np.full(n, self.rule_meta))
                saved = q["slice_cost"] - r["slice_cost"]
                server = price * (q["servers"] - r["servers"])
                W[-1][4] += (saved + server[:, None]) / J
                M[-1][4] += (q["cost"] - r["cost"]) / K
                total += float((q["cost"] - r["cost"]).mean()) / T
            with torch.no_grad():
                _, own, site = self.local_obs(env, fc)
                last_w = self.worker(self.worker_obs(own, site, meta))[1].numpy()
                last_m = self.meta(self.meta_obs(own, site))[1].numpy()
            data = [(self.worker, *self._flatten(W, last_w, h["gamma"] ** J))]
            if self.use_meta:
                data.append((self.meta, *self._flatten(M, last_m, h["gamma"] ** K)))
            for _ in range(h["epochs"]):
                for net, obs, act, logp, adv, ret in data:
                    for mb in torch.randperm(len(obs)).chunk(h["minibatches"]):
                        dist, v = net(obs[mb])
                        ratio = (dist.log_prob(act[mb]) - logp[mb]).exp()
                        pg = torch.min(ratio * adv[mb], ratio.clamp(1 - h["clip"], 1 + h["clip"]) * adv[mb]).mean()
                        if up < h["critic_warmup"]:                # fit the critic before moving the policy
                            pg = pg * 0
                        loss = -pg + 0.5 * (v - ret[mb]).pow(2).mean() - h["entropy"] * dist.entropy().mean()
                        opt.zero_grad()
                        loss.backward()
                        nn.utils.clip_grad_norm_(params, 0.5)
                        opt.step()
            history.append(total)
            if (up + 1) % 20 == 0:
                log(f"  seed {seed} update {up + 1:3d}: cost saved vs rule {np.mean(history[-10:]):+.4f}")
        return history

    def _flatten(self, steps, last_value, gamma):
        obs, act, logp, value, reward = zip(*steps)
        value, reward = np.stack(value), np.stack(reward)
        adv = gae(reward, value, last_value, gamma, self.h["gae_lambda"])
        ret = torch.as_tensor(adv + value, dtype=torch.float32).flatten()
        adv = torch.as_tensor(adv, dtype=torch.float32).flatten()
        return (torch.stack(obs).flatten(0, -2), torch.stack(act).flatten(), torch.stack(logp).flatten(),
                (adv - adv.mean()) / (adv.std() + 1e-8), ret)

    def evaluate(self, demand, fc, lo, hi):
        """Same protocol and output layout as controllers.run_rule with n = 1."""
        H = self.cfg["prediction"]["output_window"]
        res = rollout(SFCEnv(self.cfg, demand), self.policy(fc), np.arange(4), np.full(4, lo - 1), hi - lo - H)
        return {a: v[:, None] for a, v in res.items()}

    def state_dict(self):
        return {"worker": self.worker.state_dict(), "meta": self.meta.state_dict(),
                "rule": torch.as_tensor(self.rule), "rule_meta": self.rule_meta, "use_meta": self.use_meta}
