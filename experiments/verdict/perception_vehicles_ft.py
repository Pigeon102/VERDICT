"""P7 v2: fine-tune the vehicle detector on public Vietnamese traffic data (user decision 29/11: P7 found 55 % of the
motorbikes in our 40-frame check).

    python experiments/verdict/perception_vehicles_ft.py train     # GPU
    python experiments/verdict/perception_vehicles_ft.py compare   # GPU, both detectors on the 40 hand-counted frames

Data: "Mean of transportation" v16 (Roboflow user labeltraffic; mirrored on Kaggle as
khoakait/transportation-in-ho-chi-minh-city), CC BY 4.0, 1646 images from Ho Chi Minh City traffic cameras, classes bus,
car, motorbike, person, truck, split 1405 / 165 / 76 as published. Viewpoint: fixed traffic cameras, not dashcam, so the
model is checked on OUR frames before it may replace P7.
Model: YOLO11-m from the COCO checkpoint, imgsz 960, 60 epochs, first 10 layers frozen (keeps the COCO features,
limits forgetting the dashcam view), checkpoint chosen on the dataset's own val split.
compare: COCO YOLO11-m (P7 v1) and the fine-tuned model, conf 0.25, imgsz 960, on the 40 sample frames
(results/verdict/perception/quality/sample, labels/perception_check/sample_labels.json, counted before any output was
seen); count recall / precision per class as in perception_quality.score_sample.
"""
from __future__ import annotations

import json
import os
import sys

DATA = "data/vn_vehicles_hcmc"
SAMPLE = "results/verdict/perception/quality/sample"
OUT = "results/verdict/perception/vehicles_ft.json"
NAMES = ["bus", "car", "motorbike", "person", "truck"]
GROUP_FT = {"motorbike": "motorbike", "car": "car", "bus": "car", "truck": "car"}
GROUP_COCO = {"motorcycle": "motorbike", "bicycle": "motorbike", "car": "car", "bus": "car", "truck": "car"}


def train():
    from ultralytics import YOLO
    y = os.path.abspath(os.path.join(DATA, "verdict_data.yaml"))
    with open(y, "w") as f:
        f.write(f"path: {os.path.abspath(DATA)}\ntrain: train/images\nval: valid/images\ntest: test/images\n"
                f"names: {json.dumps(dict(enumerate(NAMES)))}\n")
    m = YOLO("yolo11m.pt")
    m.train(data=y, imgsz=960, epochs=60, batch=16, freeze=10, patience=15, seed=0, deterministic=True,
            project=os.path.abspath("results/verdict/perception"), name="vehicles_ft", exist_ok=True, plots=False,
            verbose=False)
    best = YOLO(str(m.trainer.best))
    r = best.val(data=y, split="test", imgsz=960, verbose=False, plots=False)
    res = {"weights": str(m.trainer.best), "test_map50": round(float(r.box.map50), 4), "test_map50_95": round(float(r.box.map), 4),
           "per_class_map50": {NAMES[i]: round(float(v), 4) for i, v in enumerate(r.box.ap50)}}
    json.dump(res, open(OUT.replace(".json", "_train.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def compare():
    from collections import Counter
    from ultralytics import YOLO
    lab = json.load(open("labels/perception_check/sample_labels.json", encoding="utf-8"))["frames"]
    meta = {m["id"]: m for m in json.load(open(os.path.join(SAMPLE, "meta.json")))}
    w_ft = json.load(open(OUT.replace(".json", "_train.json")))["weights"]
    out = {}
    for name, w, group in (("coco_yolo11m", "yolo11m.pt", GROUP_COCO), ("ft_vn", w_ft, GROUP_FT)):
        m = YOLO(w)
        pred = {}
        for k in lab:
            r = m.predict(os.path.join(SAMPLE, meta[k]["image"]), imgsz=960, conf=0.25, verbose=False)[0]
            c = Counter(group[m.names[int(b)]] for b in r.boxes.cls.tolist() if m.names[int(b)] in group)
            pred[k] = c
        res = {}
        for cls in ("motorbike", "car"):
            g = [lab[k][cls] for k in lab]; p = [pred[k].get(cls, 0) for k in lab]
            hit = sum(min(a, b) for a, b in zip(g, p))
            res[cls] = {"gold": sum(g), "pred": sum(p), "count_recall": round(hit / max(1, sum(g)), 3),
                        "count_precision": round(hit / max(1, sum(p)), 3),
                        "mae": round(sum(abs(a - b) for a, b in zip(g, p)) / len(g), 2)}
        out[name] = res
    out["note"] = "same 960x540 sample images, conf 0.25, imgsz 960 for both; counts by one annotator (agent)"
    json.dump(out, open(OUT, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"train": train, "compare": compare}[sys.argv[1]]()
