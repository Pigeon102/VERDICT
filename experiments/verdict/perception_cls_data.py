"""P2 data: crops for the sign-code classifier (P.102 / P.130 / P.131a / P.127 / other), ImageFolder layout.

Sources:
  star092304 (public, 82 classes, YOLO boxes): crops of every box, class mapped through the ontology class map;
    the dataset's own train / val / test split is kept.
  streetview: for every kept in-scope label, the matched detector track (same family; streetview_tracks_vs_labels
    rule); up to PER_TRACK crops spread over the track, boxes >= MIN_PX; label = the label's code (human / agent);
    streetview split (configs/datasets/streetview_splits.yaml).
Evaluation of P2 uses only the streetview val / test crops (sv_val, sv_test); public crops are training data.

    python experiments/verdict/perception_cls_data.py --out data/verdict_cls
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import Counter

import cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import yaml  # noqa: E402

from streetview_tracks_vs_labels import build_tracks  # noqa: E402
from verdict.eval.streetview import load_config  # noqa: E402
from verdict.eval.verdict_metrics import family  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402

CLASSES = ("P.102", "P.130", "P.131a", "P.127")
PER_TRACK, MIN_PX, MARGIN = 8, 18, 0.15


def cls_of(code):
    return code if code in CLASSES else "other"


def crop(im, b, margin=MARGIN):
    x1, y1, x2, y2 = b
    w, h = x2 - x1, y2 - y1
    H, W = im.shape[:2]
    x1, y1 = max(0, int(x1 - margin * w)), max(0, int(y1 - margin * h))
    x2, y2 = min(W, int(x2 + margin * w)), min(H, int(y2 + margin * h))
    return im[y1:y2, x1:x2]


def public(out, cmap, names):
    n = Counter()
    root = "data/00_raw/vn_bbox_star092304/dataset"
    for split in ("train", "val", "test"):
        for lf in glob.glob(os.path.join(root, split, "labels", "*.txt")):
            imf = lf.replace("labels", "images")[:-4]
            imf = next((imf + e for e in (".jpg", ".png", ".jpeg") if os.path.exists(imf + e)), None)
            if imf is None:
                continue
            im = None
            for i, line in enumerate(open(lf)):
                p = line.split()
                if len(p) < 5:
                    continue
                c = cls_of(cmap.get(names[int(p[0])]) or ("P.127" if names[int(p[0])].lower().startswith("speed limit")
                                                          else None))
                if im is None:
                    im = cv2.imread(imf)
                H, W = im.shape[:2]
                cx, cy, w, h = (float(v) for v in p[1:5])
                b = ((cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H)
                if min(w * W, h * H) < MIN_PX:
                    continue
                d = os.path.join(out, f"pub_{split}", c)
                os.makedirs(d, exist_ok=True)
                cv2.imwrite(os.path.join(d, f"{os.path.basename(imf)[:-4]}_{i}.jpg"), crop(im, b))
                n[(split, c)] += 1
    return n


def streetview(out, cmap):
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    split_of = {c: s for s in splits for c in splits[s]}
    cfg = load_config("configs/datasets/streetview.yaml")
    n, meta = Counter(), []
    for lf in sorted(glob.glob("labels/streetview_v3/annotations/MOVI*.json")):
        clip = os.path.basename(lf)[:-5]
        df = f"results/streetview/dets_gpu/{clip}.jsonl"
        if not os.path.exists(df):
            continue
        regs = [r for r in json.load(open(lf, encoding="utf-8"))["regulations"]
                if (r.get("review") or {}).get("decision", "keep") == "keep" and r["sign"] in CLASSES]
        if not regs:
            continue
        tracks = [t for t in build_tracks(df, cmap) if family(t["code"]) in {family(c) for c in CLASSES}]
        vp = next(p for d in cfg["video_dirs"] for p in [os.path.join(d, clip + ".mp4")] if os.path.exists(p))
        cap = cv2.VideoCapture(vp)
        used = set()
        for r in regs:
            p = r.get("frame_start") or r["sign_frame"]
            lo = min(x for x in (r.get("sign_frame_first_det"), r["sign_frame"]) if x is not None) - 50
            same = [t for t in tracks if family(t["code"]) == family(r["sign"]) and t["last"] >= lo
                    and t["first"] <= p + 50 and t["track_id"] not in used]
            if not same:
                continue
            t = max(same, key=lambda t: t["score"])
            used.add(t["track_id"])
            fs = [int(f) for f, b in t["boxes"].items() if min(b[2] - b[0], b[3] - b[1]) >= MIN_PX]
            fs.sort()
            if not fs:
                continue
            pick = [fs[int(i * len(fs) / PER_TRACK)] for i in range(min(PER_TRACK, len(fs)))]
            s = split_of[clip]
            d = os.path.join(out, f"sv_{s}", r["sign"])
            os.makedirs(d, exist_ok=True)
            for f in pick:
                cap.set(cv2.CAP_PROP_POS_FRAMES, f)
                ok, im = cap.read()
                if ok:
                    cv2.imwrite(os.path.join(d, f"{clip}_{r['id']}_{f}.jpg"), crop(im, t["boxes"][str(f)]))
                    n[(s, r["sign"])] += 1
            meta.append({"clip": clip, "id": r["id"], "sign": r["sign"], "split": s, "track": t["track_id"],
                         "detector_code": t["code"], "code_confidence": r.get("code_confidence", "high")})
    json.dump(meta, open(os.path.join(out, "sv_meta.json"), "w"), indent=0)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/verdict_cls")
    a = ap.parse_args()
    onto = load_ontology("ontology")
    cmap = onto.class_map()
    names = yaml.safe_load(open("data/00_raw/vn_bbox_star092304/data.yaml"))["names"]
    os.makedirs(a.out, exist_ok=True)
    n = public(a.out, cmap, names)
    n.update(streetview(a.out, cmap))
    summary = {f"{s}/{c}": v for (s, c), v in sorted(n.items())}
    json.dump(summary, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
