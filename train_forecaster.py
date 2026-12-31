"""Train SAGATx, its ablations and the GRU baseline; store out-of-sample forecasts."""
import argparse
import json
import time

import numpy as np
import torch

from models.baselines.forecasters import GRUForecaster, windows
from models.baselines.st_gnn import DCRNN, STGCN, GraphWaveNet
from models.sagatx.model import SAGATx, gaussian_nll
from utils.common import DEFAULT_JOBS, ROOT, get_device, load_config, out_dir, run_parallel, seed_everything

VARIANTS = {
    "SAGATx": {},
    "SAGATx w/o graph": dict(use_graph=False),
    "SAGATx w/o cross-slice": dict(use_slice=False),
    "GRU": None,
    "STGCN": STGCN,
    "Graph WaveNet": GraphWaveNet,
    "DCRNN": DCRNN,
}


GNN_BASELINES = ("STGCN", "Graph WaveNet", "DCRNN")


def build(name, d, p):
    if name == "GRU":
        return GRUForecaster(input_window=p["input_window"], output_window=p["output_window"])
    if name in GNN_BASELINES:
        return VARIANTS[name](d["adj"], input_window=p["input_window"], output_window=p["output_window"])
    keys = ("input_window", "output_window", "d_model", "num_heads", "num_layers", "dropout")
    return SAGATx(d["adj"], **{k: p[k] for k in keys}, **VARIANTS[name])


def split_index(bounds, k, T, H):
    """Forecast origins whose whole target window stays inside split k."""
    return np.arange(max(bounds[k] - 1, T - 1), bounds[k + 1] - H)


def to_device(d, device):
    """Copy of the dataset with the traffic tensors on `device` (about 11 MB, so it fits any GPU)."""
    return {**d, "tz": d["tz"].to(device), "tclim": d["tclim"].to(device)}


def batch(d, idx, T, H):
    """Windows gathered on whatever device d["tz"] lives on."""
    h, f = (torch.as_tensor(a, device=d["tz"].device) for a in windows(idx, T, H))
    return d["tz"][h], d["tclim"][torch.cat([h, f], 1)], d["tz"][f]


@torch.no_grad()
def predict(model, d, idx, p, bs=64):
    """Forecasts for origins idx, returned as NumPy arrays on the CPU."""
    model.eval()
    device = next(model.parameters()).device
    d = to_device(d, device)
    mu, lv = [], []
    for i in range(0, len(idx), bs):
        m, v = model(*batch(d, idx[i:i + bs], p["input_window"], p["output_window"])[:2])
        mu.append(m.float().cpu())
        lv.append(v.float().cpu())
    return torch.cat(mu).numpy(), torch.cat(lv).numpy()


def train(name, d, p, seed, device="cpu", log=print):
    seed_everything(seed)
    if not name.startswith("SAGATx"):              # baselines get a larger budget, so none is under-trained
        p = dict(p, epochs=p.get("baseline_epochs", p["epochs"]), patience=p.get("baseline_patience", p["patience"]))
    T, H = p["input_window"], p["output_window"]
    model = build(name, d, p).to(device)
    d = to_device(d, device)
    opt = torch.optim.AdamW(model.parameters(), lr=p["learning_rate"], weight_decay=p["weight_decay"])
    tr, va = split_index(d["bounds"], 0, T, H), split_index(d["bounds"], 1, T, H)
    steps = len(tr) // p["batch_size"]
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, p["learning_rate"], total_steps=steps * p["epochs"], pct_start=0.15)
    best, state, bad, hist = np.inf, None, 0, []
    rng = np.random.default_rng(seed)
    for ep in range(p["epochs"]):
        model.train()
        t0, tot, order = time.time(), torch.zeros((), device=device), rng.permutation(tr)
        for i in range(steps):
            x, c, y = batch(d, order[i * p["batch_size"]:(i + 1) * p["batch_size"]], T, H)
            loss = gaussian_nll(*model(x, c), y)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += loss.detach()                                       # no GPU sync every step
        tot = tot.item()
        mu, lv = predict(model, d, va, p)
        y = d["z"][windows(va, T, H)[1]]
        val = float(0.5 * (lv + (y - mu) ** 2 * np.exp(-lv)).mean())
        hist.append(dict(epoch=ep + 1, train_nll=tot / steps, val_nll=val, val_mae=float(abs(y - mu).mean())))
        log(f"{name:24s} seed {seed} ep {ep + 1:2d} train {tot / steps:.4f} val {val:.4f} mae {hist[-1]['val_mae']:.4f} ({time.time() - t0:.0f}s)")
        if val < best - 1e-4:
            best, bad, state = val, 0, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= p["patience"]:
                break
    model.load_state_dict(state)                                       # copies back onto the model's device
    return model, hist


def load_dataset(cfg):
    d = dict(np.load(ROOT / cfg["data"]["processed_file"]))
    d["tz"], d["tclim"] = torch.from_numpy(d["z"]), torch.from_numpy(d["clim"])
    return d


def slug(name, seed):
    return name.replace("/", "").replace(" ", "_") + f"_s{seed}"


def train_and_save(name, seed, device):
    """One (model, seed) job: train, then store weights, out-of-sample forecasts and history."""
    cfg = load_config()
    p, d = cfg["prediction"], load_dataset(cfg)
    t0 = time.time()
    model, hist = train(name, d, p, seed, torch.device(device), log=lambda s: print(s, flush=True))
    idx = np.arange(d["bounds"][1] - 1, d["bounds"][-1] - p["output_window"])   # every bin after fc_train
    mu, lv = predict(model, d, idx, p)
    stem = out_dir(cfg, "checkpoints") / slug(name, seed)
    torch.save({k: v.cpu() for k, v in model.state_dict().items()}, f"{stem}.pt")   # loads on any machine
    np.savez_compressed(f"{stem}_forecast.npz", idx=idx, mu=mu, logvar=lv)
    json.dump(hist, open(f"{stem}_history.json", "w"), indent=1)
    print(f"[done] {name} seed {seed} ({time.time() - t0:.0f}s)", flush=True)


def train_cost_aware(seed=0):
    """Site-level quantile forecaster (CPU, about a minute); stores quantiles for every origin."""
    from models.baselines.controllers import site_demand
    from models.baselines.cost_aware import CostAwareForecaster
    import pandas as pd
    cfg = load_config()
    p, d = cfg["prediction"], load_dataset(cfg)
    demand, _, _ = site_demand(d, cfg)
    start = pd.Timestamp(str(np.load(ROOT / cfg["data"]["raw_file"])["start"]))
    times = pd.date_range(start, periods=len(demand), freq="10min")
    model = CostAwareForecaster(p["input_window"], p["output_window"]).fit(
        demand, d["slot"], np.asarray(times.dayofweek >= 5), d["bounds"], seed, log=lambda s: print(s, flush=True))
    idx = np.arange(d["bounds"][1] - 1, d["bounds"][-1] - p["output_window"])
    np.savez_compressed(out_dir(cfg, "checkpoints") / f"CostAware_s{seed}_forecast.npz",
                        idx=idx, q=model.predict(idx).astype(np.float32), taus=model.taus)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", choices=list(VARIANTS) + ["Cost-aware"], default=list(VARIANTS) + ["Cost-aware"])
    ap.add_argument("--seeds", nargs="+", type=int)
    ap.add_argument("--device", help="auto, cpu, cuda or cuda:N (default: prediction.device in config.yaml)")
    ap.add_argument("--jobs", type=int, help="models trained at once (default: 4 on a GPU, otherwise "
                    f"{DEFAULT_JOBS}). The models are small, so one alone leaves the GPU mostly idle")
    a = ap.parse_args()
    cfg = load_config()
    p = cfg["prediction"]
    device = get_device(a.device or p.get("device", "auto"))
    jobs = a.jobs or (4 if device.type == "cuda" else DEFAULT_JOBS)
    print(f"Training on {device}" + (f" ({torch.cuda.get_device_name(device)})" if device.type == "cuda" else "")
          + f", {jobs} at a time", flush=True)
    out_dir(cfg, "checkpoints").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    nets = [n for n in a.only if n in VARIANTS]
    run_parallel(train_and_save, [(name, seed, str(device)) for seed in a.seeds or p["seeds"] for name in nets], jobs)
    if "Cost-aware" in a.only:
        train_cost_aware()
    print(f"All forecasters trained in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
