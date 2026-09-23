#!/bin/bash
# E1 detector bake-off queue runner: trains detectors sequentially on the
# single 20GB MIG slice (can't co-schedule multiple heavy training jobs).
# Meant to run inside a tmux window so progress bars stay visible.
#
# Early stopping:
#   - YOLO26-M: native (`patience=7` in the ultralytics CLI call, already
#     running).
#   - RF-DETR-M: native (`early_stopping=True, early_stopping_patience=7`
#     in scripts/train_rfdetr.py).
#   - D-FINE-M / RT-DETRv4-M: neither repo has built-in early stopping (they
#     always run the full configured epoch schedule), so we watch their
#     per-epoch `log.txt` externally via scripts/early_stop_watcher.py and
#     SIGTERM the training process once mAP50:95 hasn't improved for 7
#     epochs. Checkpoints already saved (best_stg1/2.pth) remain valid.
#
# Batch sizes: D-FINE-M/RT-DETRv4-M's official recipe batch (32) is a
# *distributed* total (4 GPUs x 8/GPU per their own comments), and running
# the full 32 as one real single-GPU batch reliably crashes on this MIG
# slice (NVML_SUCCESS assert in CUDACachingAllocator -- this MIG partition
# can't gracefully report OOM via NVML, so real memory exhaustion surfaces
# as an internal assert instead of a clean "CUDA out of memory" error).
# Verified batch=8 (the actual per-GPU size the recipe was tuned at) runs
# stably; that's what's used below, with a smaller fallback in case.
set -uo pipefail
cd /home/jovyan/work/traffic-sign-dath
source .venv/bin/activate
export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python
export PYTHONUNBUFFERED=1
PATIENCE=7

echo "[queue $(date)] waiting for YOLO26-M to finish..."
while pgrep -f "yolo detect train" > /dev/null; do sleep 30; done
echo "[queue $(date)] YOLO26-M done. Starting RF-DETR-M..."
python scripts/patched_run.py scripts/train_rfdetr.py 2>&1 | tee logs/E1_rfdetr_m_train.log
rc=${PIPESTATUS[0]}
if [ "$rc" -ne 0 ] && grep -Eqi "out of memory|NVML_SUCCESS|CUDACachingAllocator" logs/E1_rfdetr_m_train.log; then
  echo "[queue $(date)] RF-DETR-M OOM'd at batch_size=16, retrying at the original batch_size=8/grad_accum=2..."
  sed -i 's/batch_size=16,/batch_size=8,/; s/grad_accum_steps=1,/grad_accum_steps=2,/' scripts/train_rfdetr.py
  python scripts/patched_run.py scripts/train_rfdetr.py 2>&1 | tee -a logs/E1_rfdetr_m_train.log
fi
echo "[queue $(date)] RF-DETR-M finished."

run_with_early_stop () {
  # $1=repo_dir (relative to project root), $2=config_path (relative to repo_dir),
  # $3=output_dir (absolute), $4=log_name, $5=batch_size, $6=fallback_batch_size
  local repo_dir="$1" config="$2" out_dir="$3" log_name="$4" batch="$5" fallback_batch="$6"
  local log_file="/home/jovyan/work/traffic-sign-dath/logs/${log_name}"

  cd "$repo_dir"
  python ../../scripts/patched_run.py train.py -c "$config" --use-amp --seed=0 -d cuda:0 \
    -u train_dataloader.total_batch_size="$batch" \
    > >(tee "$log_file") 2>&1 &
  local train_pid=$!

  python ../../scripts/early_stop_watcher.py "$out_dir" "$train_pid" --patience "$PATIENCE" \
    > "${log_file%.log}_earlystop.log" 2>&1 &
  local watcher_pid=$!

  wait "$train_pid"
  local rc=$?
  kill "$watcher_pid" 2>/dev/null

  if [ "$rc" -ne 0 ] && grep -Eqi "out of memory|NVML_SUCCESS|CUDACachingAllocator" "$log_file"; then
    echo "[queue $(date)] $(basename "$repo_dir") OOM'd at batch=$batch, retrying at batch=$fallback_batch..."
    python ../../scripts/patched_run.py train.py -c "$config" --use-amp --seed=0 -d cuda:0 \
      -u train_dataloader.total_batch_size="$fallback_batch" \
      > >(tee -a "$log_file") 2>&1 &
    train_pid=$!

    python ../../scripts/early_stop_watcher.py "$out_dir" "$train_pid" --patience "$PATIENCE" \
      >> "${log_file%.log}_earlystop.log" 2>&1 &
    watcher_pid=$!

    wait "$train_pid"
    kill "$watcher_pid" 2>/dev/null
  fi
  cd /home/jovyan/work/traffic-sign-dath
}

echo "[queue $(date)] Starting D-FINE-M (with external early stopping, patience=$PATIENCE)..."
run_with_early_stop \
  detectors/D-FINE \
  configs/dfine/dfine_hgnetv2_m_vntraffic.yml \
  /home/jovyan/work/traffic-sign-dath/results/E1_detector_bakeoff/dfine_m \
  E1_dfine_m_train.log \
  8 4
echo "[queue $(date)] D-FINE-M finished."

echo "[queue $(date)] Starting RT-DETRv4-M (with external early stopping, patience=$PATIENCE)..."
run_with_early_stop \
  detectors/RT-DETRv4 \
  configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml \
  /home/jovyan/work/traffic-sign-dath/results/E1_detector_bakeoff/rtdetrv4_m \
  E1_rtdetrv4_m_train.log \
  8 4
echo "[queue $(date)] RT-DETRv4-M finished."

echo "[queue $(date)] E1 queue script finished. All 4 detectors trained."
