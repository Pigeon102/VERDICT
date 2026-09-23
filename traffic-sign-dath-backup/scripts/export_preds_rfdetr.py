"""
Export RF-DETR-M predictions on the test split to a COCO-format json, plus
per-image GPU latency, for compute_metrics.py -- same convention as
export_preds_yolo.py (single-image calls, first 3 excluded as warm-up).
"""
import json
import time
from pathlib import Path

from rfdetr import RFDETR

ROOT = Path("/home/jovyan/work/traffic-sign-dath")
CHECKPOINT = ROOT / "results/E1_detector_bakeoff/rfdetr_m/checkpoint_best_ema.pth"
TEST_JSON = ROOT / "data/vn_bbox_star092304/coco/instances_test.json"
TEST_IMG_DIR = ROOT / "data/vn_bbox_star092304/dataset/test/images"
OUT_DIR = ROOT / "results/E1_detector_bakeoff/rfdetr_m"

gt = json.load(open(TEST_JSON))
img_id_by_name = {im["file_name"]: im["id"] for im in gt["images"]}

model = RFDETR.from_checkpoint(str(CHECKPOINT), trust_checkpoint=True)

names = sorted(img_id_by_name.keys())

# Warm up
for name in names[:3]:
    model.predict(str(TEST_IMG_DIR / name), threshold=0.001)

preds = []
times_sec = []
for name in names:
    img_path = str(TEST_IMG_DIR / name)
    img_id = img_id_by_name[name]
    t0 = time.perf_counter()
    det = model.predict(img_path, threshold=0.001)
    times_sec.append(time.perf_counter() - t0)
    for xyxy, score, cls_id in zip(det.xyxy, det.confidence, det.class_id):
        x1, y1, x2, y2 = [float(v) for v in xyxy]
        preds.append({
            "image_id": img_id,
            "category_id": int(cls_id),
            "bbox": [x1, y1, x2 - x1, y2 - y1],
            "score": float(score),
        })

json.dump(preds, open(OUT_DIR / "test_predictions.json", "w"))
json.dump(times_sec, open(OUT_DIR / "test_latency_sec.json", "w"))
print(f"images: {len(times_sec)}  predictions: {len(preds)}  "
      f"avg latency: {1000*sum(times_sec)/len(times_sec):.2f} ms  "
      f"FPS: {len(times_sec)/sum(times_sec):.1f}")
