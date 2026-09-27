"""Relevant QCVN subgraph for an evidence packet.

The MLLM never receives the whole ontology; only the entries for the sign
codes the detector proposed (top-k), plus the supplements those codes allow.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable

from verdict.ontology.loader import Ontology


def subgraph(onto: Ontology, codes: Iterable[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for code in codes:
        e = onto.entries.get(code)
        if not e or e["kind"] != "main":
            continue
        out[code] = {
            "name": e["name"],
            "norm": e["norm"],
            "ends_at": onto.ends_at(code),
            "supplements_allowed": {
                s: {"name": onto.entries[s]["name"], "modifies": onto.entries[s]["modifies"]}
                for s in onto.supplements_allowed(code)
            },
        }
    return out
