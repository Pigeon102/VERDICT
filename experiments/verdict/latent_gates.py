"""Latent per perception, gate G1 (PLAN §12): does the raw feature of a perception carry task information that its text
form does not? Run before training any adapter for that perception.

    python experiments/verdict/latent_gates.py plate_feats      # GPU, P5 v3 probs + embedding per sign event
    python experiments/verdict/latent_gates.py g1               # CPU -> experiments/verdict/latent_g1.json

Expert "sign" = main sign + its plate (user decision 29/11).
  text  = what the text channel (serial2) gives the VLM: P2 class probabilities, 15 geometry numbers, and the P5 plate
          class probabilities (6)
  raw   = text + mean 1280-d crop embedding of the main sign (P2 penultimate) + 1280-d plate crop embedding (P5 v3
          penultimate)
Targets on the gold-matched sign events: governs my road (balanced accuracy) and exact code (accuracy).
Probe: standardised logistic regression; C chosen on val for each feature set separately; train = train + RoadBuddy.
G1 passes when raw - text > 0 on val with a paired clip-bootstrap CI that excludes 0. Test is printed for information
only and is not used for the decision.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

H = "results/verdict/hub"
P5_W = "results/verdict/perception/plates_v3/weights/best.pt"


def plate_feats():
    import yaml
    from streetview_tracks_vs_labels import build_tracks
    from ultralytics import YOLO
    import perception_plates as PL
    import run_vlm_perception as RV
    from verdict.ontology.loader import load_ontology
    from verdict.sv import evidence as EV
    from verdict.sv.data import DATASETS, index_for
    onto = load_ontology("ontology")
    m = YOLO(P5_W)
    emb = {}
    m.model.model[-1].linear.register_forward_hook(lambda mod, i, o: emb.__setitem__("x", i[0].detach().cpu().numpy()))
    for split in ("train", "val", "test", "rb"):
        ds = DATASETS["rb" if split == "rb" else "streetview"]
        cfg, idx, _ = index_for("rb" if split == "rb" else "streetview")
        clips = list(idx) if split == "rb" else yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))[split]
        events = EV.sign_events(idx, clips, ds["dets"], onto.class_map(), build_tracks)
        vid = RV.Video(cfg)
        out = {}
        for e in events:
            eid = ("R" + e["id"][1:]) if split == "rb" else e["id"]      # same ids as latent_hub build
            crops = PL.plate_crops(vid, e)
            if not crops:
                continue
            ps, es = [], []
            for _, c in crops:
                r = m.predict(c, imgsz=160, verbose=False)[0]
                ps.append(r.probs.data.cpu().numpy()); es.append(emb["x"][0])
            out[f"{eid}|probs"] = np.mean(ps, 0).astype(np.float32)
            out[f"{eid}|emb"] = np.mean(es, 0).astype(np.float32)
        np.savez(os.path.join(H, split, "plate_feats.npz"), **out)
        print(split, len(out) // 2, "events with plate features")


def _rows(split):
    z = np.load(os.path.join(H, split, "feats.npz"))
    pz = np.load(os.path.join(H, split, "plate_feats.npz"))
    rows = []
    for l in open(os.path.join(H, split, "samples.jsonl")):
        s = json.loads(l)
        if s["kind"] != "sign" or s["target"] is None:
            continue
        t = json.loads(s["target"])
        i = s["id"]
        pp = pz[f"{i}|probs"] if f"{i}|probs" in pz.files else np.zeros(6, np.float32)
        pe = pz[f"{i}|emb"] if f"{i}|emb" in pz.files else np.zeros(1280, np.float32)
        text = np.concatenate([z[f"s|{i}|probs"], z[f"s|{i}|geo"], pp])
        raw = np.concatenate([text, z[f"s|{i}|crops"].mean(0), pe])
        clip = (s.get("gold_key") or "x|").split("|")[0]
        rows.append({"text": text, "raw": raw, "applies": int(t["governs_my_road"] == "yes"), "code": t["code"],
                     "clip": clip})
    return rows


def _fit_predict(Xtr, ytr, Xev, C):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    m = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=5000, class_weight="balanced"))
    m.fit(Xtr, ytr)
    return m.predict(Xev)


def _ba(y, p):
    cls = sorted(set(y))
    return float(np.mean([np.mean([pi == c for yi, pi in zip(y, p) if yi == c]) for c in cls])) if cls else None


def g1(n_boot=2000):
    tr = _rows("train") + _rows("rb")
    va, te = _rows("val"), _rows("test")
    out = {"n": {"train": len(tr), "val": len(va), "test": len(te)}}
    for target, metric in (("applies", _ba), ("code", lambda y, p: float(np.mean([a == b for a, b in zip(y, p)])))):
        ytr = [r[target] for r in tr]
        if len(set(ytr)) < 2:
            continue
        res = {}
        preds = {}
        for fs in ("text", "raw"):
            Xtr = np.stack([r[fs] for r in tr])
            best = None
            for C in (0.001, 0.01, 0.1, 1.0):
                pv = _fit_predict(Xtr, ytr, np.stack([r[fs] for r in va]), C)
                v = metric([r[target] for r in va], pv)
                if best is None or v > best[0]:
                    best = (v, C, pv)
            pt = _fit_predict(Xtr, ytr, np.stack([r[fs] for r in te]), best[1])
            preds[fs] = (best[2], pt)
            res[fs] = {"C": best[1], "val": round(best[0], 4), "test": round(metric([r[target] for r in te], pt), 4)}
        # paired clip bootstrap on val: raw - text
        rng = random.Random(0)
        clips = sorted({r["clip"] for r in va})
        by = {c: [i for i, r in enumerate(va) if r["clip"] == c] for c in clips}
        y = [r[target] for r in va]
        diffs = []
        for _ in range(n_boot):
            ids = [i for c in (rng.choice(clips) for _ in clips) for i in by[c]]
            yy = [y[i] for i in ids]
            if len(set(yy)) < 2 and target == "applies":
                continue
            diffs.append(metric(yy, [preds["raw"][0][i] for i in ids]) - metric(yy, [preds["text"][0][i] for i in ids]))
        diffs.sort()
        lo, hi = diffs[int(0.025 * len(diffs))], diffs[int(0.975 * len(diffs)) - 1]
        res["val_raw_minus_text"] = {"diff": round(res["raw"]["val"] - res["text"]["val"], 4), "lo": round(lo, 4),
                                     "hi": round(hi, 4)}
        res["G1_pass"] = lo > 0
        out[target] = res
    json.dump(out, open("experiments/verdict/latent_g1.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plate_feats", "g1"])
    a = ap.parse_args()
    {"plate_feats": plate_feats, "g1": g1}[a.cmd]()
