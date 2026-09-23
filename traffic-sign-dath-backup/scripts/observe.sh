#!/bin/bash
# Live dashboard for the E1 detector bake-off: shows which job is active,
# its latest progress line, and GPU memory, refreshed every 5s.
cd /home/jovyan/work/traffic-sign-dath || exit 1

while true; do
  clear
  echo "===================== DATH E1 detector bake-off — $(date '+%Y-%m-%d %H:%M:%S') ====================="
  echo
  for job in yolo26m rfdetr_m dfine_m rtdetrv4_m; do
    log="logs/E1_${job}_train.log"
    if [ -f "$log" ]; then
      running="no"
      pgrep -f "$job" > /dev/null 2>&1 && running="?"
      echo "--- $job ---"
      tail -c 300 "$log" | tr '\r' '\n' | tail -3
      echo
    fi
  done
  echo "----------------------------------------------------------------------------------------------"
  echo "GPU memory (nvidia-smi):"
  nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader 2>&1
  echo
  echo "Queue log:"
  tail -5 logs/E1_queue.log 2>/dev/null
  sleep 5
done
