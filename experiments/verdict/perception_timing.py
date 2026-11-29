"""Measured perception run time (COST_HALLUCINATION.md: the VLM-seconds column of the pipeline did not include perception).

    python experiments/verdict/perception_timing.py      # GPU -> results/verdict/perception/timing.json

Each model runs with the pipeline's settings on the first N frames of one test clip (MOVI1580), after 10 warm-up calls,
one image per call as in the pipeline scripts (P0 in batches of 4, as perception_seg.py):
  P1 detector  YOLO26-M, imgsz 640, conf 0.05, every 2nd frame (results/streetview/dets_gpu)
  P0 seg       Mask2Former Swin-L fp16, batch 4, every 10th frame
  P7 traffic   YOLO11-m + ByteTrack, imgsz 960, every 2nd frame
  P2 / P5      yolo11s-cls on crops (imgsz 128 / 160): per crop
The test-set total is the measured seconds per processed frame times the number of frames each model processes on the
19 test clips (duration x fps / stride); it is a computation from the measurement, labelled as such.
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

N = 200


def main():
    import cv2
    import numpy as np
    import torch
    import yaml
    from PIL import Image
    from ultralytics import YOLO
    import sv_bench as B
    from verdict.eval.streetview import load_config
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    clip = "MOVI1580"
    vp = next(p for d in cfg["video_dirs"] for p in [os.path.join(d, clip + ".mp4")] if os.path.exists(p))
    cap = cv2.VideoCapture(vp)
    frames = []
    while len(frames) < N:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(im)
    test = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))["test"]
    n_test_frames = sum(idx[c].duration * idx[c].fps for c in test)
    out = {"clip": clip, "n_frames_measured": len(frames), "test_frames": round(n_test_frames), "gpu": torch.cuda.get_device_name(0)}

    def timed(fn, items, warm=10):
        for x in items[:warm]:
            fn(x)
        torch.cuda.synchronize()
        t = time.time()
        for x in items:
            fn(x)
        torch.cuda.synchronize()
        return (time.time() - t) / len(items)

    p1 = YOLO("checkpoints/e1_yolo26m_best.pt")
    s = timed(lambda im: p1.predict(im, imgsz=640, conf=0.05, verbose=False), frames)
    out["P1"] = {"s_per_frame": round(s, 4), "stride": 2, "test_seconds": round(s * n_test_frames / 2, 1)}
    p7 = YOLO("yolo11m.pt")
    s = timed(lambda im: p7.track(im, imgsz=960, conf=0.25, persist=True, verbose=False,
                                  classes=[0, 1, 2, 3, 5, 7]), frames)
    out["P7"] = {"s_per_frame": round(s, 4), "stride": 2, "test_seconds": round(s * n_test_frames / 2, 1)}
    crops = [im[200:328, 600:728] for im in frames]
    for name, w, sz in (("P2", "runs/classify/results/verdict/perception/cls/weights/best.pt", 128),
                        ("P5", "results/verdict/perception/plates_v3/weights/best.pt", 160)):
        m = YOLO(w)
        out[name] = {"s_per_crop": round(timed(lambda c: m.predict(c, imgsz=sz, verbose=False), crops), 4)}
    del p1, p7
    torch.cuda.empty_cache()
    from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
    sid = "facebook/mask2former-swin-large-mapillary-vistas-semantic"
    proc = AutoImageProcessor.from_pretrained(sid)
    seg = Mask2FormerForUniversalSegmentation.from_pretrained(sid, dtype=torch.float16).to("cuda").eval()

    @torch.no_grad()
    def run(batch):
        x = proc(images=[Image.fromarray(b[:, :, ::-1]) for b in batch], return_tensors="pt").to("cuda")
        x["pixel_values"] = x["pixel_values"].half()
        o = seg(**x)
        proc.post_process_semantic_segmentation(o, target_sizes=[(180, 320)] * len(batch))
    batches = [frames[i:i + 4] for i in range(0, len(frames) - 3, 4)]
    s = timed(run, batches, warm=3) / 4
    out["P0"] = {"s_per_frame": round(s, 4), "stride": 10, "test_seconds": round(s * n_test_frames / 10, 1)}
    out["total_perception_test_seconds"] = round(sum(out[k]["test_seconds"] for k in ("P0", "P1", "P7")), 1)
    out["total_without_P7"] = round(out["P0"]["test_seconds"] + out["P1"]["test_seconds"], 1)
    os.makedirs("results/verdict/perception", exist_ok=True)
    json.dump(out, open("results/verdict/perception/timing.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
