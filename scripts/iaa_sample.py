"""Draw the inter-annotator-agreement sample (paper: second annotator pass) and store where each sign is, without any label.

    python scripts/iaa_sample.py --videos data --out labels/streetview_v3/iaa/sample.json [--seed 2026]

30 regulations, stratified: 12 P.131a, 6 P.130, 3 P.127, 6 P.102 and 3 other entry / vehicle bans. Only regulations that are
resolved in the gold labels are drawn (no needs_human flag, applicability yes or no, a real end for the zone signs). The file holds the clip,
the frame where the sign is read and a detector box, nothing else: the gold code, applicability, pass frame and end are NOT stored.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import random
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
STRATA = [("P.131a", 12), ("P.130", 6), ("P.127", 3), ("P.102", 6), ("OTHER", 3)]
OTHER = {"P.106a", "P.104", "P.103a", "P.107", "P.107a", "P.117"}


def eligible(r: dict) -> bool:
    if r.get("needs_human") or r.get("possible_duplicate_of"):
        return False
    a = r.get("applies_to_ego_road")
    a = a.get("value") if isinstance(a, dict) else a
    if a not in ("yes", "no"):
        return False
    if r["sign"] in ("P.131a", "P.130", "P.127"):
        e = r.get("end")
        return a == "yes" and isinstance(e, dict) and e.get("reason") == "intersection" and isinstance(e.get("frame"), int)
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", type=Path, default=Path("data"))
    ap.add_argument("--out", type=Path, default=Path("labels/streetview_v3/iaa/sample.json"))
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "checkpoints" / "e1_yolo26m_best.pt")
    ap.add_argument("--class-map", type=Path, default=ROOT / "ontology" / "build" / "class_map.csv")
    a = ap.parse_args()
    pool: dict[str, list] = {k: [] for k, _ in STRATA}
    for f in sorted((ROOT / "labels/streetview_v3/annotations").glob("*.json")):
        for r in json.loads(f.read_text(encoding="utf-8"))["regulations"]:
            if not eligible(r):
                continue
            key = r["sign"] if r["sign"] in pool else ("OTHER" if r["sign"] in OTHER else None)
            if key:
                pool[key].append((f.stem, r))
    rng = random.Random(a.seed)
    picked = []
    for key, n in STRATA:
        picked += rng.sample(pool[key], min(n, len(pool[key])))
    rng.shuffle(picked)
    from ultralytics import YOLO

    model = YOLO(str(a.checkpoint))
    cmap = {r["detector_class"]: r["qcvn_code"] for r in csv.DictReader(a.class_map.open(encoding="utf-8-sig"))}
    items = []
    for clip, r in picked:
        hits = glob.glob(str(a.videos / "**" / f"{clip}.mp4"), recursive=True)
        cap = next(cv2.VideoCapture(p) for p in hits if cv2.VideoCapture(p).get(cv2.CAP_PROP_FRAME_COUNT) > 100)
        sf = int(r["sign_frame"])
        best = None
        for g in range(max(0, sf - 12), sf + 13, 4):
            cap.set(cv2.CAP_PROP_POS_FRAMES, g)
            ok, im = cap.read()
            if not ok:
                continue
            pr = model.predict(im, conf=0.05, verbose=False)[0]
            for b in pr.boxes:
                bb = b.xyxy[0].tolist()
                area = (bb[2] - bb[0]) * (bb[3] - bb[1])
                score = (cmap.get(pr.names[int(b.cls)]) == r["sign"]) * 1e6 + area
                if best is None or score > best[0]:
                    best = (score, g, bb)
        items.append({"item": f"{clip}|{r['id']}", "clip": clip, "frame": best[1] if best else sf, "box": best[2] if best else None})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"seed": a.seed, "strata": dict(STRATA), "items": items}, indent=1), encoding="utf-8")
    print(len(items), "items ->", a.out)


if __name__ == "__main__":
    main()
