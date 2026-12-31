#!/usr/bin/env bash
# Trentino, second real dataset: preprocess, forecasters (GPU), HMARL, evaluation, sensitivity.
# Needs data/raw/trentino_traffic.npz first (see README, "Second dataset: Trentino").
set -eo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8 SFC_CONFIG=config_trentino.yaml
python -m data.preprocess 2>&1 | tee logs_trentino_preprocess.txt
python train_forecaster.py --jobs 4 2>&1 | tee logs_trentino_forecaster.txt
echo "=== forecasters done"
python train_hmarl.py 2>&1 | tee logs_trentino_hmarl.txt
echo "=== hmarl done"
python evaluate.py 2>&1 | tee logs_trentino_evaluate.txt
echo "=== evaluate done"
python sensitivity.py 2>&1 | tee logs_trentino_sensitivity.txt
echo "=== sensitivity done"
