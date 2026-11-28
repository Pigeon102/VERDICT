"""Code of every perception sign event from the P2 classifier (majority vote over up to 4 crops of the track).

    python experiments/verdict/classify_events.py --weights <best.pt> --out results/verdict/perception/event_codes.json
Output: {"<clip>|<first_frame>": code}; "other" votes keep the detector's code (the event exists because the detector
saw an in-scope sign; the classifier only arbitrates between in-scope codes).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import cv2  # noqa: E402
import yaml  # noqa: E402

import sv_bench as B  # noqa: E402
from perception_cls_data import crop  # noqa: E402
from streetview_tracks_vs_labels import build_tracks  # noqa: E402
from verdict.eval.streetview import load_config  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.sv import evidence as EV  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--out", default="results/verdict/perception/event_codes.json")
    ap.add_argument("--imgsz", type=int, default=128)
    a = ap.parse_args()
    from ultralytics import YOLO
    model = YOLO(a.weights)
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    clips = [c for s in yaml.safe_load(open("configs/datasets/streetview_splits.yaml")).values() for c in s]
    events = EV.sign_events(idx, clips, "results/streetview/dets_gpu", load_ontology("ontology").class_map(),
                            build_tracks)
    caps, out, changed = {}, {}, 0
    for e in events:
        if e["clip"] not in caps:
            vp = next(p for d in cfg["video_dirs"] for p in [os.path.join(d, e["clip"] + ".mp4")] if os.path.exists(p))
            caps[e["clip"]] = cv2.VideoCapture(vp)
        cap = caps[e["clip"]]
        ims = []
        for f in EV.best_frames(e["boxes"], 4):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, im = cap.read()
            if ok:
                ims.append(crop(im, e["boxes"][str(f)]))
        votes = Counter(model.names[int(r.probs.top1)] for r in model.predict(ims, imgsz=a.imgsz, verbose=False)) \
            if ims else Counter()
        votes.pop("other", None)
        code = votes.most_common(1)[0][0] if votes else e["detector_code"]
        changed += code != e["detector_code"]
        out[f"{e['clip']}|{e['first_f']}"] = code
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=0)
    print(len(out), "events,", changed, "codes changed from the detector")


if __name__ == "__main__":
    main()
