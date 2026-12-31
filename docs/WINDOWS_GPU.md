# Running on Windows with an NVIDIA GPU

Written for a 14th-gen Core i5, RTX 3050 6 GB, 24 GB RAM, Windows 10/11. Run everything in **PowerShell**.

Only `train_forecaster.py` uses the GPU; it trains 4 models at once there, because one small model alone leaves the GPU mostly idle. `train_hmarl.py` and `evaluate.py` run the NumPy simulator, whose steps are too small and sequential to gain from a GPU. Instead they run their independent jobs (rule tunings, agent trainings, agent evaluations) in parallel CPU processes, 8 by default (`--jobs N`). Every job seeds itself, so the number of processes does not change the results.

## 0. Once: driver and Python

1. Update the NVIDIA driver (GeForce Experience / NVIDIA App, or nvidia.com/drivers). Then check:

   ```powershell
   nvidia-smi
   ```

   The top right must say `CUDA Version: 13.2` or higher. If it is lower, the driver is too old for the PyTorch build below. You do **not** need to install the CUDA Toolkit; PyTorch brings its own.

2. Install Python 3.12 (64-bit) from python.org, with "Add python.exe to PATH" ticked. PyTorch 2.15 needs Python 3.11 or newer. Check:

   ```powershell
   py -3.12 --version
   ```

## 1. Create the environment

Unzip the project, for example to `C:\Projects\5g_sfc_orchestration`, then:

```powershell
cd C:\Projects\5g_sfc_orchestration
py -3.12 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass   # lets this window run the activate script
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

## 2. Install PyTorch with CUDA, then the rest

The CUDA build must go in **first**. The plain `pip install torch` on Windows is CPU-only.

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu132
pip install -r requirements.txt
```

If the PyTorch site (https://pytorch.org/get-started/locally/) shows a newer CUDA option for your setup, that command works too.

## 3. Check that PyTorch sees the GPU

```powershell
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
```

Expected: a version ending in `+cu132`, then `True`, then `NVIDIA GeForce RTX 3050 ...`. If it prints `+cpu` or `False`, run
`pip uninstall -y torch` and repeat step 2.

## 4. Run the full pipeline

```powershell
python -m data.make_data
python -m data.preprocess
python train_forecaster.py | Tee-Object logs_forecaster.txt
python train_hmarl.py      | Tee-Object logs_hmarl.txt
python evaluate.py         | Tee-Object logs_evaluate.txt
python -m pytest -q
```

`train_forecaster.py` prints `Training on cuda (NVIDIA GeForce RTX 3050 ...)` on its first line. If it says `cpu`, step 3 failed.

Outputs: `results/` (tables, figures, `metrics.json`); `evaluate.py` also rewrites the tables in `README.md`.

## Options

```powershell
python train_forecaster.py --device cpu          # force the CPU
python train_forecaster.py --only SAGATx --seeds 0   # one model, one seed
python train_forecaster.py --jobs 2              # fewer models on the GPU at once
python train_hmarl.py --jobs 4                   # fewer CPU processes (also evaluate.py)
```

The default comes from `prediction.device` in `config.yaml` (`auto`).

## Notes

- The models are small (about 33k parameters, batch size 32). One SAGATx epoch on Milan takes 16 s on the RTX 3050 against 26 s on the CPU; with 4 models at once the GPU is fully busy. Do not raise `batch_size` just to use the GPU more, because that changes the results.
- Measured on this PC (17 Dec 2026): Milan forecasters 27 min on the GPU; synthetic evaluation 17 min with 8 processes (about 2 h serial before).
- With the GNN baselines and the quantile net (18 Dec 2026): Milan forecasters about 45 min, each extra Milan window about 15 min (one seed), `sensitivity.py` 20 min on Milan and 60 min on synthetic (8 processes). `run_windows.py` runs the GPU training of one window while the CPU evaluates the previous ones (`--parallel-evals 2`).
- GPU and CPU runs give slightly different numbers. Use numbers from this PC throughout the paper and presentation.
- Do not reuse the old "98.2%" or "58.6%" figures; see `docs/AUDIT.md`.

## Real data: Telecom Italia Milan (1 Nov 2013 to 1 Jan 2014)

Put the 62 daily files (`sms-call-internet-mi-2013-11-01.txt` ... `sms-call-internet-mi-2014-01-01.txt`) in `data\raw\milan`, then, in the same activated window:

```powershell
$env:SFC_CONFIG = "config_milan.yaml"
python -m data.make_data --real data\raw\milan   # reads 8 files at once (--workers N); about 1 GB RAM each
python -m data.preprocess
python train_forecaster.py | Tee-Object logs_milan_forecaster.txt
python train_hmarl.py      | Tee-Object logs_milan_hmarl.txt
python evaluate.py         | Tee-Object logs_milan_evaluate.txt
Remove-Item Env:SFC_CONFIG                     # back to the synthetic config
```

`make_data` lists each file as it reads it, then prints the date range (it should say `2013-11-01 00:00 to 2014-01-01 23:50 Milan time, 62.0 days`) and how many 10-minute bins were missing and interpolated. If the day count is not 62, a file is missing or truncated.

The test period (19 Dec to 1 Jan) holds Christmas and New Year; `results_milan\tables.md` also scores the days before and from 24 Dec separately. Results go to `results_milan\` (tables in `results_milan\tables.md`) and models to `checkpoints_milan\`. The synthetic results and README tables are left as they are. `$env:SFC_CONFIG` lasts only for that PowerShell window; set it again in a new window.
