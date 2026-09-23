#!/bin/bash
# Bootstrap script to restore ephemeral container state after a pod restart.
# The k8s pod's root filesystem (apt packages, /root/*) is NOT persistent --
# only /home/jovyan (PVC-backed) survives restarts. This script restores
# everything that lives outside /home/jovyan so work can resume immediately.
#
# Symptom of a pod reset: `tmux` / other apt packages missing, ssh commands
# that were mid-flight get "Connection reset by peer", kaggle CLI fails with
# KeyError: 'username' (credentials file was in /root/.config, wiped).
#
# Usage: bash bootstrap_pod.sh   (run after re-connecting via ssh)

set -e

echo "[bootstrap] Reinstalling apt packages (tmux)..."
apt-get install -y tmux >/dev/null 2>&1 || apt-get update && apt-get install -y tmux

echo "[bootstrap] Restoring kaggle credentials..."
mkdir -p ~/.config/kaggle
cp /home/jovyan/work/traffic-sign-dath/configs/kaggle.json ~/.config/kaggle/kaggle.json
chmod 600 ~/.config/kaggle/kaggle.json

echo "[bootstrap] Verifying CUDA toolkit path (needed for custom op compiles)..."
export CUDA_HOME=/usr/local/cuda
export PATH=$CUDA_HOME/bin:$PATH
nvcc --version | tail -1 || echo "WARNING: nvcc still not found on PATH"

echo "[bootstrap] Done. Remember to export CUDA_HOME/PATH in any new shell that compiles CUDA extensions."
