"""Contact sheets for checking a labelled subset by eye (verdict-annotations/2 files).

    python scripts/subset_review_sheets.py data/subset_for_test --out results/subset_for_test/sheets

For every regulation writes <out>/<clip_id>__<reg>.jpg: one row of frames around the labelled sign
frame and, when the zone has an end, one row around frame_end. Each frame is stamped with its index,
so a reviewer can confirm the sign code, read the speed on P.127, and check that the end is a real
junction (not an alley, Điều 26.9).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

import cv2
import numpy as np

SIGN_OFFSETS = [-16, 0, 16, 32]
END_OFFSETS = [-30, -15, 0, 15]


def grab(cap: cv2.VideoCapture, frames: List[int], n_frames: int, width: int) -> List[np.ndarray]:
    out = []
    for f in frames:
        f = min(max(f, 0), n_frames - 1)
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        if not ok:
            img = np.zeros((360, 640, 3), np.uint8)
        h = int(img.shape[0] * width / img.shape[1])
        img = cv2.resize(img, (width, h))
        cv2.rectangle(img, (0, 0), (150, 34), (0, 0, 0), -1)
        cv2.putText(img, f"f{f}", (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        out.append(img)
    return out


def labelled_row(imgs: List[np.ndarray], title: str) -> np.ndarray:
    row = np.hstack(imgs)
    bar = np.full((40, row.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (30, 30, 30), 2)
    return np.vstack([bar, row])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subset")
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=640, help="width of each frame in the sheet")
    args = ap.parse_args()

    subset, out = Path(args.subset), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(p for p in subset.glob("*.json") if p.name != "manifest.json"):
        doc = json.loads(f.read_text(encoding="utf-8"))
        cap = cv2.VideoCapture(str(subset / "videos" / f.stem / "video.mp4"))
        n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or int((doc.get("video") or {}).get("num_frames") or 1)
        for r in doc.get("regulations") or []:
            sf = r.get("sign_frame") or 0
            rows = [labelled_row(grab(cap, [sf + o for o in SIGN_OFFSETS], n_frames, args.width),
                                 f"{f.stem}  {r['id']}  {r['sign']}  sign_frame {sf}")]
            if r.get("frame_end") is not None:
                fe = r["frame_end"]
                rows.append(labelled_row(grab(cap, [fe + o for o in END_OFFSETS], n_frames, args.width),
                                         f"end: frame {fe}, reason {r.get('end_reason')} (unverified)"))
            cv2.imwrite(str(out / f"{f.stem}__{r['id']}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
            n += 1
        cap.release()
    print(f"{n} sheets -> {out}")


if __name__ == "__main__":
    main()
