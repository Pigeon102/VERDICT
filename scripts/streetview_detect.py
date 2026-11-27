"""Run the E1 sign detector on every streetview clip (configs/datasets/streetview.yaml); keep raw detections.

Writes one file per clip: <out>/<clip>.jsonl, one line per processed frame:
    {"f": frame_index, "d": [[class_name, conf, x1, y1, x2, y2], ...]}
Raw detections at a low threshold (default 0.05) are kept so that tracking and thresholds are chosen offline
(scripts/streetview_tracks_vs_labels.py) without running the detector again. On this drive red prohibition disks are
often over-exposed and scored 0.1-0.4, below the usual 0.25.
Resumable: a clip whose file exists is skipped (written to .tmp first, then renamed).

    python scripts/streetview_detect.py --stride 5 --device cpu
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from verdict.eval.streetview import load_config  # noqa: E402
from verdict.perception.frames import iter_frames  # noqa: E402


def clip_path(cfg, clip, root):
    for d in cfg["video_dirs"]:
        p = os.path.join(root, d, clip + ".mp4")
        if os.path.exists(p):
            return p
    raise FileNotFoundError(clip)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/datasets/streetview.yaml")
    ap.add_argument("--weights", default="checkpoints/e1_yolo26m_best.pt")
    ap.add_argument("--out", default="results/streetview/dets")
    ap.add_argument("--stride", type=int, default=5)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--conf", type=float, default=0.05)
    ap.add_argument("--device", default=None)
    ap.add_argument("--clips", nargs="*", help="subset of clips (default: all chains)")
    a = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(a.weights)
    cfg = load_config(a.config)
    clips = a.clips or [c for chain in cfg["chains"].values() for c in chain]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "_run.json"), "w", encoding="utf-8") as f:
        json.dump(vars(a), f, indent=1)
    for i, clip in enumerate(clips):
        dst = os.path.join(a.out, clip + ".jsonl")
        if os.path.exists(dst):
            continue
        t, n = time.time(), 0
        with open(dst + ".tmp", "w", encoding="utf-8") as f:
            for fi, img in iter_frames(clip_path(cfg, clip, "."), stride=a.stride):
                r = model.predict(img, imgsz=a.imgsz, conf=a.conf, verbose=False, device=a.device)[0]
                d = [[r.names[int(c)], round(float(p), 4), *[round(float(v), 1) for v in b]]
                     for c, p, b in zip(r.boxes.cls, r.boxes.conf, r.boxes.xyxy)]
                f.write(json.dumps({"f": fi, "d": d}, ensure_ascii=False) + "\n")
                n += len(d)
        os.replace(dst + ".tmp", dst)
        print(f"[{i + 1}/{len(clips)}] {clip}: {n} detections, {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
