"""Perception quality checks that need no new training (PLAN §11: P7 and P0 were never measured on our data).

    python experiments/verdict/perception_quality.py p7_merge     # P7 task check against the gold signs (all splits)
    python experiments/verdict/perception_quality.py sample       # frames + P7 / P0 outputs for a manual check
    python experiments/verdict/perception_quality.py score_sample # after labels/perception_check/sample_labels.json

p7_merge: P7's job in the pipeline is to join two fragments of one sign hidden by a vehicle (traffic_merge). Each
  merge is checked against the gold signs: fragments are mapped to the nearest gold sign of the same family (pass time
  within 5 s); a merge is WRONG when its fragments map to two different gold signs, RIGHT when they map to one, and
  UNVERIFIABLE when at most one fragment maps to a gold sign. Also: gold signs found by the events before / after.
sample: a stratified random sample of frames (seed 0) from all clips: half where P0 says "crosswalk in the near band",
  half where it does not; for each frame the raw image, the P7 detections (conf >= 0.25) and the P0 features.
  A person (here: the agent, looking at each frame) writes, per frame, the number of clearly visible motorbikes and
  cars / buses / trucks, and whether a crosswalk is in the near band and a cross street opens on both sides.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import yaml  # noqa: E402

OUT = "results/verdict/perception/quality"
SAMPLE_DIR = os.path.join(OUT, "sample")
LABELS = "labels/perception_check/sample_labels.json"
VEH = {"motorcycle": "motorbike", "bicycle": "motorbike", "car": "car", "bus": "car", "truck": "car"}


def _events():
    import sv_bench as B
    from streetview_tracks_vs_labels import build_tracks
    from verdict.ontology.loader import load_ontology
    from verdict.sv import evidence as EV
    onto = load_ontology("ontology")
    _, (idx, _) = B._index()
    events = EV.sign_events(idx, list(idx), "results/streetview/dets_gpu", onto.class_map(), build_tracks)
    codes = json.load(open("results/verdict/perception/event_codes.json"))
    for e in events:
        e["code"] = codes.get(f"{e['clip']}|{e['first_f']}", e["detector_code"])
    return idx, events, onto


def p7_merge():
    import copy
    import run_vlm_perception as RV
    import sv_bench as B
    from verdict.eval import streetview as sv
    from verdict.eval.verdict_metrics import family
    idx, events, onto = _events()
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    split_of = {c: s for s in splits for c in splits[s]}
    gold = [r for r in sv.load_labels(B.LABELS, idx, {c: onto.extent_kind(c) for c in onto.main_codes()})
            if r.get("decision", "keep") == "keep"]

    def gold_of(e):
        c = [g for g in gold if g["chain"] == e["chain"] and family(g["sign"]) == family(e["code"])
             and abs(g["pass_t"] - e["pass_t"]) <= 5.0]
        return min(c, key=lambda g: abs(g["pass_t"] - e["pass_t"]))["key"] if c else None

    merged = RV.traffic_merge(copy.deepcopy(events), idx)
    res = {s: Counter() for s in ("train", "val", "test")}
    detail = []
    for m in merged:
        if not m.get("occluded_s"):
            continue
        frags = [e for e in events if e["clip"] == m["clip"] and family(e["code"]) == family(m["code"])
                 and m["first_f"] <= e["first_f"] <= m["last_f"]]
        keys = {gold_of(e) for e in frags} - {None}
        verdict = "wrong" if len(keys) > 1 else ("right" if len(keys) == 1 and sum(gold_of(e) is not None for e in frags) > 1
                                                 else "unverifiable")
        res[split_of[m["clip"]]][verdict] += 1
        detail.append({"clip": m["clip"], "code": m["code"], "fragments": [(e["first_f"], e["last_f"]) for e in frags],
                       "gold": sorted(keys), "verdict": verdict, "occluded_s": m["occluded_s"]})
    for name, evs in (("before", events), ("after", merged)):
        for s in res:
            found = {gold_of(e) for e in evs if split_of[e["clip"]] == s} - {None}
            n = sum(1 for g in gold if split_of[g["clip"]] == s and g["sign"] in ("P.130", "P.131a", "P.127", "P.102"))
            res[s][f"gold_found_{name}"] = len({k for k in found if any(g["key"] == k and g["sign"] in ("P.130", "P.131a", "P.127", "P.102") for g in gold)})
            res[s]["gold_in_scope"] = n
            res[s][f"events_{name}"] = sum(1 for e in evs if split_of[e["clip"]] == s)
    out = {"by_split": {s: dict(c) for s, c in res.items()}, "merges": detail}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "p7_merge.json"), "w"), indent=1)
    print(json.dumps(out["by_split"], indent=1))


def sample(n_each=20, seed=0):
    import cv2
    import numpy as np
    import run_vlm_perception as RV
    import sv_bench as B
    import sv_junctions as SJ
    from verdict.eval.streetview import load_config
    _, (idx, _) = B._index()
    cfg = load_config("configs/datasets/streetview.yaml")
    vid = RV.Video(cfg)
    rng = random.Random(seed)
    pos_pool, neg_pool = [], []
    for clip in sorted(idx):
        p = os.path.join(SJ.SEG, clip + ".npz")
        if not os.path.exists(p):
            continue
        z = np.load(p)
        f = SJ.features(z["sem"])
        for i, fr in enumerate(z["frames"]):
            item = (clip, int(fr), {k: round(float(v[i]), 3) for k, v in f.items()})
            (pos_pool if f["xwalk"][i] >= 0.02 else neg_pool).append(item)
    picks = rng.sample(pos_pool, n_each) + rng.sample(neg_pool, n_each)
    rng.shuffle(picks)
    os.makedirs(SAMPLE_DIR, exist_ok=True)
    meta = []
    for k, (clip, fr, feats) in enumerate(picks):
        im = vid.frame(clip, fr)
        if im is None:
            continue
        rows = RV.traffic_tracks(clip)
        near = min(rows, key=lambda r: abs(r["f"] - fr)) if rows else {"f": None, "t": []}
        dets = [t for t in near["t"] if t[2] >= 0.25 and t[1] in VEH]
        name = f"s{k:02d}.jpg"
        cv2.imwrite(os.path.join(SAMPLE_DIR, name), cv2.resize(im, (960, 540)))
        meta.append({"id": f"s{k:02d}", "image": name, "clip": clip, "frame": fr, "p7_frame": near["f"],
                     "p7": dict(Counter(VEH[t[1]] for t in dets)),
                     "p7_boxes": [[t[1], round(t[2], 2)] + [round(v) for v in t[3:7]] for t in dets],
                     "p0": feats, "p0_crosswalk": feats["xwalk"] >= 0.02,
                     "p0_cross_street": feats["open_r"] >= 0.5 and feats["open_l"] >= 0.5})
    json.dump(meta, open(os.path.join(SAMPLE_DIR, "meta.json"), "w"), indent=1)
    print(len(meta), "frames ->", SAMPLE_DIR)


def score_sample():
    meta = {m["id"]: m for m in json.load(open(os.path.join(SAMPLE_DIR, "meta.json")))}
    lab = json.load(open(LABELS, encoding="utf-8"))["frames"]
    out = {}
    for cls in ("motorbike", "car"):
        g = [lab[k][cls] for k in lab]
        p = [meta[k]["p7"].get(cls, 0) for k in lab]
        out[f"p7_{cls}"] = {"gold_total": sum(g), "pred_total": sum(p),
                            "count_recall": round(sum(min(a, b) for a, b in zip(g, p)) / max(1, sum(g)), 3),
                            "count_precision": round(sum(min(a, b) for a, b in zip(g, p)) / max(1, sum(p)), 3),
                            "mae": round(sum(abs(a - b) for a, b in zip(g, p)) / len(g), 2)}
    for key, field in (("crosswalk", "p0_crosswalk"), ("cross_street", "p0_cross_street")):
        pairs = [(bool(lab[k][key]), bool(meta[k][field])) for k in lab]
        tp = sum(a and b for a, b in pairs); fp = sum(b and not a for a, b in pairs)
        fn = sum(a and not b for a, b in pairs); tn = sum(not a and not b for a, b in pairs)
        out[f"p0_{key}"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
                            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                            "recall": round(tp / (tp + fn), 3) if tp + fn else None}
    # the rules the pipeline actually uses (P4 loose candidates): side opening on EITHER side, and crosswalk OR side
    for key, rule in (("side_open_any", lambda p: p["open_r"] >= 0.5 or p["open_l"] >= 0.5),
                      ("p4_candidate", lambda p: p["xwalk"] >= 0.02 or p["open_r"] >= 0.5 or p["open_l"] >= 0.5)):
        pairs = [(bool(lab[k]["cross_street"]), bool(rule(meta[k]["p0"]))) for k in lab]
        tp = sum(a and b for a, b in pairs); fp = sum(b and not a for a, b in pairs); fn = sum(a and not b for a, b in pairs)
        out[f"p0_{key}_vs_junction"] = {"tp": tp, "fp": fp, "fn": fn,
                                        "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                                        "recall": round(tp / (tp + fn), 3) if tp + fn else None}
    out["note"] = ("sample stratified 50/50 on P0's crosswalk flag, so P0 precision / recall are on the stratified "
                   "sample, not the population; counts by one annotator (the agent), clearly visible vehicles only")
    json.dump(out, open(os.path.join(OUT, "sample_scores.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["p7_merge", "sample", "score_sample"])
    a = ap.parse_args()
    {"p7_merge": p7_merge, "sample": sample, "score_sample": score_sample}[a.cmd]()
