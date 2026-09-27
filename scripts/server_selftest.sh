#!/usr/bin/env bash
# Week-1 check of the GPU server: every line must say PASS before long jobs start.
# Run inside the verdict-train env from the repo root:   scripts/server_selftest.sh
#
#   1 GPU visible            nvidia-smi
#   2 torch sees CUDA        and numpy/opencv import together (the NGC numpy 2.x trap)
#   3 unit tests             python -m pytest -q
#   4 E1 checkpoint          downloaded from Release checkpoints-v1 if missing
#   5 detector inference     checkpoint predicts on one image
#   6 resume after kill      train 3 epochs on coco8, kill after epoch 1, resume, finish
#   7 result sync            only if REMOTE is set (scripts/sync_results.sh)
set -uo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
mkdir -p logs results/selftest
declare -a report
ok()   { report+=("PASS  $1"); echo "PASS  $1"; }
bad()  { report+=("FAIL  $1: $2"); echo "FAIL  $1: $2"; }
skip() { report+=("SKIP  $1: $2"); echo "SKIP  $1: $2"; }
W=checkpoints/e1_yolo26m_best.pt

nvidia-smi --query-gpu=name,memory.total --format=csv,noheader > logs/selftest_gpu.txt 2>&1 \
  && ok "1 GPU: $(head -1 logs/selftest_gpu.txt)" || bad "1 GPU" "nvidia-smi failed"

python - > logs/selftest_torch.txt 2>&1 <<'EOF' && ok "2 torch+CUDA ($(tail -1 logs/selftest_torch.txt))" || bad "2 torch+CUDA" "see logs/selftest_torch.txt"
import numpy, torch, cv2
assert torch.cuda.is_available(), "CUDA not available"
torch.from_numpy(numpy.zeros(3))      # breaks when numpy and torch builds disagree
print(f"torch {torch.__version__}, numpy {numpy.__version__}, cv2 {cv2.__version__}")
EOF

python -m pytest -q > logs/selftest_pytest.txt 2>&1 \
  && ok "3 unit tests ($(tail -1 logs/selftest_pytest.txt))" || bad "3 unit tests" "see logs/selftest_pytest.txt"

if [ ! -f "$W" ]; then
  mkdir -p checkpoints
  gh release download checkpoints-v1 -R Pigeon102/VERDICT -D checkpoints -p 'e1_yolo26m_best.pt' > /dev/null 2>&1
fi
[ -f "$W" ] && ok "4 checkpoint $W" || bad "4 checkpoint" "gh release download failed (gh auth login?)"

img="$(find data/00_raw data/01_videos -type f \( -name '*.jpg' -o -name '*.png' \) 2>/dev/null | head -1)"
if [ -f "$W" ]; then
  python - "$W" "${img:-}" > logs/selftest_predict.txt 2>&1 <<'EOF' && ok "5 inference ($(tail -1 logs/selftest_predict.txt))" || bad "5 inference" "see logs/selftest_predict.txt"
import sys, time, numpy as np
from ultralytics import YOLO
m = YOLO(sys.argv[1])
src = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else np.zeros((640, 640, 3), np.uint8)
m.predict(src, verbose=False)
t = time.time(); r = m.predict(src, verbose=False)[0]
print(f"{len(r.boxes)} boxes, {1000 * (time.time() - t):.0f} ms, {len(m.names)} classes")
EOF
else skip "5 inference" "no checkpoint"; fi

if [ -f "$W" ]; then
  rm -rf results/selftest/resume
  yolo train model="$W" data=coco8.yaml epochs=3 imgsz=320 batch=8 project=results/selftest name=resume \
       exist_ok=True > logs/selftest_train.txt 2>&1 &
  pid=$!
  for _ in $(seq 1 180); do [ -f results/selftest/resume/weights/last.pt ] && break; sleep 2; done
  kill -INT "$pid" 2>/dev/null; sleep 3; kill -9 "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  if [ -f results/selftest/resume/weights/last.pt ]; then
    yolo train resume model=results/selftest/resume/weights/last.pt > logs/selftest_resume.txt 2>&1
    rows=$(($(wc -l < results/selftest/resume/results.csv 2>/dev/null || echo 1) - 1))
    [ "$rows" -ge 3 ] && ok "6 resume after kill ($rows epochs logged)" || bad "6 resume" "only $rows epochs, see logs/selftest_resume.txt"
  else bad "6 resume" "no last.pt after epoch 1, see logs/selftest_train.txt"; fi
else skip "6 resume" "no checkpoint"; fi

if [ -n "${REMOTE:-}" ]; then
  scripts/sync_results.sh > logs/selftest_sync.txt 2>&1 && ok "7 sync to $REMOTE" || bad "7 sync" "see logs/selftest_sync.txt"
else skip "7 sync" "set REMOTE=... to test scripts/sync_results.sh"; fi

echo; echo "===== summary"; printf '%s\n' "${report[@]}" | tee logs/selftest_summary.txt
! grep -q '^FAIL' logs/selftest_summary.txt
