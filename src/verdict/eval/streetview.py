"""Streetview drive: chain time axis, labels -> gold rows for zone scoring (configs/datasets/streetview.yaml).

The drive is cut into 3-minute clips recorded back to back. Zones may cross clip boundaries, so everything is
scored on the time axis of a chain: t = (durations of the earlier clips of the chain) + frame / fps(clip).
The axis is in seconds; `zone_match` works on any 1-D axis, so its gate is given in seconds here.

Gold rows (one per labelled regulation):
    zone gold      a segment sign (P.130, P.131a, P.127, ...) that applies to the ego road: zone = [pass_t, end_t),
                   end_t None when the zone is still active at the chain end (open or censored at a garage)
    no-zone gold   a road-entry sign (P.102: no zone, Art. 26.3) or a sign that does not apply to the ego road;
                   a predicted zone matched to it is a false zone
    unsure         applies_to_ego_road == "unsure": excluded from scoring, reported as a count
"""
from __future__ import annotations

import glob
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

import yaml

CENSORED = ("censored_garage", "open_chain_end", "open")


@dataclass(frozen=True)
class ClipPos:
    chain: str
    order: int
    fps: float
    n_frames: int
    t0: float           # seconds from the start of the chain

    @property
    def duration(self) -> float:
        return self.n_frames / self.fps


def load_config(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def probe_videos(cfg: Mapping[str, Any], root: str = ".") -> Dict[str, Tuple[float, int]]:
    """clip -> (fps, n_frames) read from the video container (needs OpenCV)."""
    import cv2
    meta = {}
    for d in cfg["video_dirs"]:
        for p in glob.glob(os.path.join(root, d, "MOVI*.mp4")):
            cap = cv2.VideoCapture(p)
            meta[os.path.basename(p)[:-4]] = (float(cap.get(cv2.CAP_PROP_FPS)), int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
            cap.release()
    return meta


def build_index(cfg: Mapping[str, Any], meta: Mapping[str, Tuple[float, int]]) -> Tuple[Dict[str, ClipPos], Dict[str, float]]:
    """clip -> position on its chain, and chain -> total duration. Every listed clip must have metadata."""
    index: Dict[str, ClipPos] = {}
    chain_len: Dict[str, float] = {}
    for chain, clips in cfg["chains"].items():
        t = 0.0
        for i, c in enumerate(clips):
            if c not in meta:
                raise KeyError(f"no video for {c} (chain {chain})")
            fps, n = meta[c]
            index[c] = ClipPos(chain, i, fps, n, t)
            t += n / fps
        chain_len[chain] = t
    return index, chain_len


def chain_time(index: Mapping[str, ClipPos], clip: str, frame: Optional[float]) -> Optional[float]:
    if frame is None:
        return None
    p = index[clip]
    return p.t0 + float(frame) / p.fps


def _value(x: Any) -> Any:
    return x.get("value", x.get("applies_to_ego_road")) if isinstance(x, dict) else x


def load_labels(label_dir: str, index: Mapping[str, ClipPos], zone_kind: Mapping[str, str],
                pattern: str = "MOVI*.json") -> List[Dict[str, Any]]:
    """Regulations from verdict-annotations/2 files (v2 or the v3 proposal fields), on the chain time axis.

    zone_kind: sign code -> ontology extent kind ("segment", "road_entry", ...)."""
    out = []
    for f in sorted(glob.glob(os.path.join(label_dir, pattern))):
        clip = os.path.basename(f)[:-5]
        if clip not in index:
            continue
        with open(f, encoding="utf-8") as fh:
            ann = json.load(fh)
        for r in ann.get("regulations", []):
            end = r.get("end") or {}
            reason = end.get("reason") or r.get("end_reason")
            if end.get("clip") and end.get("frame") is not None and reason not in CENSORED:
                end_t = chain_time(index, end["clip"], end["frame"])
            elif r.get("frame_end") is not None and reason not in CENSORED:
                end_t = chain_time(index, clip, r["frame_end"])
            else:
                end_t = None
            out.append({
                "key": f"{clip}|{r['id']}", "clip": clip, "rid": r["id"], "sign": r["sign"],
                "chain": index[clip].chain,
                "sign_t": chain_time(index, clip, r.get("sign_frame")),
                "pass_t": chain_time(index, clip, r["sign_frame"] if r.get("frame_start") is None
                                     else r["frame_start"]),
                "end_t": end_t, "end_reason": reason if end_t is not None else (reason or "open"),
                "applies": _value(r.get("applies_to_ego_road")),
                "zone_kind": zone_kind.get(r["sign"], "unknown"),
                "source": r.get("label_source") or ann.get("annotator") or "",
                "decision": (r.get("review") or {}).get("decision", "keep"),
                "decision_reason": (r.get("review") or {}).get("reason", ""),
            })
    return out


def gold_rows(labels: Iterable[Dict[str, Any]], chain_len: Mapping[str, float]
              ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """-> (zone golds in zone_match format, no-zone golds, unsure). Rows a review merged or excluded are dropped
    (see `excluded`)."""
    zone, nozone, unsure = [], [], []
    for r in labels:
        if r.get("decision", "keep") != "keep":
            continue
        base = {"clip_id": r["chain"], "sign": r["sign"], "start_s": r["pass_t"], "key": r["key"]}
        if r["zone_kind"] != "segment":
            nozone.append({**base, "why": r["zone_kind"]})
        elif r["applies"] == "no":
            nozone.append({**base, "why": "not_ego_road"})
        elif r["applies"] == "unsure":
            unsure.append(base)
        else:
            zone.append({**base, "zone": [r["pass_t"], r["end_t"]], "clip_end": chain_len[r["chain"]],
                         "end_reason": r["end_reason"]})
    return zone, nozone, unsure


def excluded(labels: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Rows a review merged into another row or excluded from scope, with the reason."""
    return [{"key": r["key"], "decision": r["decision"], "reason": r["decision_reason"]}
            for r in labels if r.get("decision", "keep") != "keep"]


def false_zones(nozone: Iterable[Dict[str, Any]], preds: Iterable[Dict[str, Any]], gate_s: float = 5.0
                ) -> Dict[str, Any]:
    """No-zone golds for which some prediction built a zone (same chain and code, start within gate_s)."""
    nozone = list(nozone)
    hit = []
    zoned = [p for p in preds if p.get("zone") and not p.get("abstain")]
    for g in nozone:
        if any(p["clip_id"] == g["clip_id"] and p.get("sign") == g["sign"] and p.get("start_s") is not None
               and abs(p["start_s"] - g["start_s"]) <= gate_s for p in zoned):
            hit.append(g["key"])
    by_why: Dict[str, List[int]] = {}
    for g in nozone:
        by_why.setdefault(g["why"], [0, 0])
        by_why[g["why"]][1] += 1
        by_why[g["why"]][0] += g["key"] in hit
    return {"n": len(nozone), "false_zones": len(hit),
            "rate": round(len(hit) / len(nozone), 4) if nozone else None,
            "by_reason": {k: {"false_zones": v[0], "n": v[1]} for k, v in by_why.items()}, "keys": hit}
