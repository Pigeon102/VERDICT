"""P0: semantic segmentation for the junction candidates (port of the Kaggle kernel verdict-streetview-seg).

Mask2Former Swin-L Mapillary Vistas (66 classes), every STRIDE-th frame, class ids as uint8 at 320x180, batches of 4, fp16.
Same settings as the streetview run, so features are comparable across datasets.

    python experiments/verdict/perception_seg.py --config configs/datasets/roadbuddy24.yaml --out results/verdict/rb/seg
Output: <out>/<clip>.npz (frames, sem) and <out>/meta.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from verdict.eval.streetview import load_config  # noqa: E402

SEG_ID = "facebook/mask2former-swin-large-mapillary-vistas-semantic"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stride", type=int, default=10)
    a = ap.parse_args()
    import cv2
    import numpy as np
    import torch
    from PIL import Image
    from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
    W, Hh = 320, 180
    cfg = load_config(a.config)
    os.makedirs(a.out, exist_ok=True)
    proc = AutoImageProcessor.from_pretrained(SEG_ID)
    seg = Mask2FormerForUniversalSegmentation.from_pretrained(SEG_ID, dtype=torch.float16).to("cuda").eval()
    json.dump({"seg": SEG_ID, "stride": a.stride, "size": [W, Hh], "id2label": seg.config.id2label},
              open(os.path.join(a.out, "meta.json"), "w"))

    @torch.no_grad()
    def run(batch):
        x = proc(images=[Image.fromarray(b) for b in batch], return_tensors="pt").to("cuda")
        x["pixel_values"] = x["pixel_values"].half()
        o = seg(**x)
        return [s.cpu().numpy().astype(np.uint8)
                for s in proc.post_process_semantic_segmentation(o, target_sizes=[(Hh, W)] * len(batch))]

    clips = [c for ch in cfg["chains"].values() for c in ch]
    for clip in clips:
        dst = os.path.join(a.out, clip + ".npz")
        if os.path.exists(dst):
            continue
        vp = next(p for d in cfg["video_dirs"] for p in [os.path.join(d, clip + ".mp4")] if os.path.exists(p))
        t = time.time()
        cap = cv2.VideoCapture(vp)
        frames, sems, buf, bf, f = [], [], [], [], 0
        while cap.grab():
            if f % a.stride == 0:
                ok, img = cap.retrieve()
                if ok:
                    buf.append(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); bf.append(f)
                if len(buf) == 4:
                    sems += run(buf); frames += bf; buf, bf = [], []
            f += 1
        if buf:
            sems += run(buf); frames += bf
        np.savez_compressed(dst, frames=np.array(frames), sem=np.array(sems))
        print(clip, len(frames), f"{time.time() - t:.0f}s", flush=True)
    print("SEG_DONE", len(clips))


if __name__ == "__main__":
    main()
