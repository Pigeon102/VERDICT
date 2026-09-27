"""Intersection event detector (X5).

Input: per-frame features at events.feature_fps (verdict.events.features).
Output: `intersection` events with conf and attrs.intersection_kind
(major / minor / alley / unknown).

TODO(B, weeks 5-7): train a small temporal classifier on D6 labels
(intersection entry frames). Until then `from_scores` turns any per-frame
score series (e.g. from a zero-shot CLIP prompt) into events by peak picking.
"""
from __future__ import annotations

from typing import List, Sequence

from verdict.geometry.ego_s import s_at
from verdict.schemas.io import EgoState, Event


def peaks(scores: Sequence[float], threshold: float, min_gap: int = 3) -> List[int]:
    """Indices of local maxima above threshold, at least `min_gap` apart."""
    out: List[int] = []
    for i, v in enumerate(scores):
        if v < threshold:
            continue
        left = scores[i - 1] if i > 0 else -1.0
        right = scores[i + 1] if i + 1 < len(scores) else -1.0
        if v >= left and v > right:
            if out and i - out[-1] < min_gap:
                if v > scores[out[-1]]:
                    out[-1] = i
                continue
            out.append(i)
    return out


def from_scores(scores: Sequence[float], frame_step: int, states: List[EgoState],
                threshold: float = 0.3) -> List[Event]:
    events = []
    for k, i in enumerate(peaks(scores, threshold)):
        frame = i * frame_step
        s = s_at(states, frame).s if states else None
        events.append(Event(f"I{k}", "intersection", frame, s, float(scores[i]), "x5_intersection",
                            attrs={"intersection_kind": "unknown"}))
    return events
