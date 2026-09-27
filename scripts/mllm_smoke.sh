#!/usr/bin/env bash
# Serve each MLLM with vLLM in turn, run the smoke test on it, then compare.
# Run inside the verdict-mllm env (vllm + `pip install -e .`), on the GPU server.
#
#   scripts/mllm_smoke.sh Qwen/Qwen2.5-VL-3B-Instruct Qwen/Qwen2.5-VL-7B-Instruct OpenGVLab/InternVL3-8B
#
# Environment (defaults in brackets):
#   PORT [8000]  MAX_LEN [8192]  GPU_UTIL [0.90]  MAX_IMAGES [8]
#   WORK_GLOB ["results/work/rb_*"]   packets source; set SYNTHETIC=1 to use built-in scenes
#   LIMIT [30]  VARIANTS ["I2 I4"]    SCHEMA_MODE [response_format]  (guided_json for old vLLM)
#   EXTRA_ARGS [""]                   more `vllm serve` flags, e.g. "--trust-remote-code"
#   MM_ARG                            multi-image flag; default '--limit-mm-per-prompt {"image": N}' (vLLM >= 0.9);
#                                     older vLLM: MM_ARG="--limit-mm-per-prompt image=8"
set -uo pipefail

[ $# -ge 1 ] || { echo "usage: $0 MODEL [MODEL...]"; exit 1; }
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
mkdir -p logs
PORT="${PORT:-8000}"; MAX_LEN="${MAX_LEN:-8192}"; GPU_UTIL="${GPU_UTIL:-0.90}"; MAX_IMAGES="${MAX_IMAGES:-8}"
WORK_GLOB="${WORK_GLOB:-results/work/rb_*}"; LIMIT="${LIMIT:-30}"; VARIANTS="${VARIANTS:-I2 I4}"
SCHEMA_MODE="${SCHEMA_MODE:-response_format}"; EXTRA_ARGS="${EXTRA_ARGS:-}"
MM_ARG="${MM_ARG:---limit-mm-per-prompt {\"image\":$MAX_IMAGES}}"
endpoint="http://localhost:$PORT/v1"

for model in "$@"; do
  tag="$(echo "${model##*/}" | sed 's/[^A-Za-z0-9.-]/_/g')"
  log="logs/vllm_$tag.log"
  echo "=== $model (log: $log)"
  # shellcheck disable=SC2086
  vllm serve "$model" --port "$PORT" --max-model-len "$MAX_LEN" --gpu-memory-utilization "$GPU_UTIL" \
       --limit-mm-per-prompt "{\"image\": $MAX_IMAGES}" $EXTRA_ARGS > "$log" 2>&1 &
  pid=$!
  ready=0
  for _ in $(seq 1 120); do                       # up to 20 min for download + load
    if curl -sf "$endpoint/models" > /dev/null; then ready=1; break; fi
    if ! kill -0 "$pid" 2>/dev/null; then break; fi
    sleep 10
  done
  if [ "$ready" != 1 ]; then
    echo "server for $model did not start; last log lines:"; tail -n 20 "$log"
    kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null; continue
  fi
  src_args=(--work-glob "$WORK_GLOB")
  [ "${SYNTHETIC:-0}" = 1 ] && src_args=(--synthetic)
  # shellcheck disable=SC2086
  python experiments/x3_mllm/smoke.py --model "$model" --endpoint "$endpoint" "${src_args[@]}" \
         --limit "$LIMIT" --variants $VARIANTS --schema-mode "$SCHEMA_MODE" --run-name "smoke_$tag"
  grep -o "Model loading took [0-9.]* GiB" "$log" | head -1 | grep -o "[0-9.]* GiB" \
       > "results/x3_mllm/smoke_$tag/vram.txt" 2>/dev/null || true
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  sleep 5
done

python experiments/x3_mllm/compare_smoke.py
