#!/usr/bin/env bash
# Full pipeline for one dataset. Usage:  bash run_pipeline.sh synth|milan|trentino [forecaster|hmarl|evaluate ...]
# Forecasters train on the GPU if PyTorch has one; the simulator stages run in parallel CPU processes.
set -eo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
case "$1" in
  milan) export SFC_CONFIG=config_milan.yaml ;;
  trentino) export SFC_CONFIG=config_trentino.yaml ;;
  synth) unset SFC_CONFIG ;;
  *) echo "usage: $0 synth|milan|trentino [stages]"; exit 1 ;;
esac
tag=$1; shift
for stage in ${@:-forecaster hmarl evaluate}; do
  case $stage in
    forecaster) python train_forecaster.py ;;
    hmarl)      python train_hmarl.py ;;
    evaluate)   python evaluate.py ;;
    sensitivity) python sensitivity.py ;;
  esac 2>&1 | tee "logs_${tag}_${stage}.txt"
done
