"""Score everything on the untouched test period. Writes results/metrics.json,
results/*.png and refreshes the result tables in README.md.

Nothing is tuned here: rule settings come from the controller-training period and
network weights from checkpoints/.
"""
import argparse
import copy
import json
import re
import time

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from models.baselines import forecasters as F
from models.baselines.controllers import K_GRID, make_forecasts, run_hpa, run_rule, tune_hpa, tune_rule
from train_forecaster import VARIANTS as NETS, load_dataset, slug, split_index
from train_hmarl import VARIANTS as AGENTS, load_agent, path as agent_path
from utils.common import BINS_PER_DAY, DEFAULT_JOBS, ROOT, SLICES, load_config, out_dir, run_parallel

OUT = ROOT / "results"                                                 # set from the config in main()
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
STRATEGY = {"Persistence": "Reactive rule (persistence)", "HPA": "Threshold autoscaler (Kubernetes HPA)",
            "Climatology": "Scheduled rule (climatology)",
            "Linear AR": "Proactive rule (linear AR)", "Cost-aware": "Cost-aware rule (quantile)",
            "STGCN": "Proactive rule (STGCN)", "Graph WaveNet": "Proactive rule (Graph WaveNet)",
            "DCRNN": "Proactive rule (DCRNN)", "SAGATx": "Proactive rule (SAGATx)",
            "Oracle": "Oracle rule (true future)"}
DELAY_SOURCES = ("Persistence", "Climatology", "Linear AR", "SAGATx", "Oracle")    # the delay study keeps to these


# ---- forecasting ---------------------------------------------------------
def forecast_scores(d, p, ckpt):
    T, H, b = p["input_window"], p["output_window"], d["bounds"]
    te, tr = split_index(b, 3, T, H), split_index(b, 0, T, H)
    y = d["z"][F.windows(te, T, H)[1]]
    surge = (y - d["clim"][F.windows(te, T, H)[1]]) > 1.0               # > 1 std above the usual level

    def score(mu, lv=None):
        e = mu - y
        r = dict(mae=abs(e).mean((0, 1, 2)).tolist(), mae_all=float(abs(e).mean()), rmse=float(np.sqrt((e ** 2).mean())),
                 mae_surge=float(abs(e)[surge].mean()), by_horizon=abs(e).mean((0, 2, 3)).tolist())
        if lv is not None:
            r["cover90"] = float((abs(e) <= 1.645 * np.exp(lv / 2)).mean())
        return r

    out = {"Persistence": [score(F.persistence(d, te, T, H))], "Seasonal naive (1 week)": [score(F.seasonal_naive(d, te, T, H))],
           "Climatology": [score(F.climatology(d, te, T, H))],
           "Linear AR": [score(F.LinearAR().fit(d, tr, T, H)(d, te, T, H))],
           "Linear AR + neighbours": [score(F.LinearAR(True).fit(d, tr, T, H)(d, te, T, H))]}
    for name in ["GRU"] + [n for n in NETS if n != "GRU"]:
        files = [ckpt / f"{slug(name, seed)}_forecast.npz" for seed in p["seeds"]]
        if not all(f.exists() for f in files):
            continue
        out[name] = []
        for f in files:
            f = np.load(f)
            pick = te - f["idx"][0]
            out[name].append(score(f["mu"][pick], f["logvar"][pick]))
    return out


# ---- orchestration -------------------------------------------------------
def summarise(r):
    """r: arrays (steps, n, 4 sites, ...), averaged over n (= seeds) too."""
    return dict(cost=float(r["cost"].mean()), sla=(100 * r["violated"].mean((0, 1, 2))).tolist(),
                loss=float(100 * r["loss"].mean()), cores=float(r["cores"].sum(-1).mean()),
                servers=float(r["servers"].mean()), starts=float(r["started"].sum(-1).mean()))


def paired_ci(a, b, rng, n=10000, keep=None):
    """95% CI of the % cost change of a against b, resampling whole days (sites stay together).
    keep: optional boolean mask over the full test days, to score part of the period."""
    days = len(a) // BINS_PER_DAY
    daily = lambda x: x[:days * BINS_PER_DAY].reshape(days, -1).mean(1)
    x, y = daily(a), daily(b)
    if keep is not None:
        x, y = x[keep[:days]], y[keep[:days]]
    i = rng.integers(0, len(x), (n, len(x)))
    ch = 100 * (x[i].mean(1) / y[i].mean(1) - 1)
    return [float(100 * (x.mean() / y.mean() - 1)), *np.percentile(ch, [2.5, 97.5]).tolist()]


def with_delay(cfg, delay):
    c = copy.deepcopy(cfg)
    c["orchestration"]["provision_delay"] = delay
    return c


def _job(kind, *args):
    """One independent piece of the evaluation, run in its own process.
    ("rule", source, delay): tune on the controller-training period, run on test.
    ("agent", name, seed):   a trained agent on test."""
    cfg = load_config()
    d = load_dataset(cfg)
    b = d["bounds"]
    if kind == "agent":
        name, seed = args
        demand, fcs = make_forecasts(d, cfg)
        return load_agent(cfg, name, seed).evaluate(demand, fcs[AGENTS[name][0]], b[3], b[4])
    src, delay = args
    c = with_delay(cfg, delay)
    demand, fcs = make_forecasts(d, c)
    if src == "HPA":                                     # reads only the current load, tuned like the rules
        rule = tune_hpa(c, demand, b[2], b[3])
        run = run_hpa(c, demand, None, rule[0], b[3], b[4], rule[1])
        print(f"  tuned and tested: {src}, delay {delay}", flush=True)
        return rule, (run if delay == cfg["orchestration"]["provision_delay"] else float(run["cost"].mean()))
    rule = tune_rule(c, demand, fcs[src], b[2], b[3])
    fc = fcs[src]
    if len(rule) == 3:                                   # cost-aware: quantile level per slice
        fc, rule = fc.pick(rule[2]), (rule[0], rule[1], [float(fc.taus[i]) for i in rule[2]])
    run = run_rule(c, demand, fc, rule[0], b[3], b[4], rule[1])
    print(f"  tuned and tested: {src}, delay {delay}", flush=True)
    return rule, (run if delay == cfg["orchestration"]["provision_delay"] else float(run["cost"].mean()))


DELAYS = (1, 2, 3, 4)


def available(cfg, d):
    """Rule sources with a forecast, and agents with every seed's checkpoint."""
    _, fcs = make_forecasts(d, cfg)
    sources = [s for s in STRATEGY if s in fcs or s == "HPA"]
    agents = [n for n in AGENTS if all(agent_path(cfg, n, s).exists() for s in cfg["hmarl"]["seeds"])]
    return sources, agents


def run_all(cfg, d, jobs):
    """Every rule (all delays) and every agent, in parallel."""
    main_delay = cfg["orchestration"]["provision_delay"]
    sources, agents = available(cfg, d)
    do_delay = cfg.get("evaluate", {}).get("delay_study", True)
    delays = sorted(set(DELAYS) | {main_delay}) if do_delay else [main_delay]
    rule_jobs = [("rule", src, dl) for dl in delays for src in sources if dl == main_delay or src in DELAY_SOURCES]
    agent_jobs = [("agent", n, s) for n in agents for s in cfg["hmarl"]["seeds"]]
    out = run_parallel(_job, rule_jobs + agent_jobs, jobs)
    rules = {(src, dl): r for (_, src, dl), r in zip(rule_jobs, out)}
    agents = {(n, s): r for (_, n, s), r in zip(agent_jobs, out[len(rule_jobs):])}
    delay = {dl: {src: (float(rules[src, dl][1]["cost"].mean()) if dl == main_delay else rules[src, dl][1])
                  for src in DELAY_SOURCES if src in sources} for dl in DELAYS} if do_delay else {}
    main = {src: rules[src, main_delay] for src in sources}
    return main, agents, delay


def test_periods(cfg, d):
    """Optional split of the test days, e.g. before and during the holidays (data.holidays_from)."""
    start = cfg["data"].get("holidays_from")
    if not start:
        return {}
    t0 = pd.Timestamp(str(np.load(ROOT / cfg["data"]["raw_file"])["start"])).normalize()
    b = d["bounds"]
    days = pd.date_range(t0 + pd.Timedelta(days=b[3] // BINS_PER_DAY), periods=(b[4] - b[3]) // BINS_PER_DAY, freq="D")
    hol = np.asarray(days >= pd.Timestamp(start))
    fmt = lambda x: f"{x[0]:%d %b}–{x[-1]:%d %b}"
    return {f"Before holidays ({fmt(days[~hol])})": ~hol, f"Holidays ({fmt(days[hol])})": hol}


def orchestration_scores(cfg, d, jobs):
    rng = np.random.default_rng(0)
    main, agent_runs, delay = run_all(cfg, d, jobs)
    agents = sorted({n for n, _ in agent_runs}, key=list(AGENTS).index)
    runs, rules = {}, {}
    for src, (rule, run) in main.items():
        rules[src], runs[STRATEGY[src]] = rule, run
    per_seed = {}
    for name in agents:
        rs = [agent_runs[name, s] for s in cfg["hmarl"]["seeds"]]
        per_seed[name] = [float(r["cost"].mean()) for r in rs]
        runs[name] = {k: np.concatenate([r[k] for r in rs], 1) for k in rs[0]}
    ref = {"reactive": runs[STRATEGY["Persistence"]]["cost"], "sagatx_rule": runs[STRATEGY["SAGATx"]]["cost"],
           "linear_ar_rule": runs[STRATEGY["Linear AR"]]["cost"]}
    periods = test_periods(cfg, d)
    table = {}
    for name, r in runs.items():
        table[name] = summarise(r)
        for k, v in ref.items():
            table[name][f"vs_{k}"] = paired_ci(r["cost"].mean(1), v.mean(1), rng)
            for p, keep in periods.items():
                table[name].setdefault("periods", {}).setdefault(p, {})[f"vs_{k}"] = paired_ci(r["cost"].mean(1), v.mean(1), rng, keep=keep)
        if name in per_seed:
            table[name]["cost_seeds"] = per_seed[name]
        days = len(r["cost"]) // BINS_PER_DAY                         # whole test days, for pooling windows
        table[name]["daily_cost"] = r["cost"][:days * BINS_PER_DAY].mean(tuple(range(1, r["cost"].ndim))).reshape(days, -1).mean(1).tolist()
    for src in main:
        table[STRATEGY[src]]["rule"] = [rules[src][0].tolist(), int(rules[src][1]), *rules[src][2:]]
    return table, runs, rules, delay


def trade_off(cfg, d, demand, fcs, rules):
    """Shift every safety margin together: violations against cores used."""
    b, out = d["bounds"], {}
    shifts = np.arange(-1.5, 3.01, 0.25)
    for src in ("Persistence", "SAGATx", "Oracle"):
        (k, u), meta = rules[src]
        grid = np.array([[k + s, u] for s in shifts])
        if src == "Oracle":                                            # no uncertainty: vary utilisation instead
            grid = np.array([[k, u * s] for s in np.linspace(0.75, 1.15, len(shifts))])
        r = run_rule(cfg, demand, fcs[src], grid, b[3], b[4], meta)
        out[src] = dict(cores=r["cores"].sum(-1).mean((0, 2)).tolist(), sla=(100 * r["violated"].mean((0, 2, 3))).tolist())
    return out


# ---- figures -------------------------------------------------------------
def style(ax, title, x, y):
    ax.set_title(title, loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.set_xlabel(x, color=MUTED)
    ax.set_ylabel(y, color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)


def fig_forecast(scores):
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    x = np.arange(1, 7) * 10
    for (n, c) in [("Persistence", ORANGE), ("Linear AR + neighbours", AQUA), ("SAGATx", BLUE)]:
        m = np.array([r["by_horizon"] for r in scores[n]])
        ax.plot(x, m.mean(0), color=c, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=n)
        ax.annotate(f"{m.mean(0)[-1]:.3f}", (x[-1], m.mean(0)[-1]), xytext=(8, -3), textcoords="offset points", color=INK, fontsize=9)
    ax.set_ylim(0)
    ax.set_xlim(8, 65)
    ax.legend(frameon=False, loc="lower right", labelcolor=INK)
    style(ax, "Forecast error grows with horizon; SAGATx stays lowest" if _best(scores) == "SAGATx" else "Forecast error by horizon",
          "Minutes ahead", "MAE (training std-devs)")
    save(fig, "forecast_error.png")


def _best(scores):
    return min(scores, key=lambda n: np.mean([r["mae_all"] for r in scores[n]]))


def fig_cost(table):
    names = sorted(table, key=lambda n: -table[n]["cost"])
    lo = [table[n]["vs_reactive"] for n in names]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    for i, (n, v) in enumerate(zip(names, lo)):
        c = BLUE if "SAGATx" in n else (MUTED if "Oracle" in n else ORANGE)
        ax.plot(v[1:], [i, i], color=c, lw=2, solid_capstyle="round")
        ax.plot(v[0], i, "o", color=c, ms=9, mec="white", mew=1.5)
        ax.annotate("baseline" if n == STRATEGY["Persistence"] else f"{v[0]:+.1f}%", (v[0], i), xytext=(0, 8), textcoords="offset points", ha="center", color=INK, fontsize=9)
    ax.axvline(0, color=MUTED, lw=1.5, ls=(0, (6, 4)))
    ax.set_yticks(range(len(names)), names, color=INK)
    ax.set_ylim(-0.6, len(names) - 0.3)
    ax.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=c, label=l) for c, l in
                       [(BLUE, "uses SAGATx"), (ORANGE, "no SAGATx"), (MUTED, "oracle bound")]],
              frameon=False, loc="best", labelcolor=INK, fontsize=9)
    style(ax, "Operating cost against the tuned reactive rule", "Cost change, % (95% interval over test days; left is cheaper)", "")
    save(fig, "orchestration_cost.png")


def fig_tradeoff(t):
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    for n, c, l in [("Persistence", ORANGE, "Reactive"), ("SAGATx", BLUE, "Proactive (SAGATx)"), ("Oracle", AQUA, "Oracle")]:
        i = np.argsort(t[n]["cores"])
        ax.plot(np.array(t[n]["cores"])[i], np.array(t[n]["sla"])[i], color=c, lw=2, marker="o", ms=6, mec="white", mew=1, label=l)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.legend(frameon=False, labelcolor=INK)
    style(ax, "SLA violations bought per core", "Average cores allocated per site", "SLA violations, % of slice-bins (log)")
    save(fig, "sla_vs_cores.png")


def fig_trace(d, runs, demand):
    """Busiest test day for eMBB at the busiest site."""
    b = d["bounds"]
    n = (b[4] - b[3]) // BINS_PER_DAY - 1                               # full test days (last one ends early)
    days = demand[b[3]:b[3] + n * BINS_PER_DAY, :, 0].reshape(n, BINS_PER_DAY, 4).max(1)
    day, site = np.unravel_index(days.argmax(), days.shape)
    s = slice(day * BINS_PER_DAY, (day + 1) * BINS_PER_DAY)
    h = np.arange(BINS_PER_DAY) / 6
    fig, axes = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True, sharey=True)
    for ax, n, c in [(axes[0], STRATEGY["Persistence"], ORANGE), (axes[1], STRATEGY["SAGATx"], BLUE)]:
        r = runs[n]
        dem, util, bad = r["demand"][s, 0, site, 0], r["util"][s, 0, site, 0], r["violated"][s, 0, site, 0]
        ax.step(h, dem / util, where="mid", color=c, lw=2, label="Capacity in service")
        ax.plot(h, dem, color=INK, lw=1.5, label="Traffic")
        ax.plot(h[bad], dem[bad], "x", color="#d03b3b", ms=7, mew=2, label="SLA violated")
        style(ax, f"{n}: {bad.sum()} violations", "", "Replica units")
        ax.legend(frameon=False, loc="upper left", fontsize=8, labelcolor=INK)
    axes[1].set_xlabel("Hour of day", color=MUTED)
    save(fig, "busiest_day.png")


# ---- README tables -------------------------------------------------------
def tables(m):
    f = ["| Model | MAE eMBB | MAE URLLC | MAE mMTC | MAE all | MAE in surges | 90% interval covers |", "|:--|--:|--:|--:|--:|--:|--:|"]
    for n, rs in m["forecast"].items():
        a = np.mean([r["mae"] for r in rs], 0)
        al = [r["mae_all"] for r in rs]
        sd = f" ± {np.std(al, ddof=1):.4f}" if len(al) > 1 else ""
        cov = f"{100 * np.mean([r['cover90'] for r in rs]):.0f}%" if "cover90" in rs[0] else "–"
        f.append(f"| {n} | {a[0]:.3f} | {a[1]:.3f} | {a[2]:.3f} | {np.mean(al):.4f}{sd} | {np.mean([r['mae_surge'] for r in rs]):.3f} | {cov} |")
    o = ["| Strategy | Cost | vs reactive (95% CI) | SLA viol. eMBB / URLLC / mMTC | Traffic lost | Cores | Servers on |", "|:--|--:|--:|--:|--:|--:|--:|"]
    for n, r in m["orchestration"].items():
        sd = f" ± {np.std(r['cost_seeds'], ddof=1):.3f}" if "cost_seeds" in r else ""
        v = r["vs_reactive"]
        vs = "baseline" if n == STRATEGY["Persistence"] else f"{v[0]:+.1f}% ({v[1]:+.1f}, {v[2]:+.1f})"
        o.append(f"| {n} | {r['cost']:.3f}{sd} | {vs} | " + " / ".join(f"{x:.1f}%" for x in r["sla"]) +
                 f" | {r['loss']:.3f}% | {r['cores']:.1f} | {r['servers']:.2f} |")
    q = ["| Provisioning delay | Reactive | Scheduled | Linear AR | SAGATx | Oracle |", "|:--|" + "--:|" * len(DELAY_SOURCES)]
    for k, r in m["delay"].items():
        q.append(f"| {k} bin{'s' if int(k) > 1 else ''} | " + " | ".join(f"{r[s]:.3f}" for s in DELAY_SOURCES) + " |")
    out = {"forecast": "\n".join(f), "orchestration": "\n".join(o), "delay": "\n".join(q)}
    periods = list(next(iter(m["orchestration"].values())).get("periods", {}))
    if periods:
        h = ["| Strategy | " + " | ".join(f"{p}: vs reactive" for p in periods) + " |", "|:--|" + "--:|" * len(periods)]
        for n, r in m["orchestration"].items():
            cells = ["baseline" if n == STRATEGY["Persistence"] else "{:+.1f}% ({:+.1f}, {:+.1f})".format(*r["periods"][p]["vs_reactive"])
                     for p in periods]
            h.append(f"| {n} | " + " | ".join(cells) + " |")
        out["periods"] = "\n".join(h)
    return out


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS, help="processes run at once (CPU)")
    a = ap.parse_args()
    t0 = time.time()
    cfg = load_config()
    OUT = out_dir(cfg, "results")
    OUT.mkdir(parents=True, exist_ok=True)
    d = load_dataset(cfg)
    m = dict(source=str(d["source"]), forecast=forecast_scores(d, cfg["prediction"], out_dir(cfg, "checkpoints")))
    m["orchestration"], runs, rules, m["delay"] = orchestration_scores(cfg, d, a.jobs)
    demand, fcs = make_forecasts(d, cfg)
    m["trade_off"] = trade_off(cfg, d, demand, fcs, rules)
    json.dump(m, open(OUT / "metrics.json", "w"), indent=1)
    fig_forecast(m["forecast"])
    fig_cost(m["orchestration"])
    fig_tradeoff(m["trade_off"])
    fig_trace(d, runs, demand)
    tabs = tables(m)
    for k, t in tabs.items():
        print(f"\n{k}\n{t}")
    (OUT / "tables.md").write_text("".join(f"## {k}\n\n{t}\n\n" for k, t in tabs.items()), encoding="utf-8")
    if cfg["paths"]["update_readme"]:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for k, t in tabs.items():
            text = re.sub(rf"(<!-- {k}:start -->).*?(<!-- {k}:end -->)", lambda x: f"{x[1]}\n{t}\n{x[2]}", text, flags=re.S)
        (ROOT / "README.md").write_text(text, encoding="utf-8")
    print(f"\nEvaluation took {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
