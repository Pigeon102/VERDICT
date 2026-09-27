"""Build the evidence packet for one regulation candidate (X3 ablation I0-I4).

    I0         raw frames only                              (MLLM end-to-end)
    I1   + crops of the main sign and its supplements        (images, no text)
    I2   + detector top-k codes + normalised OCR             (MapDR-level information)
    I3   + s_sign + timeline of candidate events on the s axis
    I4   + QCVN subgraph (extent kind + rule, ends_at, supplements, event glossary),
           timeline filtered by ends_at, constrained output
    I4-oracle  same as I4, but the graph is built from gold labels (D8)

The builder does not know whether its graph came from models or gold labels;
the oracle variant differs only in the input graph.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from verdict.ontology.loader import Ontology
from verdict.ontology.query import event_glossary, subgraph
from verdict.schemas.packet import VARIANTS, EvidencePacket, SceneObservationGraph

LEVEL = {"I0": 0, "I1": 1, "I2": 2, "I3": 3, "I4": 4, "I4-oracle": 4}


def _sign_group(g: SceneObservationGraph, sid: str, typed: bool, top_k: int) -> Dict[str, Any]:
    sign = g.nodes[sid]
    main: Dict[str, Any] = {"id": sid, "crops": sign.get("crops", [])}
    if typed:
        main["codes"] = [{"code": c, "p": round(p, 3)} for c, p in sign.get("codes", [])[:top_k]]
        if sign.get("params"):
            main["params"] = dict(sign["params"])       # e.g. {"speed_kmh": 50} read from the detector class
    supps = []
    for sub_id in g.neighbours(sid, "has_subsign"):
        sub = g.nodes[sub_id]
        item: Dict[str, Any] = {"id": sub_id, "crops": sub.get("crops", [])}
        if typed:
            item.update(code=sub.get("code"), text=sub.get("lines", []), value=sub.get("parsed"))
        supps.append(item)
    return {"main": main, "supplements": supps}


def _timeline(g: SceneObservationGraph, sid: str, allowed: Optional[Set[str]], max_events: int) -> List[Dict[str, Any]]:
    out = []
    for eid in g.neighbours(sid, "before"):
        ev = g.nodes[eid]
        if allowed is not None and ev["type"] not in allowed:
            continue
        out.append({"id": eid, "type": ev["type"], "s": ev["s"], "conf": round(ev["conf"], 3), "crop": ev.get("crop")})
    out.sort(key=lambda e: e["s"])
    # keep video_end even when truncating: it is the only marker of where the clip (and an open zone) ends
    ends = [e for e in out if e["type"] == "video_end"]
    rest = [e for e in out if e["type"] != "video_end"]
    return rest[: max(0, max_events - len(ends))] + ends


def build(g: SceneObservationGraph, sid: str, onto: Ontology, variant: str = "I4",
          frames: Optional[List[str]] = None, max_events: int = 5, detector_top_k: int = 3) -> EvidencePacket:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}, expected one of {VARIANTS}")
    lvl = LEVEL[variant]
    p = EvidencePacket(candidate_id=sid, variant=variant)
    if lvl == 0:
        p.frames = list(frames or [])
        return p
    p.sign_group = _sign_group(g, sid, typed=lvl >= 2, top_k=detector_top_k)
    if lvl >= 3:
        p.s_sign = g.nodes[sid].get("s")
        codes = [c for c, _ in g.nodes[sid].get("codes", [])[:detector_top_k]]
        allowed: Optional[Set[str]] = None
        if lvl >= 4:
            allowed = {t for c in codes for t in onto.ends_at(c)} | {"video_end"}
            signs = subgraph(onto, codes)
            p.ontology = {"signs": signs, "event_types": event_glossary(onto, signs)}
            p.constrained_output = True
        p.timeline = _timeline(g, sid, allowed, max_events)
    return p
