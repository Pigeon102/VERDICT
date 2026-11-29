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


# ------------------------------------------------------------------------------------------------- v3 (29/11)
# v2 reached type 0.435 on streetview test, mostly plates read as "none" (S.508 -> none 11/26). Two causes found:
#   (1) geometry mismatch: star092304 crops are tight (sign + text below, +-0.4 sign widths, down to 1.6 sign heights),
#       the streetview crop was the VLM close-up (+-1.2 widths, from one height above to 2.5 below, resized to 256 px):
#       the plate is small and surrounded by background;
#   (2) one crop per plate: 18 streetview training crops, 4 for selection.
# v3: the SAME geometry as star092304 for streetview (plate_crops), K closest frames per plate (training and test-time
# mean of the class probabilities), and a dashcam-degraded copy of every star092304 training / validation crop.
OUT3 = "data/verdict_plates_v3"
K_FRAMES = 5


def plate_crops(vid, e, k=K_FRAMES):
    """Crops of the sign + the region below, star092304 geometry, at native resolution, from the k closest frames."""
    from verdict.sv import evidence as EV
    out = []
    for f in EV.best_frames(e["boxes"], k):
        im = vid.frame(e["clip"], f)
        if im is None:
            continue
        x1, y1, x2, y2 = e["boxes"][str(f)]
        w, h = x2 - x1, y2 - y1
        H, W_ = im.shape[:2]
        c = im[int(max(0, y1 - 0.05 * h)):int(min(H, y2 + 1.6 * h)), int(max(0, x1 - 0.4 * w)):int(min(W_, x2 + 0.4 * w))]
        if c.shape[0] >= 8 and c.shape[1] >= 8:
            out.append((f, c))
    return out


def degrade(img, rng):
    """Dashcam-like copy of a web crop: down-scale to a 20-70 px tall crop and back, light blur, JPEG 30-75."""
    import cv2
    h, w = img.shape[:2]
    t = rng.randint(20, 70)
    s = min(1.0, t / max(1, h))
    small = cv2.resize(img, (max(4, int(w * s)), max(4, int(h * s))), interpolation=cv2.INTER_AREA)
    up = cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
    if rng.random() < 0.5:
        up = cv2.GaussianBlur(up, (3, 3), rng.uniform(0.3, 1.0))
    ok, buf = cv2.imencode(".jpg", up, [cv2.IMWRITE_JPEG_QUALITY, rng.randint(30, 75)])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def build_v3():
    import random as _r
    import cv2
    import run_vlm_perception as RV
    import sv_bench as B
    from streetview_tracks_vs_labels import build_tracks
    from verdict.eval import streetview as sv
    from verdict.eval.streetview import load_config
    from verdict.ontology.loader import load_ontology
    from verdict.sv import evidence as EV
    from verdict.sv import forms as FM
    rng = _r.Random(0)
    n = Counter()
    # star092304: clean copy in every split, + a degraded copy in train and val (test stays clean: the public score)
    for s in ("train", "val", "test"):
        for c in CLASSES:
            for f in glob.glob(os.path.join(OUT, s, c, "*")):
                d = os.path.join(OUT3, s, c)
                os.makedirs(d, exist_ok=True)
                shutil.copy(f, os.path.join(d, os.path.basename(f)))
                n[(s, c)] += 1
                if s in ("train", "val"):
                    im = cv2.imread(f)
                    if im is not None:
                        cv2.imwrite(os.path.join(d, "deg_" + os.path.basename(f).rsplit(".", 1)[0] + ".jpg"), degrade(im, rng))
                        n[(s + "_degraded", c)] += 1
    # streetview: reviewed plates, K frames each, same matching as v2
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
    miss = 0
    for r in csv.DictReader(open("labels/streetview_v3/plates_review.csv", encoding="utf-8-sig")):
        if r["status"] != "ok" or r["human_type"] not in HUMAN or r["item"] not in labels:
            continue
        g = labels[r["item"]]
        s = split_of[g["clip"]]
        e = next((e for e in events if e["chain"] == g["chain"] and abs(e["pass_t"] - g["pass_t"]) <= FM.GATE_S
                  and FM.family(e["code"]) == FM.family(g["sign"])), None)
        crops = plate_crops(vid, e) if e else []
        if not crops:
            miss += 1
            continue
        c = HUMAN[r["human_type"]]
        d = os.path.join(OUT3, f"sv_{s}", c)
        os.makedirs(d, exist_ok=True)
        for f, im in crops:
            cv2.imwrite(os.path.join(d, f"{r['item'].replace('|', '_')}__f{f}.jpg"), im)
        n[(f"sv_{s}", c)] += 1
        n[(f"sv_{s}_crops", c)] += len(crops)
    n[("streetview_unmatched", "-")] = miss
    return n


def predict_plate(model, crops, imgsz=160):
    """Mean class probabilities over the crops of one plate -> (class, probability)."""
    import numpy as np
    rs = model.predict([c for _, c in crops], imgsz=imgsz, verbose=False)
    p = np.mean([r.probs.data.cpu().numpy() for r in rs], axis=0)
    return model.names[int(p.argmax())], float(p.max())


def train_v3(imgsz=160, epochs=60):
    from ultralytics import YOLO
    import cv2
    ds = os.path.join(OUT3, "_ds")
    src = {"train": ["train", "sv_train"], "val": ["val", "sv_val"], "test": ["test"]}
    for s in ("train", "val", "test"):
        for c in CLASSES:
            os.makedirs(os.path.join(ds, s, c), exist_ok=True)
            for f in [f for d in src[s] for f in glob.glob(os.path.join(OUT3, d, c, "*"))]:
                t = os.path.join(ds, s, c, os.path.basename(f))
                if not os.path.exists(t):
                    os.symlink(os.path.abspath(f), t)
    m = YOLO("yolo11s-cls.pt")
    m.train(data=ds, epochs=epochs, imgsz=imgsz, batch=128, project=os.path.abspath("results/verdict/perception"),
            name="plates_v3", exist_ok=True, seed=0, deterministic=True, verbose=False, plots=False)
    best = YOLO(str(m.trainer.best))
    out = {"weights": str(m.trainer.best), "imgsz": imgsz, "k_frames": K_FRAMES}
    for s in ("test", "sv_val", "sv_test"):
        crops_by = defaultdict(list)                      # plate -> crops (star092304: one crop per plate)
        for c in CLASSES:
            for f in glob.glob(os.path.join(OUT3, s, c, "*")):
                crops_by[(c, os.path.basename(f).split("__f")[0])].append((0, cv2.imread(f)))
        if not crops_by:
            continue
        pairs = [(c, predict_plate(best, cr, imgsz)[0]) for (c, _), cr in sorted(crops_by.items())]
        pres = [(g != "none", p != "none") for g, p in pairs]
        out[s] = {"n_plates": len(pairs), "type_acc": round(sum(g == p for g, p in pairs) / len(pairs), 4),
                  "presence_acc": round(sum(a == b for a, b in pres) / len(pres), 4),
                  "gold": dict(Counter(g for g, _ in pairs)),
                  "confusion": dict(Counter(f"{g}->{p}" for g, p in pairs if g != p))}
    json.dump(out, open("results/verdict/perception/plates_v3.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "train", "build_v3", "train_v3"])
    ap.add_argument("--imgsz", type=int, default=160)
    a = ap.parse_args()
    if a.cmd == "build_v3":
        n = build_v3()
        summary = {f"{s}/{c}": v for (s, c), v in sorted(n.items())}
        json.dump(summary, open("results/verdict/perception/plates_v3_data.json", "w"), indent=1)
        print(json.dumps(summary, indent=1))
        return
    if a.cmd == "train_v3":
        train_v3(a.imgsz)
        return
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
