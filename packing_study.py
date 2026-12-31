"""Where does HMARL's gain come from? A placement study for the tuned rule.

On Trentino, HMARL beat the tuned SAGATx rule by 4.7% while its workers barely moved the
replica targets: its site agent packed servers (fullest first) at low load and spread them
at high load. The tuned rule keeps one placement mode, chosen before its per-slice
refinement and never revisited. Three versions of every rule, all tuned on the
controller-training period only and scored on the test period:

  Rule             tune_rule(recheck=False): the tuner of the results published before 18 Dec
  Re-checked rule  tune_rule(): the fixed placement mode (pack or spread) re-chosen after
                     refinement, then one more refinement pass; evaluate.py uses this since 18 Dec
  Packing rule     the Rule's settings, then placement switched by planned load: pack below
                     theta, spread above; theta tuned over a grid that includes always-pack and
                     always-spread, then one more refinement pass

    python packing_study.py            # uses SFC_CONFIG like the other scripts
Writes <results>/packing.json and packing.md.
"""
import argparse
import json
import time

import numpy as np

from evaluate import paired_ci, test_periods
from models.baselines.controllers import ALWAYS_PACK, make_forecasts, run_packing, run_rule, tune_packing, tune_rule
from train_forecaster import load_dataset
from utils.common import BINS_PER_DAY, DEFAULT_JOBS, load_config, out_dir, run_parallel

SOURCES = ("Persistence", "Linear AR", "SAGATx", "Oracle")
LABEL = {"Persistence": "Reactive", "Linear AR": "Linear AR", "SAGATx": "SAGATx", "Oracle": "Oracle"}
VERSIONS = ("Rule", "Re-checked rule", "Packing rule")


def _job(src):
    cfg = load_config()
    d = load_dataset(cfg)
    b = d["bounds"]
    demand, fcs = make_forecasts(d, cfg)
    fc = fcs[src]
    params, meta = tune_rule(cfg, demand, fc, b[2], b[3], recheck=False)
    out = {"Rule": (run_rule(cfg, demand, fc, params, b[3], b[4], meta), dict(meta=int(meta)))}
    p2, m2 = tune_rule(cfg, demand, fc, b[2], b[3])
    out["Re-checked rule"] = (run_rule(cfg, demand, fc, p2, b[3], b[4], m2),
                              dict(theta=ALWAYS_PACK if m2 % 2 == 0 else 0.0, k=p2[0].tolist(), u=p2[1].tolist()))
    p, prio, theta = tune_packing(cfg, demand, fc, b[2], b[3], params, meta)
    out["Packing rule"] = (run_packing(cfg, demand, fc, p, b[3], b[4], prio, theta), dict(theta=theta, k=p[0].tolist(), u=p[1].tolist()))
    print(f"  done: {src}", flush=True)
    keep = ("cost", "servers", "violated", "loss")
    return {v: ({k: r[k] for k in keep}, info) for v, (r, info) in out.items()}


def fmt(ci):
    return f"{ci[0]:+.1f}% ({ci[1]:+.1f}, {ci[2]:+.1f})"


def theta_text(t):
    return "always spread" if t == 0 else "always pack" if t >= ALWAYS_PACK else f"pack below {t:.0%} load"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    a = ap.parse_args()
    cfg = load_config()
    d = load_dataset(cfg)
    out = out_dir(cfg, "results")
    t0 = time.time()
    res = dict(zip(SOURCES, run_parallel(_job, [(s,) for s in SOURCES], a.jobs)))
    rng = np.random.default_rng(0)
    bins = lambda r: r["cost"].mean(1)                                 # (steps, sites) -> per-bin over the run axis
    react, sag = res["Persistence"]["Rule"][0], res["SAGATx"]["Rule"][0]
    metrics = json.load(open(out / "metrics.json"))["orchestration"]
    hm = metrics.get("HMARL + SAGATx")
    periods = test_periods(cfg, d)
    rows, js = [], {}
    for src in SOURCES:
        for v in VERSIONS:
            r, info = res[src][v]
            vs_react = paired_ci(bins(r), bins(react), rng)
            vs_same = paired_ci(bins(r), bins(res["Persistence"][v][0]), rng)
            vs_sag = paired_ci(bins(r), bins(sag), rng)
            per = {p: paired_ci(bins(r), bins(react), rng, keep=k) for p, k in periods.items()}
            e = dict(cost=float(r["cost"].mean()), servers=float(r["servers"].mean()),
                     sla=(100 * r["violated"].mean((0, 1, 2))).tolist(), vs_reactive_rule=vs_react, vs_reactive_same_version=vs_same,
                     vs_sagatx_rule=vs_sag, periods=per, **info)
            days = len(r["cost"]) // BINS_PER_DAY
            e["daily_cost"] = r["cost"][:days * BINS_PER_DAY].mean((1, 2)).reshape(days, -1).mean(1).tolist()
            if hm:
                x, y = np.array(e["daily_cost"]), np.array(hm["daily_cost"])
                i = rng.integers(0, len(x), (10000, len(x)))
                ch = 100 * (x[i].mean(1) / y[i].mean(1) - 1)
                e["vs_hmarl_sagatx"] = [float(100 * (x.mean() / y.mean() - 1)), *np.percentile(ch, [2.5, 97.5]).tolist()]
            js[f"{LABEL[src]} – {v}"] = e
            placement = theta_text(info["theta"]) if "theta" in info else ("always pack" if info["meta"] % 2 == 0 else "always spread")
            rows.append(f"| {LABEL[src]} – {v} | {placement} | {e['cost']:.3f} | {e['servers']:.2f} | {fmt(vs_react)} | {fmt(vs_same)} | "
                        f"{fmt(vs_sag)} | {fmt(e['vs_hmarl_sagatx']) if hm else '–'} |")
    head = ("| Rule | Placement | Cost | Servers on | vs reactive rule (95% CI) | vs reactive, same version | vs SAGATx rule | vs HMARL + SAGATx |\n"
            "|:--|:--|--:|--:|--:|--:|--:|--:|")
    md = [head, *rows]
    if hm:
        md.append(f"\nHMARL + SAGATx (from metrics.json): cost {hm['cost']:.3f}, servers on {hm['servers']:.2f}, "
                  f"vs reactive rule {fmt(hm['vs_reactive'])}.")
    if periods:
        md.append("\n| Rule | " + " | ".join(f"{p}: vs reactive rule" for p in periods) + " |\n|:--|" + "--:|" * len(periods))
        for k, e in js.items():
            md.append(f"| {k} | " + " | ".join(fmt(e["periods"][p]) for p in periods) + " |")
    (out / "packing.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(js, open(out / "packing.json", "w"), indent=1)
    print("\n".join(md))
    print(f"[OK] {out / 'packing.md'} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
