"""s coordinate of a sign: where the ego vehicle passes it.

M1 approximation: the sign is "passed" at the last frame of its track (it
leaves the field of view), so s_sign = s(last frame). A distance correction
from box height (pinhole model, known sign size) is a TODO for X4.
"""
from __future__ import annotations

from typing import List

from verdict.geometry.ego_s import s_at
from verdict.schemas.io import EgoState, Track


def sign_s(track: Track, states: List[EgoState]) -> EgoState:
    return s_at(states, max(track.frames))
