"""Trace-driven edge-site simulator for service function chains (SFCs).

Each site runs one SFC per slice. A chain replica is one instance of every VNF
in the chain; it carries one unit of traffic per bin. Many (site, start time)
pairs are simulated side by side, so every array starts with a batch axis B.

Order of events in one step, starting from the end of bin t:
  1. the controller picks target replicas per slice, plus slice priority and placement;
  2. removals free cores, then additions are placed server by server in priority order.
     Additions hold cores at once but serve traffic only `provision_delay` bins later;
  3. real traffic for bin t+1 arrives. Latency, loss, SLA and cost are measured.
Traffic is never created or destroyed by an action: it is served, or counted as lost.
"""
from itertools import permutations

import numpy as np

from utils.common import SLICES

PRIORITIES = np.array(list(permutations(range(3))))       # 6 slice orders
PACK, SPREAD = 0, 1
NUM_META = len(PRIORITIES) * 2                            # priority order x placement mode


def quantile_factor(vnf, p):
    """Percentile p of a chain's sojourn time, in units of its mean.

    Each VNF is an M/M/1 stage, so its sojourn time is exponential and the chain's is a
    sum of exponentials. That sum is approximated by a gamma with the same mean and
    variance (shape k = mean^2 / var), whose percentile follows Wilson and Hilferty:
    k (1 - 1/(9k) + z sqrt(1/(9k)))^3 for the normal quantile z. vnf: (..., K) mean stage
    times; every stage shares the slice's utilisation, so the factor does not depend on it.
    """
    from statistics import NormalDist
    z = np.vectorize(lambda q: NormalDist().inv_cdf(q / 100))(np.asarray(p, float))
    k = vnf.sum(-1) ** 2 / (vnf ** 2).sum(-1)
    return (1 - 1 / (9 * k) + z * np.sqrt(1 / (9 * k))) ** 3


class SFCEnv:
    def __init__(self, cfg, demand):
        """demand: (time, site, slice) in units of one replica's capacity."""
        o = cfg["orchestration"]
        self.o, self.demand = o, demand
        self.M, self.cores, self.delay = o["servers_per_site"], o["cores_per_server"], o["provision_delay"]
        assert self.delay >= 1
        sl = [o["slices"][s] for s in SLICES]
        self.S, self.K = len(sl), len(sl[0]["vnf_cores"])
        self.need = np.array([s["vnf_cores"] for s in sl])            # (S, K)
        self.ms = np.array([s["vnf_ms"] for s in sl])
        self.bound = np.array([s["latency_ms"] for s in sl])
        self.weight = np.array([s["sla_weight"] for s in sl])
        # Latency SLA on the mean (default) or on a percentile, per slice: latency_percentile: {URLLC: 99}
        pct = o.get("latency_percentile") or {}
        self.pct = np.array([float(pct.get(s, 0)) for s in SLICES])
        self.factor0 = np.where(self.pct > 0, quantile_factor(self.ms, np.maximum(self.pct, 1)), 1.0)
        # Highest utilisation that still meets the latency bound, allowing two hops.
        self.rho_max = 1 - self.factor0 * self.ms.sum(1) / (self.bound - 2 * o["hop_ms"])
        assert (self.rho_max > 0).all(), "a latency bound cannot be met even with no load"

    def reset(self, site, t0):
        self.site, self.t = np.asarray(site), np.array(t0)
        B = self.B = len(self.site)
        self.b = np.arange(B)
        self.place = np.zeros((B, self.M, self.S, self.K), int)
        self.pipe = np.zeros((B, self.S, self.delay), int)             # pipe[..., j]: ready after j+1 more bins
        self.ready = np.zeros((B, self.S), int)
        self.used = np.zeros((B, self.M), int)
        want = np.maximum(1, np.ceil(self.demand[self.t, self.site] / self.rho_max)).astype(int)
        order = np.tile(PRIORITIES[2], (B, 1))                         # URLLC, eMBB, mMTC
        self.ready += self._add(want, order, np.full(B, SPREAD), limit=int(want.max()))

    # ---- placement -------------------------------------------------------
    def _add(self, want, order, mode, limit):
        done = np.zeros((self.B, self.S), int)
        for r in range(self.S):
            s = order[:, r]
            for i in range(limit):
                go = want[self.b, s] > i
                if not go.any():
                    break
                used, picks = self.used.copy(), []
                for k in range(self.K):
                    need = self.need[s, k]
                    fits = used + need[:, None] <= self.cores
                    # pack: fullest server that fits; spread: emptiest server
                    score = np.where(mode[:, None] == PACK, used, -used) + np.where(fits, 0, -10 ** 6)
                    m = score.argmax(1)
                    go &= fits[self.b, m]
                    used[self.b, m] += need
                    picks.append(m)
                g = self.b[go]                                         # all-or-nothing per chain
                self.used[g] = used[g]
                for k, m in enumerate(picks):
                    self.place[g, m[g], s[g], k] += 1
                done[g, s[g]] += 1
        return done

    def _remove(self, count):
        for s in range(self.S):
            for i in range(count[:, s].max(initial=0)):
                g = self.b[count[:, s] > i]
                # cancel the newest booting replica first, then a ready one
                left = np.ones(len(g), bool)
                for j in reversed(range(self.delay)):
                    hit = left & (self.pipe[g, s, j] > 0)
                    self.pipe[g[hit], s, j] -= 1
                    left &= ~hit
                self.ready[g[left], s] -= 1
                for k in range(self.K):                                # drain the emptiest server
                    has = self.place[g, :, s, k] > 0
                    m = np.where(has, self.used[g], 10 ** 6).argmin(1)
                    self.place[g, m, s, k] -= 1
                    self.used[g, m] -= self.need[s, k]

    @property
    def total(self):
        return self.ready + self.pipe.sum(-1)

    # ---- dynamics --------------------------------------------------------
    def step(self, target, meta):
        """target: (B, S) replicas wanted. meta: (B,) index into priority x placement."""
        o, lim = self.o, self.o["max_add_per_step"]
        target = np.maximum(1, np.asarray(target, int))
        change = np.clip(target - self.total, -lim, lim)
        self._remove(np.maximum(0, -change))
        order, mode = PRIORITIES[meta // 2], meta % 2
        started = self._add(np.maximum(0, change), order, mode, lim)
        self.pipe[..., -1] += started
        self.ready = self.ready + self.pipe[..., 0]
        self.pipe = np.concatenate([self.pipe[..., 1:], np.zeros((self.B, self.S, 1), int)], -1)

        self.t = self.t + 1
        d = self.demand[self.t, self.site]
        cap = np.maximum(self.ready, 1e-9)
        rho = np.minimum(d / cap, 0.99)
        served = np.minimum(d, 0.99 * self.ready)
        loss = 1 - served / np.maximum(d, 1e-9)

        n = np.maximum(self.place.sum(1), 1)                           # (B, S, K)
        share = self.place / n[:, None]                                # where each VNF's traffic goes
        slow = 1 + o["interference"] * np.maximum(0, self.used / self.cores - 0.8) / 0.2
        vnf = self.ms * np.einsum("bmsk,bm->bsk", share, slow)
        same = (share[..., :-1] * share[..., 1:]).sum(1)               # P(next VNF is on the same server)
        factor = 1.0
        if (self.pct > 0).any():
            factor = np.where(self.pct > 0, quantile_factor(vnf, np.maximum(self.pct, 1)), 1.0)
        latency = factor * vnf.sum(-1) / (1 - rho) + o["hop_ms"] * (1 - same).sum(-1)
        violated = (latency > self.bound) | (loss > 1e-6)

        c = o["cost"]
        cores = self.total * self.need.sum(1)
        servers = (self.used > 0).sum(1)
        slice_cost = self.weight * (violated + c["loss"] * loss) + c["core"] * cores + c["start"] * started
        return dict(demand=d, latency=latency, loss=loss, violated=violated, cores=cores, servers=servers,
                    started=started, util=d / cap, slice_cost=slice_cost,
                    cost=slice_cost.sum(1) + c["server"] * servers)
