"""Check a Regulatory IR against the ontology and its evidence packet.

Checks (each failure is one Issue; `ok` means no error-level issue):
    unknown_sign            semantic.sign is not a main code in the ontology
    supplement_not_allowed  a condition/scope field comes from a supplement the sign does not allow
    unknown_event           termination.event is not a timeline id, "open" or "unknown"
    event_type_mismatch     termination.type differs from the chosen event's type
    end_type_not_allowed    the chosen event's type is not in ends_at(sign)  (ASP re-checks this)
    unknown_evidence        an evidence id is not in the packet (warning)

The validator does not decide the zone; it only rejects IRs ASP cannot use.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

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


def validate(ir: RegulatoryIR, packet: EvidencePacket, onto: Ontology) -> ValidationResult:
    res = ValidationResult()
    sign = ir.sign
    if sign not in onto.main_codes():
        res.issues.append(Issue("unknown_sign", f"{sign!r} is not a main sign in the ontology"))

    if packet.sign_group and sign in onto.entries:
        allowed = set(onto.supplements_allowed(sign))
        for s in packet.sign_group.get("supplements", []):
            code = s.get("code")
            if code and code not in allowed and s.get("id") in ir.evidence:
                res.issues.append(Issue("supplement_not_allowed", f"{code} cannot modify {sign}"))

    ev_id = ir.end_event
    timeline = {e["id"]: e for e in packet.timeline}
    if ev_id not in TERMINATION_SPECIAL:
        if ev_id not in timeline:
            res.issues.append(Issue("unknown_event", f"termination.event {ev_id!r} not in the packet timeline"))
        else:
            etype = timeline[ev_id]["type"]
            ttype = ir.termination.get("type")
            if ttype and ttype != etype:
                res.issues.append(Issue("event_type_mismatch", f"termination.type {ttype!r} but {ev_id} is {etype!r}"))
            if sign in onto.entries and etype not in onto.ends_at(sign) and etype != "video_end":
                res.issues.append(Issue("end_type_not_allowed", f"{sign} does not end at {etype!r}"))

    known = set(packet.ids())
    for eid in ir.evidence:
        if eid not in known:
            res.issues.append(Issue("unknown_evidence", f"evidence id {eid!r} not in packet", level="warning"))
    return res
