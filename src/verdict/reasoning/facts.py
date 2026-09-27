"""Regulatory IR + evidence packet -> ASP facts for asp/zone.lp.

ASP works on integers: s is written as round(s x s_scale) (decimetres by
default), lengths the same way, and confidences as percent. Facts per regulation R:

    regulation(R). reg_sign(R,"P.130"). start_s(R,S0).      S0 includes the S.502 offset
    event(E,"intersection",S). event_conf(E,C).            one per timeline event
    extent_len(R,L).                                        IR extent.length_m (S.501), if given
    chosen_end(R,E) | chosen_open(R) | chosen_unknown(R) | chosen_length(R)

Choosing the `video_end` event is the same as "open" (the zone did not end
inside the clip). ends_at/2, extent_kind/2, supp_allowed/2 come from ontology/build/facts.lp.
"""
from __future__ import annotations

import re
from typing import List

from verdict.schemas.ir import RegulatoryIR
from verdict.schemas.packet import EvidencePacket


def atom(s: str) -> str:
    """Safe lower-case ASP constant from an id like 'E3' or 'S17'."""
    a = re.sub(r"[^0-9a-zA-Z_]", "_", s).lower()
    return a if a[:1].isalpha() else "x" + a


def q(s: str) -> str:
    return '"' + s.replace('"', '\\"') + '"'


def to_facts(ir: RegulatoryIR, packet: EvidencePacket, s_scale: int = 10) -> List[str]:
    r = atom(ir.regulation_id)
    s0 = packet.s_sign if packet.s_sign is not None else 0.0
    s0 += float(ir.start.get("offset_m", 0) or 0)
    facts = [f"regulation({r}).", f"reg_sign({r},{q(ir.sign)}).", f"start_s({r},{round(s0 * s_scale)})."]
    types = {}
    for e in packet.timeline:
        if e.get("s") is None:
            continue
        eid = atom(e["id"])
        types[e["id"]] = e["type"]
        facts.append(f"event({eid},{q(e['type'])},{round(e['s'] * s_scale)}).")
        facts.append(f"event_conf({eid},{round(e['conf'] * 100)}).")
    length = (ir.extent or {}).get("length_m")
    if length is not None:
        facts.append(f"extent_len({r},{round(float(length) * s_scale)}).")
    chosen = ir.end_event
    if chosen == "length":
        facts.append(f"chosen_length({r}).")
    elif chosen == "open" or types.get(chosen) == "video_end":
        facts.append(f"chosen_open({r}).")
    elif chosen == "unknown" or chosen not in types:
        facts.append(f"chosen_unknown({r}).")
    else:
        facts.append(f"chosen_end({r},{atom(chosen)}).")
    return facts
