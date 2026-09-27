"""Per-frame features for the intersection detector.

TODO(B): sample frames at events.feature_fps and compute
    - a frozen image embedding (CLIP / DINOv2) per frame
    - optional lane-marking cues (UFLDv2 output: stop line, lane-line breaks)
and cache them as features.npy in the clip work dir.
"""
from __future__ import annotations

from typing import Any


def extract(video: str, feature_fps: float = 5.0, backbone: str = "clip") -> Any:
    raise NotImplementedError("frame features: see docs/VERDICT_roadmap_nguoi_B.md (X5)")
