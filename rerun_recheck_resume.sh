#!/usr/bin/env bash
# Resume of rerun_recheck.sh after it was stopped for low memory (18 Dec 2026, 12:58):
# last Milan window, window aggregate, then all synthetic stages. 5 workers instead of 8.
set -eo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
J=5
SFC_CONFIG=configs/windows/milan_r65c65.yaml python evaluate.py --jobs $J 2>&1 | tee logs_windows/r65c65_evaluate.txt > /dev/null
echo "=== window r65c65 done $(date +%H:%M)"
python run_windows.py --aggregate 2>&1 | tee logs_windows_aggregate.txt > /dev/null
echo "=== windows aggregated $(date +%H:%M)"
unset SFC_CONFIG
for stage in hmarl evaluate sensitivity packing; do
  case $stage in hmarl) cmd="train_hmarl.py" ;; evaluate) cmd="evaluate.py" ;; sensitivity) cmd="sensitivity.py" ;; packing) cmd="packing_study.py" ;; esac
  python $cmd --jobs $J 2>&1 | tee "logs_synth_${stage}.txt" > /dev/null
  echo "=== synth $stage done $(date +%H:%M)"
done
