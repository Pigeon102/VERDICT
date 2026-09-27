"""Regulatory IR: the structured output of the MLLM parser.

The MLLM never writes ASP code. It fills this record; the ontology validator
checks it; verdict.reasoning turns it into ASP facts. `termination.event` is
mandatory (an event id from the packet, "open" or "unknown") so that the
MLLM's choice keeps provenance and can be checked by ASP.

Example:
    {
      "regulation_id": "R17",
      "semantic": {"sign": "P.123a", "type": "no_left_turn"},
      "scope": {"lane": ["unknown"], "vehicle": ["all"]},
      "condition": {"time": {"from": "07:00", "to": "09:00"}},
      "start": {"event": "S17", "offset_m": 0},
      "termination": {"type": "intersection", "event": "E1"},
      "evidence": ["S17", "SUB17", "E1"],
      "confidence": 0.91
    }
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

TERMINATION_SPECIAL = ("open", "unknown", "length")   # "length": ends after the S.501 length in extent.length_m
REQUIRED_KEYS = ("regulation_id", "semantic", "termination", "evidence")


class IRFormatError(ValueError):
    """Raised when MLLM output cannot be read as a Regulatory IR."""


@dataclass
class RegulatoryIR:
    regulation_id: str
    semantic: Dict[str, Any]
    termination: Dict[str, Any]
    evidence: List[str]
    scope: Dict[str, Any] = field(default_factory=lambda: {"lane": ["unknown"], "vehicle": ["all"]})
    condition: Dict[str, Any] = field(default_factory=dict)
    start: Dict[str, Any] = field(default_factory=lambda: {"offset_m": 0})
    extent: Dict[str, Any] = field(default_factory=dict)       # {"length_m": 300} read from S.501
    confidence: Optional[float] = None

    @property
    def sign(self) -> str:
        return str(self.semantic.get("sign", "unknown"))

    @property
    def end_event(self) -> str:
        return str(self.termination.get("event", "unknown"))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegulatoryIR":
        missing = [k for k in REQUIRED_KEYS if k not in data]
        if missing:
            raise IRFormatError(f"missing keys: {missing}")
        if "event" not in data["termination"]:
            raise IRFormatError("termination.event is mandatory")
        known = {k: data[k] for k in cls.__dataclass_fields__ if k in data}
        return cls(**known)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "regulation_id": self.regulation_id,
            "semantic": self.semantic,
            "scope": self.scope,
            "condition": self.condition,
            "start": self.start,
            "extent": self.extent,
            "termination": self.termination,
            "evidence": self.evidence,
            "confidence": self.confidence,
        }
