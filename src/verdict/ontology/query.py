"""Relevant QCVN subgraph for an evidence packet (variant I4).

The MLLM never receives the whole ontology; only the entries for the sign
codes the detector proposed (top-k), plus the supplements those codes allow
and a description of every end-event type they can end at. Descriptions come
from ontology/schema.yaml, so the prompt and the ontology report share one text.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable

from verdict.ontology.loader import Ontology


def sign_view(onto: Ontology, code: str) -> Dict[str, Any]:
    e = onto.entries[code]
    ext = e.get("extent") or {}
    view: Dict[str, Any] = {
        "name": e["name"],
        "norm": e["norm"],
        "extent": {"kind": onto.extent_kind(code), "rule": onto.extent_rule(code),
                   "ends_at": onto.ends_at(code)},
        "supplements_allowed": {
            s: {"name": onto.entries[s]["name"], "modifies": onto.entries[s]["modifies"],
                "value_type": onto.entries[s]["value"]["type"]}
            for s in onto.supplements_allowed(code)
        },
    }
    if ext.get("ends_at_other"):
        view["extent"]["ends_at_other"] = list(ext["ends_at_other"])
    if onto.family(code):
        view["family"] = onto.family(code)
    return view


def subgraph(onto: Ontology, codes: Iterable[str]) -> Dict[str, Any]:
    """{code: sign view} for the main-sign codes among `codes` (unknown codes are skipped)."""
    out: Dict[str, Any] = {}
    for code in codes:
        e = onto.entries.get(code)
        if not e or e["kind"] != "main" or code in out:
            continue
        out[code] = sign_view(onto, code)
    return out


def event_glossary(onto: Ontology, sub: Dict[str, Any]) -> Dict[str, str]:
    """Description of every end-event type used by the signs in `sub`, plus video_end."""
    types = {t for v in sub.values() for t in v["extent"]["ends_at"]} | {"video_end"}
    return {t: onto.event_description(t) for t in sorted(types)}
