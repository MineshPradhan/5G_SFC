#!/usr/bin/env bash
# Robustness additions (18 Dec 2026): HPA baseline in every evaluation, tuning-period study,
# non-holiday test period (Milan and Trentino, forecasters retrained), then the nine windows with HPA.
# 5 CPU workers (8 ran this 24 GB PC out of memory), 3 forecasters at once on the GPU.
set -eo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
J=5
cfg() { case $1 in trentino) echo config_trentino.yaml ;; milan) echo config_milan.yaml ;; synth) echo config.yaml ;;
        milan_nh) echo config_milan_nh.yaml ;; trentino_nh) echo config_trentino_nh.yaml ;; esac; }
for ds in trentino milan synth; do
  SFC_CONFIG=$(cfg $ds) python evaluate.py --jobs $J 2>&1 | tee "logs_${ds}_evaluate.txt" > /dev/null
  echo "=== $ds evaluate (with HPA) done $(date +%H:%M)"
done
for ds in trentino milan synth; do
  SFC_CONFIG=$(cfg $ds) python tuning_periods.py --jobs $J 2>&1 | tee "logs_${ds}_tuning_periods.txt" > /dev/null
  echo "=== $ds tuning periods done $(date +%H:%M)"
done
for ds in milan_nh trentino_nh; do
  export SFC_CONFIG=$(cfg $ds)
  python -m data.preprocess 2>&1 | tee "logs_${ds}_preprocess.txt" > /dev/null
  python train_forecaster.py --jobs 3 2>&1 | tee "logs_${ds}_forecaster.txt" > /dev/null
  echo "=== $ds forecasters done $(date +%H:%M)"
  python train_hmarl.py --jobs $J 2>&1 | tee "logs_${ds}_hmarl.txt" > /dev/null
  echo "=== $ds hmarl done $(date +%H:%M)"
  python evaluate.py --jobs $J 2>&1 | tee "logs_${ds}_evaluate.txt" > /dev/null
  echo "=== $ds evaluate done $(date +%H:%M)"
  unset SFC_CONFIG
done
for f in configs/windows/milan_r*.yaml; do
  w=$(basename $f .yaml); w=${w#milan_}
  SFC_CONFIG=$f python evaluate.py --jobs $J 2>&1 | tee "logs_windows/${w}_evaluate.txt" > /dev/null
  echo "=== window $w done $(date +%H:%M)"
done
python run_windows.py --aggregate 2>&1 | tee logs_windows_aggregate.txt > /dev/null
echo "=== windows aggregated $(date +%H:%M)"
