"""Pair each supplementary sign track with the main sign mounted above it.

Rule (per shared frame): the supplement box overlaps the main box horizontally
by at least `min_horizontal_overlap` of the narrower width, lies below it, and
the vertical gap is below `max_vertical_gap_ratio` x main box height. A pair is
accepted when the rule holds in at least `min_shared_frame_ratio` of the frames
the two tracks share. Each supplement joins at most one main sign (best ratio).
"""
from __future__ import annotations

from typing import Dict, List, Optional

from verdict.schemas.io import BBox, SignGroup, Track


def horizontal_overlap(a: BBox, b: BBox) -> float:
    inter = max(0.0, min(a.x2, b.x2) - max(a.x1, b.x1))
    narrow = min(a.width, b.width)
    return inter / narrow if narrow > 0 else 0.0


def is_below(main: BBox, supp: BBox, min_overlap: float, max_gap_ratio: float) -> bool:
    if horizontal_overlap(main, supp) < min_overlap:
        return False
    gap = supp.y1 - main.y2
    return -0.25 * main.height <= gap <= max_gap_ratio * main.height


def pair_ratio(main: Track, supp: Track, min_overlap: float, max_gap_ratio: float) -> float:
    main_boxes = dict(zip(main.frames, main.boxes))
    shared = [(main_boxes[f], b) for f, b in zip(supp.frames, supp.boxes) if f in main_boxes]
    if not shared:
        return 0.0
    ok = sum(is_below(m, s, min_overlap, max_gap_ratio) for m, s in shared)
    return ok / len(shared)


def group_signs(
    tracks: List[Track],
    min_horizontal_overlap: float = 0.5,
    max_vertical_gap_ratio: float = 0.5,
    min_shared_frame_ratio: float = 0.5,
) -> List[SignGroup]:
    mains = [t for t in tracks if not t.is_supplement]
    supps = [t for t in tracks if t.is_supplement]
    assigned: Dict[int, List[int]] = {m.track_id: [] for m in mains}
    for s in supps:
        best: Optional[int] = None
        best_ratio = 0.0
        for m in mains:
            r = pair_ratio(m, s, min_horizontal_overlap, max_vertical_gap_ratio)
            if r >= min_shared_frame_ratio and r > best_ratio:
                best, best_ratio = m.track_id, r
        if best is not None:
            assigned[best].append(s.track_id)
    return [SignGroup(group_id=f"G{m}", main_track=m, supp_tracks=sorted(s)) for m, s in assigned.items()]
