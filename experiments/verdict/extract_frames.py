"""Extract frames once for every VLM experiment: 2 frames per second, 640x360 JPEG.

    python experiments/verdict/extract_frames.py --videos-root <dir holding data/streetview_*> [--fps 2]

Output: results/verdict/frames_2fps/<clip>/<frame>.jpg plus index.json {clip: [[frame, chain_t], ...]}.
Frames are sampled on the clip's own frame grid (every round(fps_clip / fps) frames) so that chain_t is exact.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import cv2

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sv_bench as B  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos-root", default=".")
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--out", default="results/verdict/frames_2fps")
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--dataset", default="streetview", help="name in verdict.sv.data.DATASETS")
    a = ap.parse_args()
    from verdict.sv.data import DATASETS, index_for
    cfg, idx, _ = index_for(a.dataset)
    if a.dataset != "streetview" and a.out == "results/verdict/frames_2fps":
        a.out = DATASETS[a.dataset]["frames"]
    os.makedirs(a.out, exist_ok=True)
    index_f = os.path.join(a.out, "index.json")
    index = json.load(open(index_f)) if os.path.exists(index_f) else {}
    for clip, pos in sorted(idx.items(), key=lambda kv: (kv[1].chain, kv[1].order)):
        if clip in index:
            continue
        vp = next((p for d in cfg["video_dirs"] for p in [os.path.join(a.videos_root, d, clip + ".mp4")]
                   if os.path.exists(p)), None)
        if vp is None:                      # not uploaded yet: extracted on the next run
            print(clip, "missing video, skipped", flush=True)
            continue
        step = max(1, round(pos.fps / a.fps))
        d = os.path.join(a.out, clip)
        os.makedirs(d, exist_ok=True)
        cap = cv2.VideoCapture(vp)
        rows, f = [], 0
        while True:
            ok = cap.grab()
            if not ok:
                break
            if f % step == 0:
                ok, im = cap.retrieve()
                if ok:
                    h = round(im.shape[0] * a.width / im.shape[1])
                    cv2.imwrite(os.path.join(d, f"{f:05d}.jpg"), cv2.resize(im, (a.width, h), interpolation=cv2.INTER_AREA),
                                [cv2.IMWRITE_JPEG_QUALITY, 90])
                    rows.append([f, round(sv.chain_time(idx, clip, f), 3)])
            f += 1
        index[clip] = rows
        json.dump(index, open(index_f, "w"))
        print(clip, len(rows), "frames", flush=True)
    print("FRAMES_DONE", sum(len(v) for v in index.values()))


if __name__ == "__main__":
    main()
