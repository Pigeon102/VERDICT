"""Check a Regulatory IR against the ontology and its evidence packet.

The validator does not decide the zone (ASP does); it rejects IRs that ASP cannot use correctly
(level "error") and flags likely hallucinations or disagreements with perception (level "warning").
`ok` means no error-level issue.

errors
    unknown_sign              semantic.sign is not a main code in the ontology
    sign_has_no_zone          semantic.sign is an end sign / marker (DP.13x, R.421): it creates no regulation
    supplement_not_allowed    the IR cites a supplementary sign the main sign does not allow
    unknown_event             termination.event is not a timeline id, "open", "unknown" or "length"
    event_type_mismatch       termination.type differs from the chosen event's type
    end_type_not_allowed      the chosen event's type is not in ends_at(sign) (ASP re-checks this);
                              covers road_entry signs (Điều 26.3) and minor_access junctions (Điều 26.9)
    length_not_allowed        termination.event = "length" but the sign takes no S.501 (Điều 26.5, F.1)
warnings
    unknown_evidence          an evidence id is not in the packet
    sign_not_in_candidates    semantic.sign is not among the detector top-k codes (I2+ packets)
    param_mismatch            semantic.param disagrees with the parameter read from the detector class
    condition_without_s508    a time condition but no S.508 plate in the sign group (Điều 23)
    offset_without_s502       start.offset_m > 0 but no S.502 plate in the sign group (Điều 26.1)
    length_without_s501       termination.event = "length" but no S.501 plate in the sign group
    length_mismatch           extent.length_m differs from the distance read on the S.501 plate

The supplement-based warnings are only raised when the packet shows typed supplements (I2+) and no
supplement with an unread code, because an unread plate may be exactly the missing S.5xx.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from verdict.ontology.loader import Ontology
from verdict.schemas.ir import TERMINATION_SPECIAL, RegulatoryIR
from verdict.schemas.packet import EvidencePacket


@dataclass
class Issue:
    code: str
    message: str
    level: str = "error"    # error | warning


@dataclass
class ValidationResult:
    issues: List[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def codes(self) -> List[str]:
        return [i.code for i in self.issues]


def _supplement_codes(packet: EvidencePacket, onto: Ontology) -> Optional[Set[str]]:
    """Known supplement codes in the sign group, or None when that cannot be told
    (no typed info, or a plate whose code is not a known supplement, e.g. 'supplement_candidate')."""
    if not packet.sign_group or "codes" not in packet.sign_group.get("main", {}):
        return None
    codes = set()
    for s in packet.sign_group.get("supplements", []):
        c = s.get("code")
        if c not in onto.supplement_codes():
            return None
        codes.add(c)
    return codes


def _has_time_condition(cond: Dict[str, Any]) -> bool:
    return any(k in cond for k in ("time", "from", "to", "time_window", "ranges", "weekdays", "days",
                                   "day_parity", "min_duration_min"))


def validate(ir: RegulatoryIR, packet: EvidencePacket, onto: Ontology) -> ValidationResult:
    res = ValidationResult()
    add = res.issues.append
    sign = ir.sign
    known_sign = sign in onto.main_codes()
    if not known_sign:
        add(Issue("unknown_sign", f"{sign!r} is not a main sign in the ontology"))
    elif onto.extent_kind(sign) == "marker":
        add(Issue("sign_has_no_zone", f"{sign} is an end sign / marker; it ends other regulations, it is not one"))

    # supplements cited as evidence must be allowed; plates with an unread code are not judged
    if packet.sign_group and known_sign:
        allowed = set(onto.supplements_allowed(sign))
        for s in packet.sign_group.get("supplements", []):
            code = s.get("code")
            if code in onto.supplement_codes() and code not in allowed and s.get("id") in ir.evidence:
                add(Issue("supplement_not_allowed", f"{code} cannot modify {sign}"))

    # termination
    ev_id = ir.end_event
    timeline = {e["id"]: e for e in packet.timeline}
    if ev_id == "length":
        if known_sign and "S.501" not in onto.supplements_allowed(sign):
            add(Issue("length_not_allowed", f"{sign} takes no S.501 length ({onto.extent_kind(sign)})"))
    elif ev_id not in TERMINATION_SPECIAL:
        if ev_id not in timeline:
            add(Issue("unknown_event", f"termination.event {ev_id!r} not in the packet timeline"))
        else:
            etype = timeline[ev_id]["type"]
            ttype = ir.termination.get("type")
            if ttype and ttype != etype:
                add(Issue("event_type_mismatch", f"termination.type {ttype!r} but {ev_id} is {etype!r}"))
            if known_sign and etype not in onto.ends_at(sign) and etype != "video_end":
                why = {"road_entry": " (road_entry: no scope, no end sign, Điều 26.3)"}.get(onto.extent_kind(sign), "")
                if etype == "minor_access":
                    why = " (junction with an alley / driveway does not end a prohibition, Điều 26.9)"
                add(Issue("end_type_not_allowed", f"{sign} does not end at {etype!r}{why}"))

    # evidence ids
    known = set(packet.ids())
    for eid in ir.evidence:
        if eid not in known:
            add(Issue("unknown_evidence", f"evidence id {eid!r} not in packet", level="warning"))

    # disagreement with perception
    main = (packet.sign_group or {}).get("main", {})
    cand = [c.get("code") for c in main.get("codes", [])]
    if cand and known_sign and sign not in cand:
        add(Issue("sign_not_in_candidates", f"{sign} is not among the detector candidates {cand}", level="warning"))
    det_params, ir_params = main.get("params") or {}, ir.semantic.get("param") or {}
    for k, v in ir_params.items():
        if k in det_params and det_params[k] != v:
            add(Issue("param_mismatch", f"semantic.param.{k}={v} but the detector class says {det_params[k]}",
                      level="warning"))

    ir_len = (ir.extent or {}).get("length_m")
    s501 = [s.get("value") or {} for s in (packet.sign_group or {}).get("supplements", []) if s.get("code") == "S.501"]
    readings = [v.get("distance_m") for v in s501 if v.get("distance_m") is not None]
    if ir_len is not None and readings and all(abs(float(ir_len) - r) > 1e-6 for r in readings):
        add(Issue("length_mismatch", f"extent.length_m={ir_len} but S.501 reads {readings}", level="warning"))

    # fields that need a supplementary sign
    supp = _supplement_codes(packet, onto)
    if supp is not None:
        if _has_time_condition(ir.condition or {}) and "S.508" not in supp:
            add(Issue("condition_without_s508", "time condition but no S.508 plate in the sign group", level="warning"))
        if float((ir.start or {}).get("offset_m") or 0) > 0 and "S.502" not in supp:
            add(Issue("offset_without_s502", "start.offset_m > 0 but no S.502 plate in the sign group", level="warning"))
        if ev_id == "length" and "S.501" not in supp:
            add(Issue("length_without_s501", "termination 'length' but no S.501 plate in the sign group",
                      level="warning"))
    return res
