"""Create data/raw/traffic.npz, either synthetic or from real Telecom Italia files.

    python -m data.make_data                         # synthetic (default)
    python -m data.make_data --real /path/to/sms-call-internet-mi/*.txt
    python -m data.make_data --real data/raw/milan          # a folder works too

Output: traffic (T, cells, 3 slices) in 10-minute bins, `start` (ISO date), `source`.
"""
import argparse
import glob
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from utils.common import BINS_PER_DAY, ROOT, load_config


def generate_synthetic(rows, cols, num_days, seed):
    """Daily/weekly rhythm + correlated noise + crowd events that spread between cells.

    The spreading events give neighbouring cells real predictive information.
    This is a modelling assumption: it favours spatial models by construction.
    """
    rng = np.random.default_rng(seed)
    T, N = num_days * BINS_PER_DAY, rows * cols
    hour = (np.arange(T) % BINS_PER_DAY) / 6.0
    weekend = ((np.arange(T) // BINS_PER_DAY) % 7) >= 5
    r, c = np.divmod(np.arange(N), cols)

    # Land use: the centre is business-heavy (midday), the edge residential (evening).
    centre = np.exp(-np.hypot(r - rows / 2, c - cols / 2) / (0.35 * rows))
    business = np.clip(centre + rng.normal(0, 0.1, N), 0, 1)
    bump = lambda mu, w: np.exp(-((hour - mu) ** 2) / (2 * w ** 2))
    day_b = (0.15 + bump(12.5, 3.2)) * np.where(weekend, 0.5, 1.0)
    day_r = 0.2 + bump(20.5, 2.5) + 0.35 * bump(8, 1.5) + 0.2 * weekend * bump(14, 4)
    size = 0.5 + 1.5 * centre + rng.uniform(0, 0.5, N)
    base = size * (day_b[:, None] * business + day_r[:, None] * (1 - business))

    # Crowd events: start in one cell, ramp up, and reach further cells later.
    event = np.zeros((T, N))
    for _ in range(rng.poisson(5 * num_days)):
        t0 = int(rng.integers(T))
        src = int(rng.choice(N, p=size / size.sum()))
        dist = np.hypot(r - r[src], c - c[src])
        onset = dist / rng.uniform(0.4, 0.9)                 # bins until it reaches each cell
        amp = rng.uniform(0.6, 1.8) * np.exp(-dist / rng.uniform(1.5, 3.0))
        span = min(T - t0, 60)
        u = np.arange(span)[:, None] - onset
        shape = np.where(u > 0, (u / 4) * np.exp(1 - np.maximum(u, 0) / 4), 0)
        event[t0:t0 + span] += amp * shape

    def ar_noise(sd, rho=0.8):
        e = rng.normal(0, sd * np.sqrt(1 - rho ** 2), (T, N))
        out = np.empty_like(e)
        out[0] = e[0]
        for t in range(1, T):
            out[t] = rho * out[t - 1] + e[t]
        return out

    lag = lambda x, k: np.concatenate([np.repeat(x[:1], k, 0), x[:-k]])
    embb = 50 * (base + event) * np.exp(ar_noise(0.12)) + rng.normal(0, 2, (T, N))
    urllc = 15 * (0.9 * base + 0.8 * lag(event, 1)) * np.exp(ar_noise(0.12)) + rng.normal(0, 1, (T, N))
    mmtc = 10 * (0.4 * size + 0.6 * base + 0.4 * lag(event, 2)) * np.exp(ar_noise(0.10)) + rng.normal(0, 0.7, (T, N))
    return np.maximum(0, np.stack([embb, urllc, mmtc], -1)).astype(np.float32)


TI_COLUMNS = ["cell", "ms", "country", "sms_in", "sms_out", "call_in", "call_out", "internet"]


def expand_paths(items):
    """Files, folders (every .txt inside) or wildcard patterns. PowerShell does not expand
    wildcards for Python, so the expansion happens here."""
    out = []
    for item in map(str, items):
        p = Path(item)
        if p.is_dir():
            out += p.glob("*.txt")
        elif any(ch in item for ch in "*?["):
            out += map(Path, glob.glob(item))
        else:
            out.append(p)
    out = sorted(set(out))
    if not out:
        raise FileNotFoundError(f"no Telecom Italia files found in {list(items)}")
    missing = [str(f) for f in out if not f.is_file()]
    if missing:
        raise FileNotFoundError(f"not found: {missing}")
    return out


def _read_file(f, ids, chunksize):
    """Sum one daily file over country codes for the cells in ids, reading in chunks
    so a 300 MB file never sits in memory whole."""
    with open(f, encoding="utf-8", errors="replace") as fh:
        first = fh.readline()
    sep = "\t" if "\t" in first else ","
    skip = 0 if first.split(sep)[0].strip().strip('"').isdigit() else 1    # header line, if any
    if first.count(sep) + 1 != len(TI_COLUMNS):
        raise ValueError(f"{f}: expected {len(TI_COLUMNS)} columns ({', '.join(TI_COLUMNS)}), got {first.count(sep) + 1}")
    dtype = {c: np.float32 for c in TI_COLUMNS[3:]} | {"cell": np.int32, "ms": np.int64}
    parts = []
    for chunk in pd.read_csv(f, sep=sep, header=None, skiprows=skip, names=TI_COLUMNS,
                             usecols=[c for c in TI_COLUMNS if c != "country"], dtype=dtype, chunksize=chunksize):
        chunk = chunk[chunk.cell.isin(ids)]
        if len(chunk):
            parts.append(chunk.groupby(["ms", "cell"]).sum(min_count=0))      # blank fields count as 0
    return parts


def load_telecom_italia(files, rows, cols, top_left=(45, 45), chunksize=2_000_000, log=print, workers=1, grid=(100, 100)):
    """Read the Milan 'SMS, Call, Internet' files and keep a rows x cols window.

    Columns (tab separated, no header): square id, interval start (ms since the epoch,
    UTC), country code, sms-in, sms-out, call-in, call-out, internet. Rows are split by
    country code and summed here; blank fields mean no activity. Square ids run
    1..10000 over a 100 x 100 grid: id = row * 100 + col + 1 (grid = (rows, cols) of the
    whole release; another city's release, such as Trentino, has another grid).
    Slice proxies: internet -> eMBB, calls -> URLLC, SMS -> mMTC.

    10-minute bins with no record at all for the window (gaps in the collection) are
    filled by linear interpolation and reported; a cell with no record in a bin that
    otherwise has data counts as zero traffic.
    """
    r0, c0 = top_left
    R, C = grid
    if not (0 <= r0 and r0 + rows <= R and 0 <= c0 and c0 + cols <= C):
        raise ValueError(f"window {rows}x{cols} at {top_left} does not fit the {R} x {C} grid")
    ids = np.array([(r0 + i) * C + (c0 + j) + 1 for i in range(rows) for j in range(cols)])
    parts, files, t0 = [], expand_paths(files), time.time()
    workers = max(1, min(workers or 1, len(files)))
    if workers == 1:
        for k, f in enumerate(files, 1):
            parts += _read_file(f, ids, chunksize)
            log(f"  [{k}/{len(files)}] {Path(f).name} ({time.time() - t0:.0f}s)")
    else:                                  # each daily file is independent; results are combined in file order
        with ProcessPoolExecutor(workers) as pool:
            for k, (f, p) in enumerate(zip(files, pool.map(_read_file, files, [ids] * len(files), [chunksize] * len(files))), 1):
                parts += p
                log(f"  [{k}/{len(files)}] {Path(f).name} ({time.time() - t0:.0f}s)")
    if not parts:
        raise ValueError("none of the selected cells appear in these files; check real_top_left")
    df = pd.concat(parts).groupby(level=[0, 1]).sum()
    times = df.index.get_level_values(0)
    lo, hi = times.min(), times.max()
    if ((np.unique(times) - lo) % 600_000).any():
        raise ValueError("interval starts are not on a 10-minute grid")
    ms = np.arange(lo, hi + 1, 600_000)
    present = np.isin(ms, np.unique(times))
    # scatter the records into (bins, cells, slices); absent (bin, cell) pairs stay zero
    ti = ((times - lo) // 600_000).to_numpy()
    ci = np.searchsorted(ids, df.index.get_level_values(1).to_numpy())
    order = np.argsort(ids)
    if not (order == np.arange(len(ids))).all():
        raise ValueError("cell ids must be sorted")
    cube = np.zeros((len(ms), len(ids), 3), np.float64)
    cube[ti, ci, 0] = df.internet.to_numpy()
    cube[ti, ci, 1] = (df.call_in + df.call_out).to_numpy()
    cube[ti, ci, 2] = (df.sms_in + df.sms_out).to_numpy()
    if not present.all():
        cube[~present] = np.nan
        flat = pd.DataFrame(cube.reshape(len(ms), -1)).interpolate(limit_direction="both")
        cube = flat.to_numpy().reshape(cube.shape)
        log(f"  {int((~present).sum())} of {len(ms)} bins had no records and were interpolated")
    start = pd.Timestamp(ms[0], unit="ms", tz="UTC").tz_convert("Europe/Rome")
    end = pd.Timestamp(ms[-1], unit="ms", tz="UTC").tz_convert("Europe/Rome")
    log(f"  {start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M} Milan time, {len(ms) / BINS_PER_DAY:.1f} days, "
        f"{100 * (cube == 0).mean():.1f}% zero values")
    return cube.astype(np.float32), start.strftime("%Y-%m-%dT%H:%M")


def busiest_window(traffic, R, C, rows, cols):
    """Top-left (row, col) of the rows x cols block with the most traffic among blocks whose
    squares all carry traffic (irregular releases such as Trentino have empty squares)."""
    total = traffic.sum((0, 2)).reshape(R, C)
    best, where = -1.0, None
    for r in range(R - rows + 1):
        for c in range(C - cols + 1):
            block = total[r:r + rows, c:c + cols]
            if (block > 0).all() and block.sum() > best:
                best, where = block.sum(), (r, c)
    if where is None:
        raise ValueError("no complete window of that size")
    return where


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--real", nargs="+", help="Telecom Italia .txt files, a folder of them, or a wildcard pattern")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1),
                    help="files read in parallel (each needs about 1 GB of RAM)")
    ap.add_argument("--full-grid", metavar="OUT",
                    help="with --real: keep every square of the release and save it to OUT (one read serves any window)")
    ap.add_argument("--from-full", metavar="FILE", help="cut the configured window from a --full-grid file")
    args = ap.parse_args()
    cfg = load_config()["data"]
    grid = tuple(cfg.get("real_grid", (100, 100)))
    if args.real and args.full_grid:
        traffic, start = load_telecom_italia(args.real, grid[0], grid[1], (0, 0), workers=args.workers, grid=grid)
        out = ROOT / args.full_grid
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez(out, traffic=traffic, start=start, grid=np.array(grid))
        print(f"[OK] full grid {traffic.shape} -> {out}")
        return
    if args.from_full:
        full = np.load(ROOT / args.from_full)
        R, C = (int(v) for v in full["grid"])
        rows, cols = cfg["grid_rows"], cfg["grid_cols"]
        if cfg.get("real_top_left") == "auto":
            r0, c0 = busiest_window(full["traffic"], R, C, rows, cols)
            print(f"  busiest complete {rows} x {cols} window: top-left row {r0}, column {c0}")
        else:
            r0, c0 = cfg.get("real_top_left", (45, 45))
        cells = np.array([(r0 + i) * C + c0 + j for i in range(rows) for j in range(cols)])
        traffic, start, source = full["traffic"][:, cells], str(full["start"]), cfg.get("real_source", "telecom-italia-milan")
    elif args.real:
        if cfg.get("real_top_left") == "auto":
            raise SystemExit("real_top_left: auto needs the whole grid first: add --full-grid FILE, then run --from-full FILE")
        traffic, start = load_telecom_italia(args.real, cfg["grid_rows"], cfg["grid_cols"],
                                             tuple(cfg.get("real_top_left", (45, 45))), workers=args.workers, grid=grid)
        source = cfg.get("real_source", "telecom-italia-milan")
    else:
        traffic = generate_synthetic(cfg["grid_rows"], cfg["grid_cols"], cfg["num_days"], cfg["seed"])
        start, source = "2024-01-01T00:00", "synthetic"
    out = ROOT / cfg["raw_file"]
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, traffic=traffic, start=start, source=source)
    print(f"[OK] {source}: {traffic.shape} (bins, cells, slices) -> {out}")


if __name__ == "__main__":
    main()
