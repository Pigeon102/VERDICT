"""
Convert the star092304 YOLO-format VN traffic-sign dataset to COCO json,
for D-FINE / RT-DETRv4 which expect COCO-style annotations.

Usage: python yolo_to_coco.py
"""
import csv
import json
import os
from pathlib import Path
from PIL import Image

ROOT = Path("/home/jovyan/work/traffic-sign-dath/data/vn_bbox_star092304")
DATASET = ROOT / "dataset"
OUT_DIR = ROOT / "coco"
OUT_DIR.mkdir(exist_ok=True)

# Load class names
names = {}
with open(ROOT / "classid.csv", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        names[int(row["ID"])] = row["classes-en"].strip()


# NOTE: category ids are kept 0-indexed (matching the YOLO class ids
# verbatim), NOT the usual COCO convention of starting at 1. D-FINE /
# RT-DETRv4 are configured with `remap_mscoco_category: False`, which means
# their CocoDetection loader uses `category_id` directly as the training
# label with no remapping. Their models' classification heads are sized to
# exactly `num_classes` (82) via `__share__`, i.e. valid labels are 0..81.
# A 1-indexed category_id (1..82) would put label 82 one past the end of
# the classification head -> CUDA "index out of bounds" on the very first
# batch that includes the last class. (Ultralytics/YOLO is unaffected: YOLO
# labels are always 0-indexed by convention already, that's a separate
# label space from this COCO json.)
categories = [{"id": k, "name": v} for k, v in sorted(names.items())]
cat_id_map = {k: k for k in names}  # yolo class id -> coco category id (identity, 0-indexed)

for split in ["train", "val", "test"]:
    img_dir = DATASET / split / "images"
    lbl_dir = DATASET / split / "labels"
    images, annotations = [], []
    ann_id = 1
    img_files = sorted(os.listdir(img_dir))
    for img_id, fname in enumerate(img_files, start=1):
        img_path = img_dir / fname
        with Image.open(img_path) as im:
            w, h = im.size
        images.append({"id": img_id, "file_name": fname, "width": w, "height": h})

        lbl_path = lbl_dir / (Path(fname).stem + ".txt")
        if lbl_path.exists():
            with open(lbl_path) as lf:
                for line in lf:
                    parts = line.strip().split()
                    if not parts:
                        continue
                    cls, cx, cy, bw, bh = int(parts[0]), *map(float, parts[1:5])
                    abs_w, abs_h = bw * w, bh * h
                    x = cx * w - abs_w / 2
                    y = cy * h - abs_h / 2
                    annotations.append({
                        "id": ann_id,
                        "image_id": img_id,
                        "category_id": cat_id_map[cls],
                        "bbox": [x, y, abs_w, abs_h],
                        "area": abs_w * abs_h,
                        "iscrowd": 0,
                    })
                    ann_id += 1

    coco = {"images": images, "annotations": annotations, "categories": categories}
    out_path = OUT_DIR / f"instances_{split}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(coco, f, ensure_ascii=False)
    print(f"{split}: {len(images)} images, {len(annotations)} annotations -> {out_path}")

print("Done. COCO annotations written to", OUT_DIR)
