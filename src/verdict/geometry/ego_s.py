"""Ego longitudinal position s(t) with uncertainty sigma(t), from RGB only (X4).

No GPS or CAN log exists for our videos, so s comes from monocular visual
odometry scaled by the known camera height (ground-plane constraint).

Methods (configs/pipeline.yaml -> ego_s.method):
    constant_speed  smoke-test baseline, s = v * t, sigma grows linearly
    vo_depth        TODO(B, weeks 5-6): monocular VO + metric depth, scale from camera height
    ground_plane    TODO(B): homography of the road plane between frames

The zone only needs order + rough distance ("end event comes after the sign"),
so X4 is evaluated on ordering accuracy and relative error, not absolute pose.
"""
from __future__ import annotations

from typing import List

from verdict.schemas.io import EgoState


def constant_speed(num_frames: int, fps: float = 30.0, speed_mps: float = 8.0,
                   sigma_rate: float = 0.15) -> List[EgoState]:
    """Baseline: s grows linearly; sigma = sigma_rate x s (15% drift by default)."""
    out = []
    for f in range(num_frames):
        s = speed_mps * f / fps
        out.append(EgoState(frame=f, s=s, sigma=sigma_rate * s))
    return out


def estimate(video: str, method: str = "vo_depth", **kwargs) -> List[EgoState]:
    if method == "constant_speed":
        return constant_speed(**kwargs)
    raise NotImplementedError(f"ego_s method {method!r} not implemented yet (see docs/VERDICT_roadmap_nguoi_B.md)")


def s_at(states: List[EgoState], frame: int) -> EgoState:
    """State at the nearest frame at or before `frame`."""
    if not states:
        raise ValueError("empty ego trajectory")
    best = states[0]
    for st in states:
        if st.frame > frame:
            break
        best = st
    return best
