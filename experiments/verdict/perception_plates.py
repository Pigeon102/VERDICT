"""P5: supplementary plates (biển phụ): presence + type classifier, and the OCR draft for the VLM.

Classes: none, S.508 (time), S.505a (vehicle / exception), S.501 (distance), S.503 (direction), S.509 (text / other).
Data
  star092304 plate crops (labels/supp_star092304/labels_all.csv, crops in data/supp_mining/crops): sign + region below.
    kind -> class: time S.508, vehicle and exception S.505a, distance S.501, direction S.503, warning_text / other S.509;
    plate=no -> none. Split by GROUP so one physical plate never sits in two splits: readable Vietnamese crops are grouped
    by their text, the rest by the duplicate representative (dup_map.json); groups hashed 70 / 15 / 15.
  streetview: the 111 plates Nhan reviewed (train split -> training, val -> model selection, test -> held out) (labels/streetview_v3/plates_review.csv). Each reviewed
    regulation is matched to a perception sign event (same family, pass within 5 s) and cut with the SAME close-up
    function the VLM receives (run_vlm_perception.sign_images), so the classifier is tested on what the pipeline sees.
Model: yolo11s-cls, imgsz 160; checkpoint chosen on star092304 val.

    python experiments/verdict/perception_plates.py build
    python experiments/verdict/perception_plates.py train
Output: data/verdict_plates/{train,val,test,sv_val,sv_test}/<class>/, results/verdict/perception/plates.json
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import os
import shutil
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import yaml  # noqa: E402

CLASSES = ["none", "S.508", "S.505a", "S.501", "S.503", "S.509"]
KIND = {"time": "S.508", "vehicle": "S.505a", "exception": "S.505a", "distance": "S.501", "direction": "S.503",
        "warning_text": "S.509", "other": "S.509"}
HUMAN = {"S.508": "S.508", "S.505a": "S.505a", "S.501": "S.501", "S.503": "S.503", "S.509": "S.509", "other": "S.509",
         "none": "none"}
OUT = "data/verdict_plates"


def split_of_group(g):
    h = int(hashlib.md5(g.encode()).hexdigest(), 16) % 100
    return "train" if h < 70 else ("val" if h < 85 else "test")


def plate_groups(rows, dup):
    """Union-find over crops: same duplicate representative OR same readable text -> one physical-plate group.
    v1 grouped readable crops by text and the others by duplicate representative, so one plate seen sharp in one frame
    and blurred in another could fall into two splits (leak); the union closes that (audit 29/11)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    for r in rows:
        union("id:" + r["id"], "dup:" + str(dup.get(r["id"], r["id"])))
        if r["readable"] == "yes" and r["lang"] == "vi" and r["text"]:
            union("id:" + r["id"], "text:" + r["text"].strip().upper())
    return {r["id"]: find("id:" + r["id"]) for r in rows}


def build_public():
    rows = list(csv.DictReader(open("labels/supp_star092304/labels_all.csv", encoding="utf-8-sig")))
    dup = json.load(open("labels/supp_star092304/dup_map.json"))
    group = plate_groups(rows, dup)
    n = Counter()
    for r in rows:
        if r["plate"] == "no":
            c = "none"
        elif r["plate"] in ("yes", "cut") and r["kind"] in KIND:
            c = KIND[r["kind"]]
        else:
            continue
        s = split_of_group(group[r["id"]])
        src = os.path.join("data/supp_mining/crops", r["id"] + ".png")
        if not os.path.exists(src):
            continue
        d = os.path.join(OUT, s, c)
        os.makedirs(d, exist_ok=True)
        shutil.copy(src, os.path.join(d, r["id"] + ".png"))
        n[(s, c)] += 1
    return n


def build_streetview():
    import cv2
    import run_vlm_perception as RV
    import sv_bench as B
    from streetview_tracks_vs_labels import build_tracks
    from verdict.eval import streetview as sv
    from verdict.eval.streetview import load_config
    from verdict.ontology.loader import load_ontology
    from verdict.sv import evidence as EV
    from verdict.sv import forms as FM
    onto = load_ontology("ontology")
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    split_of = {c: s for s in splits for c in splits[s]}
    labels = {r["key"]: r for r in sv.load_labels(B.LABELS, idx, {c: onto.extent_kind(c) for c in onto.main_codes()})}
    events = EV.sign_events(idx, list(idx), "results/streetview/dets_gpu", onto.class_map(), build_tracks)
    codes = json.load(open("results/verdict/perception/event_codes.json"))
    for e in events:
        e["code"] = codes.get(f"{e['clip']}|{e['first_f']}", e["detector_code"])
    vid = RV.Video(cfg)
    n, miss = Counter(), 0
    for r in csv.DictReader(open("labels/streetview_v3/plates_review.csv", encoding="utf-8-sig")):
        if r["status"] != "ok" or r["human_type"] not in HUMAN or r["item"] not in labels:
            continue
        g = labels[r["item"]]
        s = split_of[g["clip"]]
        e = FM.match_event({"chain": g["chain"], "code": g["sign"], "pass_t": g["pass_t"]}, [g]) and \
            next((e for e in events if e["chain"] == g["chain"] and abs(e["pass_t"] - g["pass_t"]) <= FM.GATE_S
                  and FM.family(e["code"]) == FM.family(g["sign"])), None)
        if not e:
            miss += 1
            continue
        parts = RV.sign_images(vid, e)
        if not parts:
            miss += 1
            continue
        c = HUMAN[r["human_type"]]
        d = os.path.join(OUT, f"sv_{s}", c)
        os.makedirs(d, exist_ok=True)
        cv2.imwrite(os.path.join(d, r["item"].replace("|", "_") + ".jpg"), parts[0][1])
        n[(f"sv_{s}", c)] += 1
    n[("streetview_unmatched", "-")] = miss
    return n


def train():
    from ultralytics import YOLO
    ds = os.path.join(OUT, "_ds")
    # v2 (29/11): v1 trained on star092304 only and failed on streetview (type acc 0.26, plates read as "none":
    # 640x640 web crops vs blurry 720p dashcam crops). Streetview TRAIN plates are added to training and streetview VAL
    # to model selection; streetview TEST stays held out.
    src = {"train": ["train", "sv_train"], "val": ["val", "sv_val"], "test": ["test"]}
    for s in ("train", "val", "test"):
        for c in CLASSES:
            os.makedirs(os.path.join(ds, s, c), exist_ok=True)
            for f in [f for d in src[s] for f in glob.glob(os.path.join(OUT, d, c, "*"))]:
                t = os.path.join(ds, s, c, os.path.basename(f))
                if not os.path.exists(t):
                    os.symlink(os.path.abspath(f), t)
    m = YOLO("yolo11s-cls.pt")
    m.train(data=ds, epochs=40, imgsz=160, batch=128, project=os.path.abspath("results/verdict/perception"),
            name="plates", exist_ok=True, seed=0, deterministic=True, verbose=False, plots=False)
    best = YOLO(str(m.trainer.best))
    out = {"weights": str(m.trainer.best)}
    for s in ("test", "sv_test"):
        pairs = []
        for c in CLASSES:
            fs = glob.glob(os.path.join(OUT, s, c, "*"))
            if fs:
                pairs += [(c, best.names[int(r.probs.top1)]) for r in best.predict(fs, imgsz=160, verbose=False)]
        if not pairs:
            continue
        pres = [(g != "none", p != "none") for g, p in pairs]
        out[s] = {"n": len(pairs), "type_acc": round(sum(g == p for g, p in pairs) / len(pairs), 4),
                  "presence_acc": round(sum(a == b for a, b in pres) / len(pres), 4),
                  "gold": dict(Counter(g for g, _ in pairs)),
                  "confusion": dict(Counter(f"{g}->{p}" for g, p in pairs if g != p))}
    json.dump(out, open("results/verdict/perception/plates.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "train"])
    a = ap.parse_args()
    if a.cmd == "build":
        n = build_public()
        n.update(build_streetview())
        summary = {f"{s}/{c}": v for (s, c), v in sorted(n.items())}
        os.makedirs("results/verdict/perception", exist_ok=True)
        json.dump(summary, open("results/verdict/perception/plates_data.json", "w"), indent=1)
        print(json.dumps(summary, indent=1))
    else:
        train()


if __name__ == "__main__":
    main()
