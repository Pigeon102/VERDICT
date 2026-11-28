"""Perception evidence for the streetview experiments (experiments/verdict/PLAN.md §4-§5).

Sign events: detector tracks (scripts/streetview_tracks_vs_labels.build_tracks) of the in-scope families, merged when
the same code is re-detected within 2 s, pass_t = last frame seen + PASS_OFFSET (P3, fit on train). The code of an
event is the classifier's majority vote over its crops when a classifier is given (P2), else the detector's code.
Junction candidates: the loose segmentation heuristic (P4 decision of 29/11: high recall, about 9 per minute).
Every item has an id; the VLM may only cite these ids.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import numpy as np

PASS_OFFSET = 36          # frames, experiments/verdict/perception_pass.py (fit on train)
SCOPE = ("P.102", "P.130", "P.131a", "P.127")
LOOSE = {"xwalk": 0.02, "open": 0.5, "merge_s": 3.0}


def sign_events(idx, clips, dets_dir, cmap, build_tracks, min_score=0.25) -> List[Dict[str, Any]]:
    out = []
    for clip in clips:
        f = os.path.join(dets_dir, clip + ".jsonl")
        if not os.path.exists(f):
            continue
        pos = idx[clip]
        tr = [t for t in build_tracks(f, cmap) if t["code"] in SCOPE and t["score"] >= min_score and t["n"] >= 2]
        tr.sort(key=lambda t: (t["code"], t["first"]))
        merged: List[Dict[str, Any]] = []
        for t in tr:
            m = merged[-1] if merged else None
            if m and m["code"] == t["code"] and (t["first"] - m["last"]) / pos.fps <= 2.0:
                m["last"] = max(m["last"], t["last"]); m["score"] = max(m["score"], t["score"])
                m["boxes"].update(t["boxes"])
            else:
                merged.append({"code": t["code"], "first": t["first"], "last": t["last"], "score": t["score"],
                               "boxes": dict(t["boxes"]), "votes": t["votes"]})
        for m in merged:
            out.append({"clip": clip, "chain": pos.chain, "detector_code": m["code"], "score": m["score"],
                        "first_f": m["first"], "last_f": m["last"], "boxes": m["boxes"],
                        "first_t": pos.t0 + m["first"] / pos.fps, "last_t": pos.t0 + m["last"] / pos.fps,
                        "pass_t": pos.t0 + (m["last"] + PASS_OFFSET) / pos.fps})
    out.sort(key=lambda e: (e["chain"], e["pass_t"]))
    for i, e in enumerate(out):
        e["id"] = f"S{i + 1}"
    return out


def junction_candidates(idx, clips, seg_dir, features, runs) -> List[Dict[str, Any]]:
    ev = []
    for clip in clips:
        p = os.path.join(seg_dir, clip + ".npz")
        if not os.path.exists(p):
            continue
        z = np.load(p)
        f, fr, pos = features(z["sem"]), z["frames"], idx[clip]
        for s, e in runs(f["xwalk"] >= LOOSE["xwalk"]):
            ev.append({"clip": clip, "chain": pos.chain, "frame": int(fr[e]), "cue": "crosswalk"})
        for s, e in runs((f["open_r"] >= LOOSE["open"]) | (f["open_l"] >= LOOSE["open"])):
            ev.append({"clip": clip, "chain": pos.chain, "frame": int(fr[(s + e) // 2]), "cue": "side_opening"})
    for e in ev:
        pos = idx[e["clip"]]
        e["t"] = pos.t0 + e["frame"] / pos.fps
    ev.sort(key=lambda e: (e["chain"], e["t"]))
    merged: List[Dict[str, Any]] = []
    for e in ev:
        if merged and merged[-1]["chain"] == e["chain"] and e["t"] - merged[-1]["t"] <= LOOSE["merge_s"]:
            merged[-1]["cues"] = sorted(set(merged[-1]["cues"]) | {e["cue"]})
            continue
        merged.append({**{k: e[k] for k in ("clip", "chain", "frame", "t")}, "cues": [e["cue"]]})
    for i, e in enumerate(merged):
        e["id"] = f"J{i + 1}"
    return merged


def candidates_after(junc: List[Dict[str, Any]], chain: str, t: float, horizon_s: float = 120.0,
                     max_n: int = 12) -> List[Dict[str, Any]]:
    return [j for j in junc if j["chain"] == chain and t + 1.0 < j["t"] <= t + horizon_s][:max_n]


def best_frames(boxes: Dict[str, List[float]], n: int = 2) -> List[int]:
    """Frames with the largest boxes (closest view)."""
    fs = sorted(boxes, key=lambda f: -(boxes[f][2] - boxes[f][0]) * (boxes[f][3] - boxes[f][1]))
    return sorted(int(f) for f in fs[:n])
