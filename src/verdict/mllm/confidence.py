"""Confidence of an IR from agreement across sampled outputs.

Sample N outputs at temperature > 0 (mllm.confidence_samples); the confidence
of the greedy IR is the fraction of samples that agree with it on the decisive
fields (sign, termination.event, condition). Used for risk-coverage curves.
"""
from __future__ import annotations

import json
from typing import List, Sequence

from verdict.schemas.ir import RegulatoryIR

DECISIVE = ("sign", "end_event", "condition")


def key(ir: RegulatoryIR) -> tuple:
    return (ir.sign, ir.end_event, json.dumps(ir.condition, sort_keys=True))


def field_agreement(ref: RegulatoryIR, samples: Sequence[RegulatoryIR]) -> float:
    if not samples:
        return 0.0
    k = key(ref)
    return sum(key(s) == k for s in samples) / len(samples)


def per_field(ref: RegulatoryIR, samples: Sequence[RegulatoryIR]) -> List[float]:
    """Agreement per decisive field, same order as DECISIVE."""
    if not samples:
        return [0.0] * len(DECISIVE)
    rk = key(ref)
    return [sum(key(s)[i] == rk[i] for s in samples) / len(samples) for i in range(len(DECISIVE))]
