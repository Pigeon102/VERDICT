"""P4: intersection events from semantic segmentation with a small learned classifier (experiments/verdict/PLAN.md §4).

Labels come from the zone labels, so they are trustworthy without extra annotation:
  positive  segmentation frames within +-POS_S of a labelled zone end whose reason is an intersection
  negative  frames strictly inside a labelled zone, more than NEG_MARGIN_S after the pass point and before the end:
            by definition the zone ends at the FIRST intersection after the pass, so there is none in between
  unused    every other frame (unlabelled: may or may not hold an intersection)
Features per segmentation frame (every 10th video frame, 0.4 s): crosswalk share ahead, drivable share in left / right
edge strips at three heights, curb / sidewalk share at the edges, road width per band, traffic-light pixels; context =
the same features at -4..+4 neighbouring frames. Classifier: gradient boosting (sklearn), fit on TRAIN clips only.
Events: local maxima of the probability above a threshold chosen on VAL (end-time criterion of the plan), merged
within MERGE_S. Reported: the end error of "first event after the pass" on val and test (same as
scripts/sv_junctions.py, so the heuristic and the learned detector are compared on the same footing).

    python experiments/verdict/perception_junction.py   # -> results/verdict/perception/junction.json + events
"""
from __future__ import annotations

import json
import os
import statistics
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import yaml  # noqa: E402

import sv_bench as B  # noqa: E402
import sv_junctions as J  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402

POS_S, NEG_MARGIN_S, MERGE_S, CTX = 1.2, 3.0, 6.0, 4
DRIV = (13, 14, 8, 23, 24, 10, 7)
CURB = (2, 15, 9)            # curb, sidewalk, curb cut


def frame_features(sem):
    n, h, w = sem.shape
    f = []
    near = sem[:, int(0.62 * h):int(0.80 * h), int(0.2 * w):int(0.8 * w)]
    f.append(np.isin(near, (8, 23)).mean(axis=(1, 2)))
    for y0, y1 in ((0.45, 0.52), (0.52, 0.60), (0.60, 0.70)):
        band = sem[:, int(y0 * h):int(y1 * h)]
        for x0, x1 in ((0, 0.12), (0.88, 1.0)):
            strip = band[:, :, int(x0 * w):int(x1 * w)]
            f.append(np.isin(strip, DRIV).mean(axis=(1, 2)))
            f.append(np.isin(strip, CURB).mean(axis=(1, 2)))
        f.append(np.isin(band, DRIV).mean(axis=(1, 2)))          # road width proxy
    f.append((sem[:, :int(0.5 * h)] == 48).mean(axis=(1, 2)))     # traffic light
    f.append((sem[:, :int(0.5 * h)] == 46).mean(axis=(1, 2)))     # sign frames / gantries
    return np.stack(f, axis=1)


def with_context(F):
    n = len(F)
    cols = [F[np.clip(np.arange(n) + d, 0, n - 1)] for d in range(-CTX, CTX + 1)]
    return np.concatenate(cols + [F - cols[0], cols[-1] - F], axis=1)


def load():
    _, (idx, _) = B._index()
    data = {}
    for clip in idx:
        p = os.path.join(J.SEG, clip + ".npz")
        if os.path.exists(p):
            z = np.load(p)
            data[clip] = (z["frames"], with_context(frame_features(z["sem"])),
                          np.array([sv.chain_time(idx, clip, f) for f in z["frames"]]))
    return idx, data


def labelled(data, zone_golds, split_clips):
    X, y = [], []
    for clip in split_clips:
        if clip not in data:
            continue
        _, F, T = data[clip]
        lab = np.full(len(T), -1)
        for g in zone_golds:
            t0, t1 = g["zone"]
            if t1 is None:
                continue
            m_neg = (T > t0 + NEG_MARGIN_S) & (T < t1 - POS_S - 0.5)
            lab[m_neg & (lab == -1)] = 0
            if g.get("end_reason") == "intersection":
                lab[np.abs(T - t1) <= POS_S] = 1
        keep = lab >= 0
        X.append(F[keep]); y.append(lab[keep])
    return np.concatenate(X), np.concatenate(y)


def events(data, clf, clips, idx, thr):
    out = []
    for clip in clips:
        if clip not in data:
            continue
        fr, F, T = data[clip]
        p = clf.predict_proba(F)[:, 1]
        for i in range(len(p)):
            if p[i] >= thr and p[i] == p[max(0, i - 3):i + 4].max():
                out.append({"clip": clip, "chain": idx[clip].chain, "frame": int(fr[i]), "t": float(T[i]),
                            "p": round(float(p[i]), 3)})
    out.sort(key=lambda e: (e["chain"], e["t"]))
    merged = []
    for e in out:
        if merged and merged[-1]["chain"] == e["chain"] and e["t"] - merged[-1]["t"] <= MERGE_S:
            if e["p"] > merged[-1]["p"]:
                merged[-1] = e
            continue
        merged.append(e)
    return merged


def end_eval(evs, golds, tol=3.0):
    by = {}
    for e in evs:
        by.setdefault(e["chain"], []).append(e["t"])
    n = len(golds); ok = early = 0; errs = []
    for g in golds:
        t0, t1 = g["zone"]
        nxt = [t for t in by.get(g["clip_id"], []) if t > t0 + 1.0]
        if nxt and t1 is not None:
            d = min(nxt) - t1; errs.append(abs(d)); ok += abs(d) <= tol; early += d < -tol
    return {"n": n, "within_tol": round(ok / n, 4) if n else None, "early": round(early / n, 4) if n else None,
            "median_abs_err_s": round(statistics.median(errs), 2) if errs else None}


def main():
    from sklearn.ensemble import HistGradientBoostingClassifier
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    zone, _, _, idx_ = B.golds()
    idx, data = load()
    clip_of = lambda g: g["key"].split("|")[0]
    gz = {s: [g for g in zone if clip_of(g) in set(splits[s])] for s in splits}
    X, y = labelled(data, gz["train"], splits["train"])
    clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                         class_weight="balanced", random_state=0).fit(X, y)
    res = {"train_frames": int(len(y)), "train_pos": int(y.sum())}
    grid = {}
    for thr in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        grid[thr] = end_eval(events(data, clf, splits["val"], idx, thr), gz["val"])
    best = max(grid, key=lambda t: (grid[t]["within_tol"] - grid[t]["early"], t))
    res["val_grid"] = grid
    res["threshold_chosen_on_val"] = best
    allc = [c for s in ("train", "val", "test") for c in splits[s]]
    evs = events(data, clf, allc, idx, best)
    for s in ("train", "val", "test"):
        res[s] = end_eval([e for e in evs if e["clip"] in set(splits[s])], gz[s])
    # heuristic of scripts/sv_junctions.py on the same splits, for comparison
    heur = json.load(open(os.path.join(B.OUT, "junction_events.json")))
    res["heuristic"] = {s: end_eval([e for e in heur if e["clip"] in set(splits[s])], gz[s]) for s in ("val", "test")}
    os.makedirs("results/verdict/perception", exist_ok=True)
    json.dump(evs, open("results/verdict/perception/junction_events_learned.json", "w"), indent=0)
    json.dump(res, open("results/verdict/perception/junction.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "val_grid"}, indent=1))


if __name__ == "__main__":
    main()
