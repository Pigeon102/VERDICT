"""
Export YOLO26-M predictions on the test split to a COCO-format json, plus
per-image GPU latency, for compute_metrics.py.
"""
import json
import time
from pathlib import Path

from ultralytics import YOLO

ROOT = Path("/home/jovyan/work/traffic-sign-dath")
BEST_PT = ROOT / "results/E1_detector_bakeoff/yolo26m/weights/best.pt"
TEST_JSON = ROOT / "data/vn_bbox_star092304/coco/instances_test.json"
TEST_IMG_DIR = ROOT / "data/vn_bbox_star092304/dataset/test/images"
OUT_DIR = ROOT / "results/E1_detector_bakeoff/yolo26m"

gt = json.load(open(TEST_JSON))
img_id_by_name = {im["file_name"]: im["id"] for im in gt["images"]}

model = YOLO(str(BEST_PT))

# Warm up (first CUDA call has extra overhead, exclude from latency numbers)
warm_img = str(next(TEST_IMG_DIR.glob("*.jpg")))
for _ in range(3):
    model.predict(source=warm_img, imgsz=640, device=0, verbose=False)

preds = []
times_sec = []
for name, img_id in img_id_by_name.items():
    img_path = str(TEST_IMG_DIR / name)
    t0 = time.perf_counter()
    results = model.predict(source=img_path, imgsz=640, conf=0.001, iou=0.7, device=0, verbose=False)
    times_sec.append(time.perf_counter() - t0)
    r = results[0]
    for b in r.boxes:
        x1, y1, x2, y2 = b.xyxy[0].tolist()
        preds.append({
            "image_id": img_id,
            "category_id": int(b.cls[0].item()),
            "bbox": [x1, y1, x2 - x1, y2 - y1],
            "score": float(b.conf[0].item()),
        })

json.dump(preds, open(OUT_DIR / "test_predictions.json", "w"))
json.dump(times_sec, open(OUT_DIR / "test_latency_sec.json", "w"))
print(f"images: {len(times_sec)}  predictions: {len(preds)}  "
      f"avg latency: {1000*sum(times_sec)/len(times_sec):.2f} ms  "
      f"FPS: {len(times_sec)/sum(times_sec):.1f}")
