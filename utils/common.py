"""Config loading, seeding and the fixed names shared across the project."""
import os
import random
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
SLICES = ["eMBB", "URLLC", "mMTC"]
BINS_PER_DAY = 144  # 10-minute telemetry


def load_config(path=None):
    """Read config.yaml, or the file named by the SFC_CONFIG environment variable
    (e.g. config_milan.yaml), relative to the project folder."""
    path = Path(path or os.environ.get("SFC_CONFIG") or "config.yaml")
    with open(path if path.is_absolute() else ROOT / path) as f:
        cfg = yaml.safe_load(f)
    paths = cfg.setdefault("paths", {})
    paths.setdefault("checkpoints", "checkpoints")
    paths.setdefault("results", "results")
    paths.setdefault("update_readme", True)
    return cfg


def out_dir(cfg, kind):
    """Folder for 'checkpoints' or 'results', so real-data runs do not overwrite synthetic ones."""
    return ROOT / cfg["paths"][kind]


def seed_everything(seed):
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def get_device(pref="auto"):
    """'auto' picks the first CUDA GPU if PyTorch can use one, otherwise the CPU."""
    import torch
    pref = str(pref or "auto").lower()
    if pref == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if pref.startswith("cuda") and not torch.cuda.is_available():
        print(f"Warning: device '{pref}' requested but PyTorch has no CUDA support here; using the CPU.", flush=True)
        return torch.device("cpu")
    return torch.device(pref)


# ---- parallel jobs ---------------------------------------------------------
# Every job seeds itself, so results do not depend on how many run at once.
DEFAULT_JOBS = max(1, min(8, (os.cpu_count() or 2) // 2))


def _one_thread():
    import torch
    torch.set_num_threads(1)


def run_parallel(fn, jobs, workers=DEFAULT_JOBS):
    """[fn(*args) for args in jobs], in `workers` processes; results keep the job order.
    fn must be a module-level function. Each process gets one CPU thread."""
    jobs = [tuple(j) for j in jobs]
    workers = max(1, min(int(workers or 1), len(jobs)))
    if workers == 1:
        return [fn(*j) for j in jobs]
    from concurrent.futures import ProcessPoolExecutor
    for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(v, "1")                  # inherited by the worker processes
    with ProcessPoolExecutor(workers, initializer=_one_thread) as pool:
        futures = [pool.submit(fn, *j) for j in jobs]
        return [f.result() for f in futures]
