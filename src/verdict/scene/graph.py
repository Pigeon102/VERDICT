"""Build the Scene Observation Graph of one clip.

Nodes:  S<track>  main sign     (codes top-k merged per code, detector_class, params, s, crops)
        SUB<track> supplement   (code, OCR lines + parsed value)
        E<n>      event         (type, s, conf)
Edges:  S --has_subsign--> SUB
        S --before--> E  when the event lies after the sign on the s axis

Node ids are the evidence ids the Regulatory IR cites.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from verdict.schemas.io import EgoState, Event, OcrResult, SignGroup, Track
from verdict.schemas.packet import SceneObservationGraph
from verdict.geometry.sign_position import sign_s


def merge_codes(cls_topk: List[Tuple[str, float]], class_map: Dict[str, str]) -> List[Tuple[str, float]]:
    """Detector top-k classes -> QCVN codes; classes that share a code (e.g. two speed-limit values,
    both P.127) are merged by summing their scores, keeping the order of first appearance."""
    out: Dict[str, float] = {}
    for c, p in cls_topk:
        code = class_map.get(c, c)
        out[code] = out.get(code, 0.0) + p
    return sorted(out.items(), key=lambda x: -x[1])


def build(tracks: List[Track], groups: List[SignGroup], ocr: List[OcrResult], events: List[Event],
          states: List[EgoState], class_map: Dict[str, str],
          class_params: Optional[Dict[str, Dict[str, Any]]] = None) -> SceneObservationGraph:
    """class_params: detector class -> sign parameters (ontology params_by_class), e.g. speed_kmh."""
    g = SceneObservationGraph()
    by_id = {t.track_id: t for t in tracks}
    ocr_by_track = {o.track_id: o for o in ocr}

    for grp in groups:
        main = by_id[grp.main_track]
        s = sign_s(main, states).s if states else None
        sid = f"S{main.track_id}"
        g.add_node(sid, "sign", group_id=grp.group_id, s=s, crops=main.best_crops,
                   codes=merge_codes(main.cls_topk, class_map), detector_class=main.top_class,
                   params=dict((class_params or {}).get(main.top_class, {})))
        for tid in grp.supp_tracks:
            sub = by_id[tid]
            o = ocr_by_track.get(tid)
            g.add_node(f"SUB{tid}", "supplement", code=o.supp_code if o else class_map.get(sub.top_class),
                       lines=o.lines if o else [], parsed=o.parsed if o else {"status": "unknown"},
                       crops=sub.best_crops)
            g.add_edge(sid, "has_subsign", f"SUB{tid}")

    for e in events:
        g.add_node(e.event_id, "event", type=e.type, s=e.s, conf=e.conf, crop=e.crop, attrs=e.attrs)

    for sid, sign in g.of_kind("sign").items():
        for eid, ev in g.of_kind("event").items():
            # video_end always follows the sign, even when the sign is visible until the last frame
            after = ev["type"] == "video_end" or (sign["s"] is not None and ev["s"] is not None and ev["s"] > sign["s"])
            if after:
                g.add_edge(sid, "before", eid)
    return g
