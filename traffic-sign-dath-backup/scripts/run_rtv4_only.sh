#!/bin/bash
# Standalone re-run of just RT-DETRv4-M (D-FINE-M already stopped/done,
# this restarts RT-DETRv4-M fresh to pick up the tqdm progress-bar patch).
set -uo pipefail
cd /home/jovyan/work/traffic-sign-dath
source .venv/bin/activate
export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python
export PYTHONUNBUFFERED=1
PATIENCE=7

echo "[rtv4-only $(date)] Starting RT-DETRv4-M..."
cd detectors/RT-DETRv4
python ../../scripts/patched_run.py train.py -c configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml --use-amp --seed=0 -d cuda:0 \
  -u train_dataloader.total_batch_size=8 \
  > >(tee /home/jovyan/work/traffic-sign-dath/logs/E1_rtdetrv4_m_train.log) 2>&1 &
train_pid=$!

python ../../scripts/early_stop_watcher.py /home/jovyan/work/traffic-sign-dath/results/E1_detector_bakeoff/rtdetrv4_m "$train_pid" --patience "$PATIENCE" \
  > /home/jovyan/work/traffic-sign-dath/logs/E1_rtdetrv4_m_earlystop.log 2>&1 &
watcher_pid=$!

wait "$train_pid"
rc=$?
kill "$watcher_pid" 2>/dev/null

if [ "$rc" -ne 0 ] && grep -Eqi "out of memory|NVML_SUCCESS|CUDACachingAllocator" /home/jovyan/work/traffic-sign-dath/logs/E1_rtdetrv4_m_train.log; then
  echo "[rtv4-only $(date)] RT-DETRv4-M OOM'd at batch=8, retrying at batch=4..."
  python ../../scripts/patched_run.py train.py -c configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml --use-amp --seed=0 -d cuda:0 \
    -u train_dataloader.total_batch_size=4 \
    > >(tee -a /home/jovyan/work/traffic-sign-dath/logs/E1_rtdetrv4_m_train.log) 2>&1 &
  train_pid=$!
  python ../../scripts/early_stop_watcher.py /home/jovyan/work/traffic-sign-dath/results/E1_detector_bakeoff/rtdetrv4_m "$train_pid" --patience "$PATIENCE" \
    >> /home/jovyan/work/traffic-sign-dath/logs/E1_rtdetrv4_m_earlystop.log 2>&1 &
  watcher_pid=$!
  wait "$train_pid"
  kill "$watcher_pid" 2>/dev/null
fi
echo "[rtv4-only $(date)] RT-DETRv4-M finished."
