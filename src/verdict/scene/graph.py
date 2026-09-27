"""Build the Scene Observation Graph of one clip.

Nodes:  S<track>  main sign     (codes top-k, s, crops)
        SUB<track> supplement   (code, OCR lines + parsed value)
        E<n>      event         (type, s, conf)
Edges:  S --has_subsign--> SUB
        S --before--> E  when the event lies after the sign on the s axis

Node ids are the evidence ids the Regulatory IR cites.
"""
from __future__ import annotations

from typing import Dict, List

from verdict.schemas.io import EgoState, Event, OcrResult, SignGroup, Track
from verdict.schemas.packet import SceneObservationGraph
from verdict.geometry.sign_position import sign_s


def build(tracks: List[Track], groups: List[SignGroup], ocr: List[OcrResult], events: List[Event],
          states: List[EgoState], class_map: Dict[str, str]) -> SceneObservationGraph:
    g = SceneObservationGraph()
    by_id = {t.track_id: t for t in tracks}
    ocr_by_track = {o.track_id: o for o in ocr}

    for grp in groups:
        main = by_id[grp.main_track]
        s = sign_s(main, states).s if states else None
        sid = f"S{main.track_id}"
        g.add_node(sid, "sign", group_id=grp.group_id, s=s, crops=main.best_crops,
                   codes=[(class_map.get(c, c), p) for c, p in main.cls_topk])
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
