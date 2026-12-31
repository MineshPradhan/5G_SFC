#!/usr/bin/env bash
# GPU queue for the conference additions: baselines on Milan and synthetic, then the windows.
set -eo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
SFC_CONFIG=config_milan.yaml python train_forecaster.py --only GRU STGCN "Graph WaveNet" DCRNN --jobs 4 2>&1 | tee logs_milan_forecaster_baselines.txt
echo "=== milan baselines done"
python train_forecaster.py --only GRU STGCN "Graph WaveNet" DCRNN Cost-aware --jobs 4 2>&1 | tee logs_synth_forecaster_baselines.txt
echo "=== synthetic baselines done"
python run_windows.py 2>&1 | tee logs_windows.txt
echo "=== windows done"
