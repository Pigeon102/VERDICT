"""
Build a merged VN-traffic-sign + BDD100K-traffic-light YOLO dataset for the
"can one detector do both signs and traffic lights?" experiment (see
lane_and_traffic_light.md: lane stays a separate module, traffic light is
the one worth testing as a merged class in the main detector).

Classes: 0..81 = the 82 VN sign classes (unchanged), 82 = traffic_light
(BDD100K class 7, remapped; every other BDD100K class -- person/car/rider/
bus/truck/bike/motor/traffic sign/train -- is dropped, not remapped to
background implicitly by simply not writing those boxes).

BDD100K subset selection: sample N images per split, preferring images that
actually contain >=1 traffic light box (BDD100K is otherwise ~110x larger
than the VN sign train set -- using all of it would swamp the sign classes
and just teach the model "BDD100K's domain", not add traffic-light signal
proportionate to the sign data).

Images are symlinked (not copied) to save disk/time; labels are rewritten.
Output layout matches what our detectors already expect (YOLO dir with
images/ + labels/ per split, plus a data.yaml).
"""
import argparse
import os
import random
import shutil
from pathlib import Path

ROOT = Path("/home/jovyan/work/traffic-sign-dath")
VN_DATASET = ROOT / "data/vn_bbox_star092304/dataset"
VN_CLASSID_CSV = ROOT / "data/vn_bbox_star092304/classid.csv"
BDD_DATASET = ROOT / "data/bdd100k_yolo"
OUT_DIR = ROOT / "data/merged_sign_tl"

BDD_TRAFFIC_LIGHT_CLASS = 7
NEW_TRAFFIC_LIGHT_CLASS = 82  # appended after the 82 VN classes (0..81)

parser = argparse.ArgumentParser()
parser.add_argument("--n-bdd-train", type=int, default=6000)
parser.add_argument("--n-bdd-val", type=int, default=800)
parser.add_argument("--seed", type=int, default=42)
args = parser.parse_args()

random.seed(args.seed)


def link_image(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    os.symlink(src.resolve(), dst)


def copy_vn_split(split: str, out_split: str):
    img_dir = VN_DATASET / split / "images"
    lbl_dir = VN_DATASET / split / "labels"
    out_img = OUT_DIR / out_split / "images"
    out_lbl = OUT_DIR / out_split / "labels"
    n = 0
    for img_path in sorted(img_dir.iterdir()):
        stem = img_path.stem
        link_image(img_path, out_img / f"vn_{img_path.name}")
        src_lbl = lbl_dir / f"{stem}.txt"
        dst_lbl = out_lbl / f"vn_{stem}.txt"
        dst_lbl.parent.mkdir(parents=True, exist_ok=True)
        if src_lbl.exists():
            shutil.copy(src_lbl, dst_lbl)
        else:
            dst_lbl.write_text("")  # image with no sign instances
        n += 1
    return n


def select_bdd_images(split: str, n_target: int):
    img_dir = BDD_DATASET / split / "images"
    lbl_dir = BDD_DATASET / split / "labels"
    with_tl, without_tl = [], []
    for lbl_path in lbl_dir.iterdir():
        if lbl_path.suffix != ".txt":
            continue
        has_tl = False
        with open(lbl_path) as f:
            for line in f:
                parts = line.split()
                if parts and parts[0] == str(BDD_TRAFFIC_LIGHT_CLASS):
                    has_tl = True
                    break
        (with_tl if has_tl else without_tl).append(lbl_path.stem)

    print(f"  bdd {split}: {len(with_tl)} images with traffic light, {len(without_tl)} without")
    random.shuffle(with_tl)
    random.shuffle(without_tl)
    # Prefer positives; fill remainder with a few negatives for realistic
    # negative-mining (helps precision, avoids the model assuming every
    # BDD100K-domain image must contain a traffic light).
    n_pos = min(len(with_tl), int(n_target * 0.85))
    n_neg = min(len(without_tl), n_target - n_pos)
    chosen = with_tl[:n_pos] + without_tl[:n_neg]
    return chosen, img_dir, lbl_dir


def copy_bdd_split(split: str, out_split: str, n_target: int):
    stems, img_dir, lbl_dir = select_bdd_images(split, n_target)
    out_img = OUT_DIR / out_split / "images"
    out_lbl = OUT_DIR / out_split / "labels"
    n_boxes = 0
    for stem in stems:
        img_candidates = list(img_dir.glob(stem + ".*"))
        if not img_candidates:
            continue
        img_path = img_candidates[0]
        link_image(img_path, out_img / f"bdd_{img_path.name}")

        src_lbl = lbl_dir / f"{stem}.txt"
        dst_lbl = out_lbl / f"bdd_{stem}.txt"
        dst_lbl.parent.mkdir(parents=True, exist_ok=True)
        kept_lines = []
        if src_lbl.exists():
            with open(src_lbl) as f:
                for line in f:
                    parts = line.split()
                    if not parts:
                        continue
                    if parts[0] == str(BDD_TRAFFIC_LIGHT_CLASS):
                        kept_lines.append(" ".join([str(NEW_TRAFFIC_LIGHT_CLASS)] + parts[1:]))
        dst_lbl.write_text("\n".join(kept_lines) + ("\n" if kept_lines else ""))
        n_boxes += len(kept_lines)
    return len(stems), n_boxes


print("Copying VN sign splits (train/val/test, unchanged, prefixed vn_)...")
n_vn_train = copy_vn_split("train", "train")
n_vn_val = copy_vn_split("val", "val")
n_vn_test = copy_vn_split("test", "test")
print(f"  vn: train={n_vn_train} val={n_vn_val} test={n_vn_test}")

print("Selecting + copying BDD100K traffic-light subset (prefixed bdd_)...")
n_bdd_train, n_tl_train = copy_bdd_split("train", "train", args.n_bdd_train)
n_bdd_val, n_tl_val = copy_bdd_split("val", "val", args.n_bdd_val)
print(f"  bdd train: {n_bdd_train} images, {n_tl_train} traffic-light boxes")
print(f"  bdd val:   {n_bdd_val} images, {n_tl_val} traffic-light boxes")

# class names: VN english names (0..81) + traffic_light (82)
import csv
names = {}
with open(VN_CLASSID_CSV, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        names[int(row["ID"])] = row["classes-en"].strip()
class_names = [names[i] for i in range(82)] + ["Traffic Light"]

yaml_lines = [
    f"path: {OUT_DIR}",
    "train: train/images",
    "val: val/images",
    "test: test/images",
    "names:",
] + [f"  {i}: {n}" for i, n in enumerate(class_names)]
(OUT_DIR / "data.yaml").write_text("\n".join(yaml_lines) + "\n")

print("\nDone.")
print(f"Merged dataset at: {OUT_DIR}")
print(f"Train: {n_vn_train} VN + {n_bdd_train} BDD = {n_vn_train + n_bdd_train} images")
print(f"Val:   {n_vn_val} VN + {n_bdd_val} BDD = {n_vn_val + n_bdd_val} images")
print(f"Classes: 83 (0-81 VN signs, 82 traffic_light)")
