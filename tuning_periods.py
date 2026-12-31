"""How much do the conclusions depend on which days the rules were tuned on?

Every rule is re-tuned on each window of the same length as the controller-training period that
fits inside validation + controller training (one-day steps; the last window is the default one),
and every tuned rule is scored on the same untouched test period. Forecasters are not retrained.

Caveat: windows that overlap the validation split use forecasts whose uncertainty was calibrated,
and whose networks were early-stopped, on those days, so they are slightly in-sample.

Run: python tuning_periods.py [--jobs 5]   (uses SFC_CONFIG like every other stage)
Writes <results>/tuning_periods.md and .json.
"""
import argparse
import json
import time

import numpy as np
import pandas as pd

from evaluate import paired_ci
from models.baselines.controllers import make_forecasts, run_hpa, run_rule, tune_hpa, tune_rule
from train_forecaster import load_dataset
from utils.common import BINS_PER_DAY, DEFAULT_JOBS, ROOT, load_config, out_dir, run_parallel

SOURCES = ("Persistence", "HPA", "Linear AR", "SAGATx", "Oracle")
LABEL = {"Persistence": "Reactive", "HPA": "HPA", "Linear AR": "Linear AR", "SAGATx": "SAGATx", "Oracle": "Oracle"}


def windows(b):
    """(lo, hi) bin ranges: same length as ctl_train, one-day steps, inside fc_val + ctl_train."""
    L = b[3] - b[2]
    return [(lo, lo + L) for lo in range(b[1], b[3] - L + 1, BINS_PER_DAY)]


def _job(w, src):
    cfg = load_config()
    d = load_dataset(cfg)
    b = d["bounds"]
    lo, hi = windows(b)[w]
    demand, fcs = make_forecasts(d, cfg)
    if src == "HPA":
        params, meta = tune_hpa(cfg, demand, lo, hi)
        run = run_hpa(cfg, demand, None, params, b[3], b[4], meta)
    else:
        params, meta = tune_rule(cfg, demand, fcs[src], lo, hi)
        run = run_rule(cfg, demand, fcs[src], params, b[3], b[4], meta)
    print(f"  window {w}: {src} done", flush=True)
    return dict(params=np.asarray(params).tolist(), meta=int(meta), cost=run["cost"].mean(1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    a = ap.parse_args()
    t0 = time.time()
    cfg = load_config()
    d = load_dataset(cfg)
    b = d["bounds"]
    _, fcs = make_forecasts(d, cfg)
    sources = [s for s in SOURCES if s in fcs or s == "HPA"]
    wins = windows(b)
    jobs = [(w, s) for w in range(len(wins)) for s in sources]
    res = dict(zip(jobs, run_parallel(_job, jobs, a.jobs)))

    start = pd.Timestamp(str(np.load(ROOT / cfg["data"]["raw_file"])["start"])).normalize()
    day = lambda t: start + pd.Timedelta(days=int(t // BINS_PER_DAY))
    label = lambda lo, hi: f"{day(lo):%d %b}–{day(hi - 1):%d %b}"
    rng = np.random.default_rng(0)
    out = {"test": label(b[3], b[4]), "windows": []}
    comps = [("SAGATx", "Persistence"), ("SAGATx", "Linear AR"), ("Linear AR", "Persistence"),
             ("HPA", "Persistence"), ("Oracle", "Persistence")]
    comps = [(x, y) for x, y in comps if x in sources and y in sources]
    for w, (lo, hi) in enumerate(wins):
        row = {"tuning": label(lo, hi), "default": bool(lo == b[2]),
               "cost": {s: float(res[w, s]["cost"].mean()) for s in sources},
               "rules": {s: [res[w, s]["params"], res[w, s]["meta"]] for s in sources}}
        for x, y in comps:
            row[f"{x} vs {y}"] = paired_ci(res[w, x]["cost"], res[w, y]["cost"], rng)
        out["windows"].append(row)

    cols = [f"{x} vs {y}" for x, y in comps]
    head = [f"{LABEL[x]} vs {LABEL[y].lower() if y != 'HPA' else y}" for x, y in comps]
    lines = [f"Rules re-tuned on each {(wins[0][1] - wins[0][0]) // BINS_PER_DAY}-day window; all scored on the test period "
             f"{out['test']}. 95% CIs resample test days. * marks the default tuning period.", "",
             "| Tuning days | " + " | ".join(head) + " |", "|:--|" + "--:|" * len(cols)]
    f = lambda v: f"{v[0]:+.1f}% ({v[1]:+.1f}, {v[2]:+.1f})"
    for r in out["windows"]:
        lines.append(f"| {r['tuning']}{' *' if r['default'] else ''} | " + " | ".join(f(r[c]) for c in cols) + " |")
    summ = {}
    for c in cols:
        v = np.array([r[c] for r in out["windows"]])
        summ[c] = dict(median=float(np.median(v[:, 0])), min=float(v[:, 0].min()), max=float(v[:, 0].max()),
                       below_zero=int((v[:, 2] < 0).sum()), above_zero=int((v[:, 1] > 0).sum()), n=len(v))
    out["summary"] = summ
    lines.append("| **Median (range)** | " + " | ".join(f"{summ[c]['median']:+.1f}% ({summ[c]['min']:+.1f} to {summ[c]['max']:+.1f})" for c in cols) + " |")
    lines.append("| **Significantly cheaper / dearer** | " + " | ".join(f"{summ[c]['below_zero']} / {summ[c]['above_zero']} of {summ[c]['n']}" for c in cols) + " |")
    res_dir = out_dir(cfg, "results")
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "tuning_periods.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (res_dir / "tuning_periods.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(lines))
    print(f"Tuning-period study took {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
