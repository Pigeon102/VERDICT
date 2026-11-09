"""Read the number on speed-limit signs from their crops (the detector only says 'speed-limit sign').

    python scripts/read_speed_crops.py --work results/kaggle_small/out/results/work_small --labels data/subset_for_test_v2

For every track whose top-k holds a P.127 class: the k best crops (crop_select) are upscaled, the inside of the red
ring is kept, RapidOCR (PP-OCR, ONNX, CPU) reads it, and the readings that are valid speeds (5-120, multiple of 5) are
voted. Writes <work>/<clip>/speeds.json {track_id: {"speed_kmh", "votes", "detector_speed"}} and prints, for the P.127
labels that carry a speed, whether the OCR and the detector class give the labelled value.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.utils.config import project_paths  # noqa: E402

VALID = {v for v in range(5, 125, 5)}


def read_crop(ocr, img: np.ndarray) -> list:
    h, w = img.shape[:2]
    big = cv2.resize(img, (max(160, w * 4), max(160, h * 4)), interpolation=cv2.INTER_CUBIC)
    H, W = big.shape[:2]
    inner = big[int(H * 0.18):int(H * 0.82), int(W * 0.15):int(W * 0.85)]     # inside the red ring
    out = []
    for im in (inner, big):
        res, _ = ocr(im)
        for r in res or []:
            for d in re.findall(r"\d{1,3}", r[1].replace("O", "0").replace("o", "0")):
                if int(d) in VALID:
                    out.append(int(d))
        if out:
            break
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True)
    ap.add_argument("--labels", default=None)
    args = ap.parse_args()
    from rapidocr_onnxruntime import RapidOCR

    ocr = RapidOCR()
    onto = load_ontology(project_paths()["ontology"])
    cmap = onto.class_map()
    work = Path(args.work)
    found = {}
    for clip_dir in sorted(p for p in work.iterdir() if (p / "tracks.jsonl").exists()):
        crops = {}
        if (clip_dir / "crops.jsonl").exists():
            for l in (clip_dir / "crops.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(l)
                crops[r["track_id"]] = [clip_dir / "crops" / Path(p).name for p in r["crops"]]
        out = {}
        for l in (clip_dir / "tracks.jsonl").read_text(encoding="utf-8").splitlines():
            t = json.loads(l)
            classes = [c for c, _ in t["cls_topk"] if cmap.get(c) == "P.127"]
            if not classes:
                continue
            votes = Counter()
            for p in crops.get(t["track_id"], []):
                img = cv2.imread(str(p))
                if img is not None:
                    votes.update(read_crop(ocr, img))
            det = onto.params_for_class(classes[0]).get("speed_kmh")
            out[t["track_id"]] = {"speed_kmh": votes.most_common(1)[0][0] if votes else None,
                                  "votes": dict(votes), "detector_speed": det}
        (clip_dir / "speeds.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        found[clip_dir.name] = out
    if not args.labels:
        return
    print("clip | label | OCR readings (per track) | detector class speeds")
    ok_ocr = ok_det = n = 0
    for f in sorted(Path(args.labels).glob("rbv_*.json")):
        for r in json.loads(f.read_text(encoding="utf-8")).get("regulations") or []:
            sp = (r.get("params") or {}).get("speed_kmh")
            if r["sign"] != "P.127" or not sp:
                continue
            n += 1
            tr = found.get(f.stem, {})
            ocr_vals = [v["speed_kmh"] for v in tr.values() if v["speed_kmh"]]
            det_vals = [v["detector_speed"] for v in tr.values() if v["detector_speed"]]
            ok_ocr += int(sp in ocr_vals)
            ok_det += int(sp in det_vals)
            print(f"{f.stem[9:17]} | {sp} | {ocr_vals} | {det_vals}")
    print(f"P.127 labels with a speed: {n}; labelled value read by OCR in some track: {ok_ocr}/{n}; "
          f"by the detector class: {ok_det}/{n}")


if __name__ == "__main__":
    main()
