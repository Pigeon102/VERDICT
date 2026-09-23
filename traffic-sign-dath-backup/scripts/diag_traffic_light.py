"""
Diagnose why the merged sign+traffic-light YOLO26m run has weak
traffic_light recall (R=0.309) while overall metrics are strong.

Checks:
1. Bbox size distribution (pixel area, normalized area) for class 82
   (traffic_light) vs the average VN sign class, in train and val.
2. Native image resolution per source (vn_ vs bdd_ prefix) to see if
   there's an effective scale mismatch after the shared 640x640 resize.
3. Per-image object count / density for class 82 vs others.
4. A basic sanity check for degenerate boxes (near-zero w/h).
"""
import os
from pathlib import Path
from PIL import Image
import statistics

ROOT = Path("/home/jovyan/work/traffic-sign-dath/data/merged_sign_tl")
TL_CLASS = 82


def analyze_split(split):
    img_dir = ROOT / split / "images"
    lbl_dir = ROOT / split / "labels"

    tl_areas_norm = []
    tl_areas_px = []
    other_areas_norm = []
    other_areas_px = []
    tl_img_count = 0
    total_img_count = 0
    vn_res = set()
    bdd_res = set()
    degenerate = 0

    label_files = sorted(lbl_dir.glob("*.txt"))
    for lbl_path in label_files:
        stem = lbl_path.stem
        img_candidates = list(img_dir.glob(stem + ".*"))
        if not img_candidates:
            continue
        img_path = img_candidates[0]
        total_img_count += 1
        try:
            with Image.open(img_path) as im:
                w, h = im.size
        except Exception:
            continue
        if stem.startswith("vn_"):
            vn_res.add((w, h))
        elif stem.startswith("bdd_"):
            bdd_res.add((w, h))

        has_tl = False
        with open(lbl_path) as f:
            for line in f:
                parts = line.split()
                if len(parts) != 5:
                    continue
                cls = int(parts[0])
                bw, bh = float(parts[3]), float(parts[4])
                if bw <= 0.001 or bh <= 0.001:
                    degenerate += 1
                area_norm = bw * bh
                area_px = (bw * w) * (bh * h)
                if cls == TL_CLASS:
                    has_tl = True
                    tl_areas_norm.append(area_norm)
                    tl_areas_px.append(area_px)
                else:
                    other_areas_norm.append(area_norm)
                    other_areas_px.append(area_px)
        if has_tl:
            tl_img_count += 1

    def summarize(name, areas_px, areas_norm):
        if not areas_px:
            print(f"  {name}: no boxes")
            return
        areas_px_sorted = sorted(areas_px)
        n = len(areas_px_sorted)
        median_px = areas_px_sorted[n // 2]
        p10 = areas_px_sorted[int(n * 0.10)]
        p90 = areas_px_sorted[int(n * 0.90)]
        mean_side_px = statistics.mean([a ** 0.5 for a in areas_px])
        print(f"  {name}: n={n}")
        print(f"    pixel-area  median={median_px:.0f}  p10={p10:.0f}  p90={p90:.0f}")
        print(f"    approx side length (sqrt(area)) mean={mean_side_px:.1f}px")
        print(f"    normalized-area mean={statistics.mean(areas_norm):.6f}")

    print(f"=== split: {split} ===")
    print(f"total images w/ labels: {total_img_count}, images containing TL: {tl_img_count}")
    print(f"VN native resolutions seen: {sorted(vn_res)[:5]} (+{max(0,len(vn_res)-5)} more)" if vn_res else "no VN images")
    print(f"BDD native resolutions seen: {sorted(bdd_res)[:5]} (+{max(0,len(bdd_res)-5)} more)" if bdd_res else "no BDD images")
    print(f"degenerate (near-zero w/h) boxes: {degenerate}")
    summarize("traffic_light boxes", tl_areas_px, tl_areas_norm)
    summarize("other (VN sign) boxes", other_areas_px, other_areas_norm)
    print()


analyze_split("train")
analyze_split("val")
