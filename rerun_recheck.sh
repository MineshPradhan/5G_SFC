#!/usr/bin/env bash
# Rerun every rule-dependent stage with the re-checked tuner (18 Dec 2026). Forecasters are unchanged.
# Old outputs: archive/original_tuner_2026-12-18/.
set -eo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
for ds in trentino milan synth; do
  case $ds in trentino) export SFC_CONFIG=config_trentino.yaml ;; milan) export SFC_CONFIG=config_milan.yaml ;; synth) unset SFC_CONFIG ;; esac
  for stage in hmarl evaluate sensitivity packing; do
    case $stage in
      hmarl) cmd="train_hmarl.py" ;; evaluate) cmd="evaluate.py" ;; sensitivity) cmd="sensitivity.py" ;; packing) cmd="packing_study.py" ;;
    esac
    python $cmd 2>&1 | tee "logs_${ds}_${stage}.txt" > /dev/null
    echo "=== $ds $stage done $(date +%H:%M)"
  done
  if [ $ds = milan ]; then
    for f in configs/windows/milan_r*.yaml; do
      w=$(basename $f .yaml); w=${w#milan_}
      SFC_CONFIG=$f python evaluate.py 2>&1 | tee "logs_windows/${w}_evaluate.txt" > /dev/null
      echo "=== window $w done $(date +%H:%M)"
    done
    unset SFC_CONFIG; python run_windows.py --aggregate 2>&1 | tee logs_windows_aggregate.txt > /dev/null
    echo "=== windows aggregated"
  fi
done
