"""Site-level demand, forecast sources and the rule-based controller.

All rule-based strategies share ONE controller:
    replicas = ceil(max over the provisioning delay of (forecast + k * sigma) / (u * rho_max))
with k (safety margin) and u (utilisation target) tuned per slice, and one fixed
placement/priority choice, all tuned on the same data,
and differ only in where the forecast comes from. Persistence gives a reactive
autoscaler, climatology gives scheduled scaling, and the truth gives an oracle.
"""
import numpy as np

from models.baselines.forecasters import LinearAR, climatology, persistence, windows
from models.hmarl.sfc_env import NUM_META, PACK, SPREAD, SFCEnv
from utils.common import SLICES, out_dir

URLLC_FIRST = 2                        # index of the order URLLC > eMBB > mMTC
# Wide enough that no rule's tuned setting sits on an edge. A sharp forecaster has a small sigma,
# so it needs either a large k or a low u (flat headroom) to absorb latency that the forecast
# cannot see (interference, hops). u stays <= 1 so no rule aims past the latency limit. A wider
# range (u 0.5-1.1) over-fitted the 8-day Milan tuning period: the reactive rule got worse on test.
K_GRID = np.round(np.arange(-2, 8.01, 0.25), 2)
U_GRID = np.round(np.arange(0.6, 1.001, 0.05), 2)


def site_demand(d, cfg):
    """(T, site, slice) demand in replica units, plus the cell -> replica-unit factors."""
    onehot = np.eye(4, dtype=np.float32)[d["site"]]                     # (N, site)
    raw = np.einsum("tns,nj->tjs", d["traffic"], onehot)
    mean = raw[:d["bounds"][1]].mean(0)
    scale = np.array([cfg["orchestration"]["slices"][s]["mean_replicas"] for s in SLICES]) / mean
    return raw * scale, onehot, scale


class Forecast:
    """mu, sigma: (T, site, slice, H). Entry t is what was known at the end of bin t."""

    def __init__(self, mu, sigma):
        self.mu, self.sigma = mu, sigma


# Learned forecasters whose seed-0 forecasts drive a rule, when their checkpoint exists.
NN_SOURCES = ("SAGATx", "STGCN", "Graph WaveNet", "DCRNN")


class QuantileForecast:
    """Site-level quantiles q: (T, site, S, H, n_tau). pick(levels) -> Forecast for one level per slice."""

    def __init__(self, q, taus):
        self.q, self.taus = q, np.asarray(taus)

    def pick(self, levels):
        levels = np.broadcast_to(np.asarray(levels), (self.q.shape[2],))
        mu = np.stack([self.q[:, :, s, :, levels[s]] for s in range(self.q.shape[2])], 2)
        return Forecast(mu, np.zeros_like(mu))


def make_forecasts(d, cfg, seed=0):
    p = cfg["prediction"]
    T, H, b = p["input_window"], p["output_window"], d["bounds"]
    demand, onehot, scale = site_demand(d, cfg)
    idx = np.arange(b[1] - 1, b[-1] - H)
    to_site = lambda z: np.einsum("thns,nj->tjsh", z * d["std"] + d["mean"], onehot) * scale[..., None]
    truth = to_site(d["z"][windows(idx, T, H)[1]])
    cal = idx < b[2] - H                                                # fc_val only

    def wrap(site_mu, rel=None):
        """Scale sigma so that standardised errors have unit RMS on the validation split."""
        site_mu = np.maximum(site_mu, 0)
        rel = np.maximum(site_mu, 0.1) if rel is None else rel
        ratio = np.sqrt((((truth - site_mu) / rel)[cal] ** 2).mean(0, keepdims=True))
        full = lambda a: np.concatenate([np.full((idx[0],) + a.shape[1:], np.nan), a])
        return Forecast(full(site_mu), full(rel * ratio))

    ar = LinearAR(neighbours=True).fit(d, np.arange(T - 1, b[1] - H), T, H)
    out = {"Persistence": wrap(to_site(persistence(d, idx, T, H))),
           "Climatology": wrap(to_site(climatology(d, idx, T, H))),
           "Linear AR": wrap(to_site(ar(d, idx, T, H))),
           "Oracle": wrap(truth)}
    for name in NN_SOURCES:
        f = out_dir(cfg, "checkpoints") / f"{name.replace(' ', '_')}_s{seed}_forecast.npz"
        if f.exists():
            s = np.load(f)
            assert np.array_equal(s["idx"], idx)
            var = np.exp(s["logvar"]) * d["std"] ** 2
            sd = np.sqrt(np.einsum("thns,nj->tjsh", var, onehot)) * scale[..., None]
            out[name] = wrap(to_site(s["mu"]), sd)
    f = out_dir(cfg, "checkpoints") / f"CostAware_s{seed}_forecast.npz"
    if f.exists():
        s = np.load(f)
        assert np.array_equal(s["idx"], idx)
        q = np.concatenate([np.full((idx[0],) + s["q"].shape[1:], np.nan, np.float32), s["q"]])
        out["Cost-aware"] = QuantileForecast(q, s["taus"])
    return demand, out


def rule_target(env, fc, k, u):
    """k, u: broadcastable to (B, S)."""
    mu, sd = fc.mu[env.t, env.site, :, :env.delay], fc.sigma[env.t, env.site, :, :env.delay]
    return np.ceil((mu + np.asarray(k)[..., None] * sd).max(-1) / (u * env.rho_max) - 1e-6)


def rollout(env, policy, site, t0, steps):
    """Run policy(env) -> (target, meta); return metrics stacked to (steps, B, ...)."""
    env.reset(site, t0)
    log = []
    for _ in range(steps):
        log.append(env.step(*policy(env)))
    return {k: np.stack([x[k] for x in log]) for k in log[0]}


def run_rule(cfg, demand, fc, params, lo, hi, meta):
    """Evaluate n settings on all four sites. params: (n, 2, S) = (k, u). -> arrays (steps, n, 4, ...)."""
    params = np.asarray(params, float).reshape(-1, 2, 3)
    n, env = len(params), SFCEnv(cfg, demand)
    k, u = np.repeat(params[:, 0], 4, 0), np.repeat(params[:, 1], 4, 0)
    m = np.full(4 * n, meta)
    H = cfg["prediction"]["output_window"]
    res = rollout(env, lambda e: (rule_target(e, fc, k, u), m), np.tile(np.arange(4), n), np.full(4 * n, lo - 1), hi - lo - H)
    return {a: v.reshape(v.shape[0], n, 4, *v.shape[2:]) for a, v in res.items()}


# ---- Kubernetes-style threshold autoscaler (Horizontal Pod Autoscaler) ----------------------
# desired = ceil(replicas * utilisation / target), kept unchanged while utilisation is within
# HPA_TOLERANCE of the target, and scaled down only to the highest recommendation of the last W
# bins (the HPA's scale-down stabilisation window). With demand d in replica units and every
# replica counted, this is ceil(d / (u * rho_max)): u plays the HPA's target utilisation.
HPA_TOLERANCE = 0.1                    # the Kubernetes default
HPA_W_GRID = np.array([0, 1, 2, 3, 6, 9, 12, 18], float)    # stabilisation window, bins of 10 min
HPA_U_GRID = np.round(np.arange(0.3, 1.001, 0.05), 2)   # wider than the rule's: with no k*sigma, low u is the only headroom


def run_hpa(cfg, demand, fc, params, lo, hi, meta, tol=HPA_TOLERANCE):
    """Evaluate n HPA settings on all four sites. params: (n, 2, S) = (window W in bins, target u).
    fc is ignored (the HPA reads only the current load); kept so tune_rule can call it like run_rule."""
    params = np.asarray(params, float).reshape(-1, 2, 3)
    n, env = len(params), SFCEnv(cfg, demand)
    W, u = np.repeat(params[:, 0], 4, 0).astype(int), np.repeat(params[:, 1], 4, 0)
    m = np.full(4 * n, meta)
    span = np.arange(int(W.max()) + 1)
    hist = {}

    def policy(e):
        d = demand[e.t, e.site]                                        # load of the bin just ended
        cur = np.maximum(e.total, 1)
        rec = np.ceil(d / (u * e.rho_max) - 1e-6)
        rec = np.where(np.abs(d / (cur * u * e.rho_max) - 1) <= tol, cur, rec)
        h = hist.get("h")
        h = np.repeat(rec[..., None], len(span), -1) if h is None else np.concatenate([rec[..., None], h[..., :-1]], -1)
        hist["h"] = h
        return np.where(span <= W[..., None], h, 0).max(-1), m
    H = cfg["prediction"]["output_window"]
    res = rollout(env, policy, np.tile(np.arange(4), n), np.full(4 * n, lo - 1), hi - lo - H)
    return {a: v.reshape(v.shape[0], n, 4, *v.shape[2:]) for a, v in res.items()}


def tune_hpa(cfg, demand, lo, hi):
    """The HPA gets exactly the rule's tuner: (W, u) per slice, placement and priority."""
    return tune_rule(cfg, demand, None, lo, hi, k_grid=HPA_W_GRID, u_grid=HPA_U_GRID, run=run_hpa)


def tune_rule(cfg, demand, fc, lo, hi, passes=2, k_grid=K_GRID, u_grid=U_GRID, recheck=True, run=None):
    """Best rule on the controller-training period. -> (k, u) per slice as (2, S), meta index.
    run: the controller to tune (default run_rule); run_hpa tunes (W, u) the same way.

    1. Coarse: every slice shares (k, u); each slice takes the setting with its lowest own cost.
    2. Placement mode, then slice priority, by total cost.
    3. Refine: each slice in turn sweeps its own (k, u) with the others held, by total cost.
       Step 1 alone cannot find "only URLLC keeps extra headroom", because slices share servers.
    4. Re-check (recheck=True): choose pack or spread again with the refined settings, then refine
       once more. Step 2 compares the modes with every slice sharing one setting; on Trentino that
       chose "spread" although "pack" is cheaper once the slices are refined (packing_study.py).
       recheck=False is the tuner of the results published before 18 Dec 2026.
    """
    if isinstance(fc, QuantileForecast):
        return tune_cost_aware(cfg, demand, fc, lo, hi)
    run = run or run_rule
    grid = np.array([[[k] * 3, [u] * 3] for k in k_grid for u in u_grid])
    options = []
    for mode in (PACK, SPREAD):
        meta = 2 * URLLC_FIRST + mode
        best = run(cfg, demand, fc, grid, lo, hi, meta)["slice_cost"].mean((0, 2)).argmin(0)
        options.append((grid[best, :, np.arange(3)].T, mode))
    score = lambda params, meta: run(cfg, demand, fc, params, lo, hi, meta)["cost"].mean()
    params, mode = min(options, key=lambda o: score(o[0], 2 * URLLC_FIRST + o[1]))
    meta = min(range(mode, NUM_META, 2), key=lambda m: score(params, m))
    ku = np.array([(k, u) for k in k_grid for u in u_grid])
    for _ in range(passes):
        for s in range(3):
            cand = np.repeat(params[None], len(ku), 0)
            cand[:, :, s] = ku
            params = cand[run(cfg, demand, fc, cand, lo, hi, meta)["cost"].mean((0, 2)).argmin()]
    if recheck:
        priority = meta // 2
        meta = min((2 * priority + SPREAD, 2 * priority + PACK), key=lambda m: score(params, m))
        for s in range(3):
            cand = np.repeat(params[None], len(ku), 0)
            cand[:, :, s] = ku
            params = cand[run(cfg, demand, fc, cand, lo, hi, meta)["cost"].mean((0, 2)).argmin()]
    return params, meta


ALWAYS_PACK = 1e9                      # theta above any load: pack every bin; theta 0: spread every bin
THETA_GRID = np.array([0.0, *np.round(np.arange(0.2, 0.801, 0.05), 2), ALWAYS_PACK])


def planned_load(env, target):
    """Share of the site's cores the replica targets would hold: (B,)."""
    return (np.asarray(target) * env.need.sum(1)).sum(-1) / (env.M * env.cores)


def run_packing(cfg, demand, fc, params, lo, hi, priority, thetas):
    """The rule with load-switched placement: pack (fullest server first) when the planned load is
    below theta, spread (emptiest first) otherwise. params (n, 2, S) or (2, S), thetas (n,) or scalar,
    broadcast against each other. -> arrays (steps, n, 4, ...)."""
    params = np.asarray(params, float).reshape(-1, 2, 3)
    thetas = np.atleast_1d(np.asarray(thetas, float))
    n = max(len(params), len(thetas))
    params, thetas = np.broadcast_to(params, (n, 2, 3)), np.broadcast_to(thetas, (n,))
    env = SFCEnv(cfg, demand)
    k, u, th = np.repeat(params[:, 0], 4, 0), np.repeat(params[:, 1], 4, 0), np.repeat(thetas, 4)

    def policy(e):
        target = rule_target(e, fc, k, u)
        mode = np.where(planned_load(e, np.maximum(1, target)) < th, PACK, SPREAD)
        return target, 2 * priority + mode
    H = cfg["prediction"]["output_window"]
    res = rollout(env, policy, np.tile(np.arange(4), n), np.full(4 * n, lo - 1), hi - lo - H)
    return {a: v.reshape(v.shape[0], n, 4, *v.shape[2:]) for a, v in res.items()}


def tune_packing(cfg, demand, fc, lo, hi, params, meta, thetas=THETA_GRID, k_grid=K_GRID, u_grid=U_GRID):
    """Start from tune_rule's result; choose theta by total cost, then refine each slice's (k, u) once
    more under it. thetas = (0, ALWAYS_PACK) gives a tuner that re-checks the fixed placement mode
    after refinement. -> (k, u) as (2, S), priority, theta."""
    priority = meta // 2
    cost = lambda params, th: run_packing(cfg, demand, fc, params, lo, hi, priority, th)["cost"].mean((0, 2))
    theta = float(np.asarray(thetas)[cost(params, thetas).argmin()])
    ku = np.array([(k, u) for k in k_grid for u in u_grid])
    for s in range(3):
        cand = np.repeat(np.asarray(params, float)[None], len(ku), 0)
        cand[:, :, s] = ku
        params = cand[cost(cand, theta).argmin()]
    return params, priority, theta


def tune_cost_aware(cfg, demand, qf, lo, hi):
    """Quantile level per slice and u per slice, by cost on the controller-training period.
    1. every slice at the same level: tune u (k = 0, no sigma) and keep the cheapest level;
    2. each slice in turn tries every level with the others held;
    3. re-tune u for the chosen levels. -> ((k, u) as (2, S), meta, levels per slice)."""
    k0 = np.array([0.0])
    score = lambda lv, params, meta: run_rule(cfg, demand, qf.pick(lv), params, lo, hi, meta)["cost"].mean()
    best = None
    for i in range(len(qf.taus)):
        params, meta = tune_rule(cfg, demand, qf.pick(i), lo, hi, passes=1, k_grid=k0, recheck=False)
        c = score(i, params, meta)
        if best is None or c < best[0]:
            best = (c, np.full(3, i), params, meta)
    _, levels, params, meta = best
    for s in range(3):
        costs = []
        for i in range(len(qf.taus)):
            lv = levels.copy()
            lv[s] = i
            costs.append(score(lv, params, meta))
        levels[s] = int(np.argmin(costs))
    params, meta = tune_rule(cfg, demand, qf.pick(levels), lo, hi, k_grid=k0)
    return params, meta, levels
