"""Scene Observation Graph and the evidence packet given to the MLLM.

Scene Observation Graph: the video evidence as nodes (signs, supplementary
signs, events) and edges (has_subsign, before/after). Every node has an id so
that the Regulatory IR can point back to it.

Evidence packet: what the MLLM sees for ONE regulation candidate (one sign
group). Built by verdict.packet.builder; which blocks are present depends on
the ablation variant I0-I4 / I4-oracle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

VARIANTS = ("I0", "I1", "I2", "I3", "I4", "I4-oracle")


@dataclass
class SceneObservationGraph:
    nodes: Dict[str, Dict[str, Any]] = field(default_factory=dict)   # id -> attributes (incl. "kind")
    edges: List[Tuple[str, str, str]] = field(default_factory=list)  # (src_id, relation, dst_id)

    def add_node(self, node_id: str, kind: str, **attrs: Any) -> None:
        self.nodes[node_id] = {"kind": kind, **attrs}

    def add_edge(self, src: str, relation: str, dst: str) -> None:
        self.edges.append((src, relation, dst))

    def of_kind(self, kind: str) -> Dict[str, Dict[str, Any]]:
        return {k: v for k, v in self.nodes.items() if v.get("kind") == kind}

    def neighbours(self, node_id: str, relation: str) -> List[str]:
        return [d for s, r, d in self.edges if s == node_id and r == relation]


@dataclass
class EvidencePacket:
    """MLLM input for one regulation candidate. Fields left empty for lower variants."""
    candidate_id: str
    variant: str
    frames: List[str] = field(default_factory=list)                 # I0 only: sampled frame paths
    sign_group: Optional[Dict[str, Any]] = None                     # I1+: main + supplements (crops, OCR, top-k)
    s_sign: Optional[float] = None                                  # I3+
    timeline: List[Dict[str, Any]] = field(default_factory=list)    # I3+: events with id, type, s, conf, crop
    ontology: Dict[str, Any] = field(default_factory=dict)          # I4+: subgraph QCVN for candidate codes
    constrained_output: bool = False                                # I4+: decode with output_schema.json

    def ids(self) -> List[str]:
        """All evidence ids the IR may cite."""
        out: List[str] = []
        if self.sign_group:
            out.append(self.sign_group.get("main", {}).get("id", ""))
            out += [s.get("id", "") for s in self.sign_group.get("supplements", [])]
        out += [e["id"] for e in self.timeline]
        return [i for i in out if i]
