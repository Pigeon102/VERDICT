#!/bin/bash
# RF-DETR-M failed twice before the trust_checkpoint fix was actually
# uploaded (edited locally but forgot to scp it up before restarting the
# queue) -- by the time the fix landed, D-FINE-M was already mid-training.
# Rather than kill it, this waits for the current queue (D-FINE-M ->
# RT-DETRv4-M) to finish, then runs RF-DETR-M with the fix in place.
set -uo pipefail
cd /home/jovyan/work/traffic-sign-dath
source .venv/bin/activate
export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python
export PYTHONUNBUFFERED=1

echo "[rfdetr-retry $(date)] waiting for D-FINE-M / RT-DETRv4-M queue to finish..."
while pgrep -f "configs/dfine/dfine_hgnetv2_m_vntraffic.yml" > /dev/null || pgrep -f "configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml" > /dev/null; do
  sleep 30
done
echo "[rfdetr-retry $(date)] queue clear. Starting RF-DETR-M..."
python scripts/patched_run.py scripts/train_rfdetr.py 2>&1 | tee logs/E1_rfdetr_m_train.log
rc=${PIPESTATUS[0]}
if [ "$rc" -ne 0 ] && grep -Eqi "out of memory|NVML_SUCCESS|CUDACachingAllocator" logs/E1_rfdetr_m_train.log; then
  echo "[rfdetr-retry $(date)] RF-DETR-M OOM'd at batch_size=16, retrying at batch_size=8/grad_accum=2..."
  sed -i 's/batch_size=16,/batch_size=8,/; s/grad_accum_steps=1,/grad_accum_steps=2,/' scripts/train_rfdetr.py
  python scripts/patched_run.py scripts/train_rfdetr.py 2>&1 | tee -a logs/E1_rfdetr_m_train.log
fi
echo "[rfdetr-retry $(date)] RF-DETR-M finished."
