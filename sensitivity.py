"""Do the conclusions survive other cost weights and a tail-latency SLA?

For each setting, every main rule is re-tuned on the controller-training period and
scored on the test period, exactly as in evaluate.py. Changing a weight changes what
"cost" means, so only comparisons within one setting are meaningful.

    python sensitivity.py            # uses SFC_CONFIG like the other scripts
Writes <results>/sensitivity.json, sensitivity.md and sensitivity.png.
"""
import argparse
import copy
import json
import time

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from evaluate import BLUE, INK, MUTED, ORANGE, paired_ci
from models.baselines.controllers import make_forecasts, run_rule, tune_rule
from train_forecaster import load_dataset
from utils.common import DEFAULT_JOBS, load_config, out_dir, run_parallel

SOURCES = ("Persistence", "Linear AR", "Cost-aware", "SAGATx", "Oracle")
LABEL = {"Persistence": "Reactive", "Linear AR": "Linear AR", "Cost-aware": "Cost-aware", "SAGATx": "SAGATx", "Oracle": "Oracle"}


def settings(cfg):
    """(name, function that edits a copy of the config). The first one is the default."""
    o = cfg["orchestration"]
    w, c = o["slices"]["URLLC"]["sla_weight"], o["cost"]

    def slice_w(v):
        return lambda x: x["orchestration"]["slices"]["URLLC"].__setitem__("sla_weight", v)

    def cost(k, v):
        return lambda x: x["orchestration"]["cost"].__setitem__(k, v)

    out = [("Default", lambda x: None)]
    out += [(f"URLLC violation weight {v:g} (default {w:g})", slice_w(v)) for v in (0.5, 1, 4, 8)]
    out += [(f"Lost-traffic weight {v:g} (default {c['loss']:g})", cost("loss", v)) for v in (2.5, 10)]
    out += [(f"Core price {v:g} (default {c['core']:g})", cost("core", v)) for v in (0.005, 0.02)]
    out += [(f"Server price {v:g} (default {c['server']:g})", cost("server", v)) for v in (0.025, 0.1)]
    # A p99 bound of 5 ms is infeasible here: it needs about 3x the URLLC replicas, which pack the
    # servers past 80% and the interference then breaks the bound for every rule, the oracle included.
    lat = o["slices"]["URLLC"]["latency_ms"]

    def p99(x):
        x["orchestration"]["latency_percentile"] = {"URLLC": 99}
        x["orchestration"]["slices"]["URLLC"]["latency_ms"] = 2 * lat

    out += [(f"URLLC SLA on p99 latency <= {2 * lat:g} ms (default: mean <= {lat:g} ms)", p99)]
    return out


def _job(i, src):
    cfg = load_config()
    name, edit = settings(cfg)[i]
    c = copy.deepcopy(cfg)
    edit(c)
    d = load_dataset(c)
    b = d["bounds"]
    demand, fcs = make_forecasts(d, c)
    rule = tune_rule(c, demand, fcs[src], b[2], b[3])
    fc = fcs[src].pick(rule[2]) if len(rule) == 3 else fcs[src]
    r = run_rule(c, demand, fc, rule[0], b[3], b[4], rule[1])
    print(f"  {name}: {src}", flush=True)
    return dict(cost=r["cost"].mean((1, 2)), sla=(100 * r["violated"].mean((0, 1, 2))).tolist(),
                cores=float(r["cores"].sum(-1).mean()))


def plot(table, out):
    names = list(table)
    fig, ax = plt.subplots(figsize=(10, 0.5 * len(names) + 1.6))
    for s, col, off in [("Linear AR", ORANGE, 0.22), ("SAGATx", BLUE, 0.0), ("Oracle", MUTED, -0.22)]:
        for i, n in enumerate(names):
            v = table[n][s]["vs_reactive"]
            y = len(names) - 1 - i + off
            ax.plot(v[1:], [y, y], color=col, lw=2, solid_capstyle="round")
            ax.plot(v[0], y, "o", color=col, ms=6, mec="white", mew=1, label=s if i == 0 else None)
    ax.axvline(0, color=MUTED, lw=1.2, ls=(0, (6, 4)))
    ax.set_yticks(range(len(names)), names[::-1], color=INK, fontsize=8.5)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    ax.set_xlabel("Cost change against the reactive rule, re-tuned per setting (%, 95% interval; left is cheaper)",
                  color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.grid(axis="x", color="#e6e6e6")
    fig.tight_layout()
    fig.savefig(out / "sensitivity.png", dpi=200, facecolor="white")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    ap.add_argument("--only", nargs="*", help="rerun the settings whose names contain these words; keep the others "
                    "from the previous sensitivity.json")
    ap.add_argument("--plot", action="store_true", help="only redraw the figure from sensitivity.json")
    a = ap.parse_args()
    t0 = time.time()
    cfg = load_config()
    out = out_dir(cfg, "results")
    out.mkdir(parents=True, exist_ok=True)
    if a.plot:
        return plot(json.load(open(out / "sensitivity.json")), out)
    d = load_dataset(cfg)
    _, fcs = make_forecasts(d, cfg)
    sources = [s for s in SOURCES if s in fcs]
    names = [n for n, _ in settings(cfg)]
    old = json.load(open(out / "sensitivity.json")) if a.only and (out / "sensitivity.json").exists() else {}
    redo = [i for i, n in enumerate(names) if not a.only or any(w in n for w in a.only) or n not in old]
    jobs = [(i, s) for i in redo for s in sources]
    res = dict(zip(jobs, run_parallel(_job, jobs, a.jobs)))
    rng = np.random.default_rng(0)
    table = {}
    for i, n in enumerate(names):
        if i not in redo:
            table[n] = old[n]
            continue
        ref, lar = res[i, "Persistence"]["cost"], res[i, "Linear AR"]["cost"]
        table[n] = {s: dict(cost=float(res[i, s]["cost"].mean()), sla=res[i, s]["sla"], cores=res[i, s]["cores"],
                            vs_reactive=paired_ci(res[i, s]["cost"], ref, rng),
                            vs_linear_ar=paired_ci(res[i, s]["cost"], lar, rng)) for s in sources}
    json.dump(table, open(out / "sensitivity.json", "w"), indent=1)

    rows = ["| Setting | " + " | ".join(f"{LABEL[s]} vs reactive" for s in sources if s != "Persistence")
            + " | SAGATx vs linear AR |", "|:--|" + "--:|" * len(sources)]
    for n, r in table.items():
        cells = ["{:+.1f}% ({:+.1f}, {:+.1f})".format(*r[s]["vs_reactive"]) for s in sources if s != "Persistence"]
        cells.append("{:+.1f}% ({:+.1f}, {:+.1f})".format(*r["SAGATx"]["vs_linear_ar"]))
        rows.append(f"| {n} | " + " | ".join(cells) + " |")
    md = "\n".join(rows)
    (out / "sensitivity.md").write_text(md + "\n", encoding="utf-8")
    print("\n" + md)

    plot(table, out)
    print(f"\nSensitivity took {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
