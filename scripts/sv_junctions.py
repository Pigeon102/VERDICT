"""Intersection events for the streetview drive from semantic segmentation (P8 in the plan).

Input: results/streetview/seg_out/out/seg/<clip>.npz (Mask2Former Swin-L Mapillary, every 10th frame, 320x180 class
maps; Kaggle kernel verdict-streetview-seg). Per processed frame a few features are measured in fixed image regions:
    xwalk   crosswalk pixels (Crosswalk - Plain, Lane Marking - Crosswalk) in the band just ahead of the hood
    open_r  share of the right edge strip at road level that is drivable (road / service lane / crosswalk) rather than
            curb, sidewalk, building, vegetation ... -> a side road opening on the right
    open_l  same on the left
    light   traffic-light pixels
An event is emitted when ego drives over a crosswalk band (last frame of a run of xwalk frames) or through a cross
street (middle of a run of frames open on both sides). Events closer than --merge_s are merged. Times are on the chain
axis. Thresholds were picked on chain1+2 (20 gold zones) and reported on chain3 (58).

    python scripts/sv_junctions.py events           # -> results/streetview/bench/junction_events.json
    python scripts/sv_junctions.py eval             # end error of "first event after the pass" against gold zone ends
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import sv_bench as B  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402

SEG = "results/streetview/seg_out/out/seg"
DRIVABLE = (13, 14, 8, 23, 24, 10, 7)          # road, service lane, crosswalks, lane marking, parking, bike lane
XWALK = (8, 23)
LIGHT = 48


def features(sem):
    """sem: (N, 180, 320) uint8 -> dict of (N,) arrays."""
    n, h, w = sem.shape
    near = sem[:, int(0.62 * h):int(0.80 * h), int(0.2 * w):int(0.8 * w)]          # band just above the hood
    xw = np.isin(near, XWALK).mean(axis=(1, 2))
    band = sem[:, int(0.50 * h):int(0.66 * h)]                                       # road level, beyond the hood
    right = band[:, :, int(0.90 * w):]
    left = band[:, :, :int(0.10 * w)]
    open_r = np.isin(right, DRIVABLE).mean(axis=(1, 2))
    open_l = np.isin(left, DRIVABLE).mean(axis=(1, 2))
    light = (sem[:, :int(0.5 * h)] == LIGHT).mean(axis=(1, 2))
    return {"xwalk": xw, "open_r": open_r, "open_l": open_l, "light": light}


def runs(mask):
    out, s = [], None
    for i, m in enumerate(mask):
        if m and s is None:
            s = i
        if not m and s is not None:
            out.append((s, i - 1)); s = None
    if s is not None:
        out.append((s, len(mask) - 1))
    return out


def clip_events(frames, f, a):
    ev = []
    for s, e in runs(f["xwalk"] >= a.xwalk):
        if e - s + 1 >= a.min_run:
            ev.append((int(frames[e]), "crosswalk"))
    # a cross street: drivable surface reaches both image edges at once. One-sided openings (parking bays, median gaps,
    # oncoming lanes) were too noisy: tuned on chain1+2, they ended 36-37% of zones early.
    for s, e in runs((f["open_r"] >= a.open) & (f["open_l"] >= a.open)):
        if e - s + 1 >= a.min_run:
            ev.append((int(frames[(s + e) // 2]), "cross_street"))
    return ev


def cmd_events(a):
    _, (idx, _) = B._index()
    out = []
    for clip, pos in sorted(idx.items(), key=lambda kv: (kv[1].chain, kv[1].order)):
        p = os.path.join(SEG, clip + ".npz")
        if not os.path.exists(p):
            continue
        z = np.load(p)
        for fr, kind in clip_events(z["frames"], features(z["sem"]), a):
            out.append({"clip": clip, "chain": pos.chain, "frame": fr, "kind": kind,
                        "t": sv.chain_time(idx, clip, fr)})
    out.sort(key=lambda e: (e["chain"], e["t"]))
    merged = []
    for e in out:
        m = merged[-1] if merged else None
        if m and m["chain"] == e["chain"] and e["t"] - m["t"] <= a.merge_s:
            m["kinds"] = sorted(set(m["kinds"]) | {e["kind"]})
            continue
        merged.append({**{k: e[k] for k in ("clip", "chain", "frame", "t")}, "kinds": [e["kind"]]})
    os.makedirs(B.OUT, exist_ok=True)
    json.dump(merged, open(os.path.join(B.OUT, "junction_events.json"), "w"), indent=0)
    dur = {}
    for clip, pos in idx.items():
        dur[pos.chain] = dur.get(pos.chain, 0) + pos.duration
    print(len(merged), "junction events;", f"{len(merged) / (sum(dur.values()) / 60):.2f} per minute")
    return merged


def evaluate(events, tol=3.0, after=1.0):
    zone, _, _, _ = B.golds()
    by = {}
    for e in events:
        by.setdefault(e["chain"], []).append(e["t"])
    errs, rows = [], []
    for g in zone:
        t0, t1 = g["zone"]
        nxt = [t for t in by.get(g["clip_id"], []) if t > t0 + after]
        pred = min(nxt) if nxt else None
        err = None if pred is None else pred - t1
        rows.append({"key": g["key"], "gold_end": t1, "pred_end": pred, "err": err, "zone_len": t1 - t0})
        if err is not None:
            errs.append(err)
    n = len(rows)
    res = {"n": n, "within_tol": sum(r["err"] is not None and abs(r["err"]) <= tol for r in rows) / n,
           "premature": sum(r["err"] is not None and r["err"] < -tol for r in rows) / n,
           "late": sum(r["err"] is None or r["err"] > tol for r in rows) / n,
           "median_abs_err_s": statistics.median(abs(e) for e in errs) if errs else None}
    # event recall: any event within tol of each distinct gold end
    ends = {(g["clip_id"], round(g["zone"][1], 1)) for g in zone}
    res["end_recall"] = sum(any(abs(t - te) <= tol for t in by.get(c, [])) for c, te in ends) / len(ends)
    res["n_ends"] = len(ends)
    return res, rows


def cmd_eval(a):
    events = cmd_events(a)
    res, rows = evaluate(events, a.tol)
    json.dump(rows, open(os.path.join(B.OUT, "junction_eval_rows.json"), "w"), indent=0)
    print(json.dumps(res, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["events", "eval"])
    ap.add_argument("--xwalk", type=float, default=0.04)
    ap.add_argument("--open", type=float, default=0.7)
    ap.add_argument("--min_run", type=int, default=2)
    ap.add_argument("--merge_s", type=float, default=6.0)
    ap.add_argument("--tol", type=float, default=3.0)
    a = ap.parse_args()
    {"events": cmd_events, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    main()
