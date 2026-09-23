#!/bin/bash
# Test-split evaluation driver for D-FINE-M / RT-DETRv4-M (same framework,
# same CLI). Runs the model's own train.py in --test-only mode pointed at
# the TEST split (their default val_dataloader points at val/), with
# DUMP_PREDS_JSON set so the (now-patched) evaluate() in det_engine.py also
# writes raw COCO-format predictions -- which compute_metrics.py then turns
# into mAP/Precision/Recall/F1/Recall_small-sign, consistent with how
# YOLO26-M and RF-DETR-M are scored (same script, same max-F1-operating-point
# convention -- NOT each repo's own internal Validator, which uses a fixed
# conf=0.5 threshold and isn't apples-to-apples with the others).
#
# Usage: bash eval_dfine_family.sh <repo_dir> <config_path> <checkpoint> <output_dir> <model_name> <pkg>
# <pkg> is the repo's top-level package name: 'src' for D-FINE, 'engine' for RT-DETRv4.
# Example:
#   bash eval_dfine_family.sh detectors/D-FINE configs/dfine/dfine_hgnetv2_m_vntraffic.yml \
#     results/E1_detector_bakeoff/dfine_m/best_stg1.pth results/E1_detector_bakeoff/dfine_m D-FINE-M src
set -euo pipefail
cd /home/jovyan/work/traffic-sign-dath
source .venv/bin/activate
export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python

REPO_DIR="$1"       # e.g. detectors/D-FINE
CONFIG="$2"          # e.g. configs/dfine/dfine_hgnetv2_m_vntraffic.yml
CHECKPOINT="$3"      # e.g. results/E1_detector_bakeoff/dfine_m/best_stg1.pth
OUT_DIR="$4"         # e.g. results/E1_detector_bakeoff/dfine_m
MODEL_NAME="$5"      # e.g. D-FINE-M
PKG="$6"             # e.g. src (D-FINE) or engine (RT-DETRv4)

TEST_IMG_DIR="/home/jovyan/work/traffic-sign-dath/data/vn_bbox_star092304/dataset/test/images/"
TEST_JSON="/home/jovyan/work/traffic-sign-dath/data/vn_bbox_star092304/coco/instances_test.json"
PRED_JSON="$OUT_DIR/test_predictions.json"

echo "[eval] $MODEL_NAME: running --test-only against the TEST split (not val)..."
cd "$REPO_DIR"
DUMP_PREDS_JSON="/home/jovyan/work/traffic-sign-dath/$PRED_JSON" \
  python ../../scripts/patched_run.py train.py -c "$CONFIG" --test-only \
  -r "/home/jovyan/work/traffic-sign-dath/$CHECKPOINT" -d cuda:0 \
  -u val_dataloader.dataset.img_folder="$TEST_IMG_DIR" val_dataloader.dataset.ann_file="$TEST_JSON" \
  2>&1 | tee "/home/jovyan/work/traffic-sign-dath/logs/E1_${MODEL_NAME}_eval.log"
cd /home/jovyan/work/traffic-sign-dath

echo "[eval] $MODEL_NAME: measuring single-image latency (100 test images, batch=1, excludes the first 3 warm-up calls)..."
python scripts/measure_latency_dfine_family.py --repo-dir "$REPO_DIR" --config "$CONFIG" \
  --checkpoint "$CHECKPOINT" --img-dir "$TEST_IMG_DIR" --out "$OUT_DIR/test_latency_sec.json" --n 100 --pkg "$PKG"

echo "[eval] $MODEL_NAME: computing unified metrics..."
python scripts/compute_metrics.py --gt "$TEST_JSON" --pred "$PRED_JSON" \
  --out "$OUT_DIR/metrics.json" --model-name "$MODEL_NAME" \
  --times-json "$OUT_DIR/test_latency_sec.json"
