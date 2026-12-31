"""Tune the rule, then train the hierarchical agents on top of it (several seeds).

Variants:
  HMARL + SAGATx       full system
  HMARL + Persistence  same agents, no learned forecast (is prediction useful to RL?)
  Flat RL + SAGATx     workers only, no site-level agent (is the hierarchy useful?)
"""
import argparse
import json
import time

import torch

from models.baselines.controllers import make_forecasts, tune_rule
from models.hmarl.agents import HMARL
from train_forecaster import load_dataset
from utils.common import DEFAULT_JOBS, load_config, out_dir, run_parallel

VARIANTS = {"HMARL + SAGATx": ("SAGATx", True), "HMARL + Persistence": ("Persistence", True),
            "Flat RL + SAGATx": ("SAGATx", False)}


def path(cfg, name, seed):
    return out_dir(cfg, "checkpoints") / f"{name.replace(' ', '').replace('+', '_')}_s{seed}.pt"


def load_agent(cfg, name, seed):
    s = torch.load(path(cfg, name, seed), weights_only=True)
    agent = HMARL(cfg, s["rule"].numpy(), s["rule_meta"], s["use_meta"])
    agent.worker.load_state_dict(s["worker"])
    agent.meta.load_state_dict(s["meta"])
    return agent


def tune(source):
    cfg = load_config()
    d = load_dataset(cfg)
    demand, fcs = make_forecasts(d, cfg)
    return tune_rule(cfg, demand, fcs[source], d["bounds"][2], d["bounds"][3])


def train_one(name, seed, rule, meta):
    cfg = load_config()
    d = load_dataset(cfg)
    demand, fcs = make_forecasts(d, cfg)
    source, use_meta = VARIANTS[name]
    t0 = time.time()
    agent = HMARL(cfg, rule, meta, use_meta)
    hist = agent.train(demand, fcs[source], d["bounds"][2], d["bounds"][3], seed, log=lambda s: print(f"{name}: {s}", flush=True))
    torch.save(agent.state_dict(), path(cfg, name, seed))
    json.dump(hist, open(path(cfg, name, seed).with_suffix(".json"), "w"))
    print(f"[done] {name} seed {seed} ({time.time() - t0:.0f}s)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", choices=list(VARIANTS), default=list(VARIANTS))
    ap.add_argument("--seeds", nargs="+", type=int)
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS, help="processes run at once (CPU)")
    a = ap.parse_args()
    cfg = load_config()
    t0 = time.time()
    sources = sorted({VARIANTS[n][0] for n in a.only})                 # variants that share a forecast share its rule
    rules = dict(zip(sources, run_parallel(tune, [(s,) for s in sources], a.jobs)))
    for s, (ku, meta) in rules.items():
        print(f"Tuned rule ({s}): k = {ku[0].tolist()}, u = {ku[1].tolist()}, meta = {meta}", flush=True)
    jobs = [(n, seed, *rules[VARIANTS[n][0]]) for n in a.only for seed in a.seeds or cfg["hmarl"]["seeds"]]
    run_parallel(train_one, jobs, a.jobs)
    print(f"All agents trained in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
