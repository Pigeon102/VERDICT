"""P2: train the sign-code classifier on crops and compare it with the detector's code (experiments/verdict/PLAN.md §4).

Train = public train crops + streetview train crops; model selection on streetview VAL crops; final numbers on
streetview val and test. Score per SIGN (majority vote over the crops of its track) and per crop; the detector baseline
is the track code of the detector (sv_meta.json "detector_code").

    python experiments/verdict/perception_cls_train.py --data data/verdict_cls --epochs 30
Output: results/verdict/perception/cls/ (ultralytics run) and results/verdict/perception/cls.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
from collections import Counter, defaultdict

CLASSES = ["P.102", "P.127", "P.130", "P.131a", "other"]


def link_tree(src_dirs, dst):
    for c in CLASSES:
        os.makedirs(os.path.join(dst, c), exist_ok=True)
    for sd in src_dirs:
        for c in CLASSES:
            for f in glob.glob(os.path.join(sd, c, "*.jpg")):
                t = os.path.join(dst, c, os.path.basename(sd) + "_" + os.path.basename(f))
                if not os.path.exists(t):
                    os.symlink(os.path.abspath(f), t)


def macro_f1(pairs):
    labs = sorted({g for g, _ in pairs})
    f1s = []
    for c in labs:
        tp = sum(g == c and p == c for g, p in pairs)
        fp = sum(g != c and p == c for g, p in pairs)
        fn = sum(g == c and p != c for g, p in pairs)
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp else 0.0)
    return round(sum(f1s) / len(f1s), 4) if f1s else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/verdict_cls")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--imgsz", type=int, default=128)
    ap.add_argument("--model", default="yolo11s-cls.pt")
    ap.add_argument("--weights", default=None, help="skip training, evaluate these weights")
    a = ap.parse_args()
    from ultralytics import YOLO
    ds = os.path.join(a.data, "_ds")
    link_tree([os.path.join(a.data, "pub_train"), os.path.join(a.data, "sv_train")], os.path.join(ds, "train"))
    link_tree([os.path.join(a.data, "sv_val")], os.path.join(ds, "val"))
    link_tree([os.path.join(a.data, "sv_test")], os.path.join(ds, "test"))
    if a.weights:
        weights = a.weights
    else:
        model = YOLO(a.model)
        model.train(data=ds, epochs=a.epochs, imgsz=a.imgsz, batch=256, project=os.path.abspath("results/verdict/perception"),
                    name="cls", exist_ok=True, seed=0, deterministic=True, verbose=False, plots=False)
        weights = str(model.trainer.best)          # ultralytics may nest the project dir; ask the trainer
    print("weights:", weights, flush=True)
    best = YOLO(weights)
    meta = {(m["clip"], m["id"]): m for m in json.load(open(os.path.join(a.data, "sv_meta.json")))}
    out = {}
    for split in ("val", "test"):
        crops = defaultdict(list)
        for c in CLASSES[:-1]:
            for f in glob.glob(os.path.join(a.data, f"sv_{split}", c, "*.jpg")):
                clip, rid = os.path.basename(f).split("_")[:2]
                crops[(clip, rid)].append(f)
        per_crop, per_sign, det = [], [], []
        for key, fs in crops.items():
            gold = meta[key]["sign"]
            preds = [best.names[int(r.probs.top1)] for r in best.predict(fs, imgsz=a.imgsz, verbose=False)]
            per_crop += [(gold, p) for p in preds]
            vote = Counter(preds).most_common(1)[0][0]
            per_sign.append((gold, vote))
            det.append((gold, meta[key]["detector_code"]))
        out[split] = {
            "signs": len(per_sign), "crops": len(per_crop),
            "classifier_sign_acc": round(sum(g == p for g, p in per_sign) / len(per_sign), 4),
            "classifier_sign_macro_f1": macro_f1(per_sign),
            "classifier_crop_acc": round(sum(g == p for g, p in per_crop) / len(per_crop), 4),
            "detector_sign_acc": round(sum(g == p for g, p in det) / len(det), 4),
            "detector_sign_macro_f1": macro_f1(det),
            "confusion_classifier": Counter(f"{g}->{p}" for g, p in per_sign if g != p),
            "confusion_detector": Counter(f"{g}->{p}" for g, p in det if g != p),
        }
    out["weights"] = weights
    json.dump(out, open("results/verdict/perception/cls.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
