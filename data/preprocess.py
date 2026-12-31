"""Split chronologically, fit all statistics on the first split only, and save.

Two quantities drive every model:
  z     traffic standardised per cell and slice (forecaster-training period only)
  clim  the usual z for that time of day and day type, from the same period
"""
import numpy as np
import pandas as pd

from utils.common import BINS_PER_DAY, ROOT, load_config


def grid_adjacency(rows, cols):
    """Boolean (N, N): the 8 surrounding cells plus the cell itself."""
    r, c = np.divmod(np.arange(rows * cols), cols)
    return (abs(r[:, None] - r) <= 1) & (abs(c[:, None] - c) <= 1)


def site_map(rows, cols):
    """Each grid quadrant is served by one edge site: (N,) site ids 0..3."""
    r, c = np.divmod(np.arange(rows * cols), cols)
    return (r >= rows // 2) * 2 + (c >= cols // 2)


def split_bounds(T, split):
    days = np.array([split[k] for k in ("fc_train", "fc_val", "ctl_train", "test")], float)
    edges = np.concatenate([[0], np.cumsum(days)])
    scale = min(1.0, T / (edges[-1] * BINS_PER_DAY))
    return (edges * BINS_PER_DAY * scale).astype(int)


def climatology(z, slot, weekend, train_end):
    """Mean by (day type, time of day) over the training period, lightly smoothed."""
    clim = np.zeros_like(z)
    for w in (False, True):
        prof = np.zeros((BINS_PER_DAY,) + z.shape[1:])
        for s in range(BINS_PER_DAY):
            m = (slot[:train_end] == s) & (weekend[:train_end] == w)
            if not m.any():                       # no such day type in training
                m = slot[:train_end] == s
            prof[s] = z[:train_end][m].mean(0)
        prof = sum(np.roll(prof, k, 0) for k in (-2, -1, 0, 1, 2)) / 5
        clim[weekend == w] = prof[slot[weekend == w]]
    return clim


def preprocess(traffic, start, cfg):
    T = len(traffic)
    bounds = split_bounds(T, cfg["split"])
    tr = bounds[1]
    mean, std = traffic[:tr].mean(0), traffic[:tr].std(0) + 1e-6
    z = (traffic - mean) / std
    times = pd.date_range(str(start), periods=T, freq="10min")
    slot = (times.hour * 6 + times.minute // 10).to_numpy()
    clim = climatology(z, slot, (times.dayofweek >= 5), tr)
    return dict(traffic=traffic, z=z.astype(np.float32), clim=clim.astype(np.float32),
                mean=mean, std=std, slot=slot, bounds=bounds)


def main():
    cfg = load_config()["data"]
    raw = np.load(ROOT / cfg["raw_file"])
    d = preprocess(raw["traffic"], raw["start"], cfg)
    d.update(adj=grid_adjacency(cfg["grid_rows"], cfg["grid_cols"]),
             site=site_map(cfg["grid_rows"], cfg["grid_cols"]), source=raw["source"])
    out = ROOT / cfg["processed_file"]
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **d)
    print(f"[OK] split edges (bins): {d['bounds'].tolist()} -> {cfg['processed_file']}")


if __name__ == "__main__":
    main()
