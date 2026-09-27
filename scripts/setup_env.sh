#!/usr/bin/env bash
# Create the environments used by VERDICT.
#
#   scripts/setup_env.sh dev     laptop, no GPU: tests + ontology build + clingo
#   scripts/setup_env.sh train   GPU server: conda env verdict-train (detector, OCR, depth, temporal);
#                                set TORCH_INDEX to pick the CUDA build of torch
#   scripts/setup_env.sh mllm    GPU server: conda env verdict-mllm (vLLM pins its own torch)
#
# After a server install, freeze versions:  pip freeze > configs/env/requirements-<env>.lock
set -euo pipefail

target="${1:-dev}"
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

case "$target" in
  dev)
    python -m venv .venv
    # shellcheck disable=SC1091
    source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate
    pip install -r configs/env/requirements-dev.txt
    pip install -e .
    python -m pytest -q
    ;;
  train|mllm)
    conda create -y -n "verdict-$target" python=3.11
    # train: install torch first from the CUDA index matching the driver, e.g.
    #   TORCH_INDEX=https://download.pytorch.org/whl/cu124 scripts/setup_env.sh train
    # (mllm: vLLM brings its own torch, leave TORCH_INDEX unset)
    if [ "$target" = train ] && [ -n "${TORCH_INDEX:-}" ]; then
      conda run -n "verdict-$target" pip install torch torchvision --index-url "$TORCH_INDEX"
    fi
    conda run -n "verdict-$target" pip install -r "configs/env/requirements-$target.txt"
    conda run -n "verdict-$target" pip install -e .
    echo "activate with: conda activate verdict-$target"
    ;;
  *)
    echo "usage: $0 dev|train|mllm"; exit 1 ;;
esac

mkdir -p checkpoints
if command -v gh >/dev/null && [ ! -f checkpoints/e1_yolo26m_best.pt ] && [ "$target" != dev ]; then
  gh release download checkpoints-v1 -R Pigeon102/VERDICT -D checkpoints -p 'e1_yolo26m_best.pt'
fi
