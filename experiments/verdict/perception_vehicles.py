"""P7 (mixed traffic): detect and track road users on every streetview clip.

Vietnamese mixed traffic: motorbikes dominate, buses and trucks often hide roadside signs. This pass gives, per processed
frame, the tracked road users; it is used for
  (1) occlusion-aware merging of sign-track fragments (a sign hidden by a bus is one sign, not two),
  (2) a "mixed traffic" expert for the latent hub (counts / positions of motorbikes, cars, buses near the sign),
  (3) context for vehicle-scoped rules (P.104 no motorbikes, P.106a no trucks, S.505a vehicle plates).
Detector: YOLO11-m pretrained on COCO (person, bicycle, car, motorcycle, bus, truck), ByteTrack, every 2nd frame.
It is NOT fine-tuned: COCO classes cover these road users; a check on streetview frames is reported in LOG.

    python experiments/verdict/perception_vehicles.py --out results/verdict/vehicles [--clips MOVI1569 ...]
Output: <out>/<clip>.jsonl, one line per processed frame {"f": frame, "t": [[track_id, cls, conf, x1, y1, x2, y2], ...]}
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

CLASSES = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/verdict/vehicles")
    ap.add_argument("--weights", default="yolo11m.pt")
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--clips", nargs="*")
    a = ap.parse_args()
    from ultralytics import YOLO
    cfg = load_config("configs/datasets/streetview.yaml")
    clips = a.clips or [c for ch in cfg["chains"].values() for c in ch]
    os.makedirs(a.out, exist_ok=True)
    json.dump({**vars(a), "classes": CLASSES}, open(os.path.join(a.out, "_run.json"), "w"), indent=1)
    for clip in clips:
        dst = os.path.join(a.out, clip + ".jsonl")
        if os.path.exists(dst):
            continue
        vp = next(p for d in cfg["video_dirs"] for p in [os.path.join(d, clip + ".mp4")] if os.path.exists(p))
        model = YOLO(a.weights)          # fresh tracker state per clip
        t0, n = time.time(), 0
        with open(dst + ".tmp", "w") as fh:
            for i, r in enumerate(model.track(vp, stream=True, vid_stride=a.stride, imgsz=a.imgsz, conf=a.conf,
                                              classes=list(CLASSES), tracker="bytetrack.yaml", persist=True,
                                              verbose=False)):
                b = r.boxes
                rows = []
                if b is not None and b.id is not None:
                    for tid, c, p, xy in zip(b.id.tolist(), b.cls.tolist(), b.conf.tolist(), b.xyxy.tolist()):
                        rows.append([int(tid), CLASSES[int(c)], round(p, 3), *[round(v, 1) for v in xy]])
                fh.write(json.dumps({"f": i * a.stride, "t": rows}) + "\n")
                n += len(rows)
        os.replace(dst + ".tmp", dst)
        print(f"{clip}: {n} boxes, {time.time() - t0:.0f}s", flush=True)
    print("VEHICLES_DONE")


if __name__ == "__main__":
    main()
