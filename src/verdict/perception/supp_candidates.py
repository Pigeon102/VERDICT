"""Supplementary sign candidates for a detector that has no supplement class yet.

The E1 detector (82 classes) does not detect S.5xx plates. Until X1b adds the
class, we propose the region directly below each main sign and keep it when
it looks like a plate: a bright, low-saturation panel with dark strokes
(VN supplementary signs are white rectangles with black text/pictograms).

Output is a list of Track records with is_supplement=True and ids offset by
SUPP_ID_OFFSET, so perception.grouping pairs them like real supplement tracks.
The same candidates become pre-labels for Person A (interface I3, dataset D2).
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Set, Tuple

import numpy as np

from verdict.schemas.io import BBox, Track

SUPP_ID_OFFSET = 100000


def region_below(box: BBox, height_ratio: float = 0.7, width_scale: float = 1.1, gap_ratio: float = 0.05) -> BBox:
    cx = (box.x1 + box.x2) / 2
    w = box.width * width_scale
    y1 = box.y2 + gap_ratio * box.height
    return BBox(cx - w / 2, y1, cx + w / 2, y1 + height_ratio * box.height)


def panel_score(img: np.ndarray) -> float:
    """0..1: fraction of bright unsaturated pixels x presence of dark strokes."""
    if img.size == 0 or img.shape[0] < 4 or img.shape[1] < 4:
        return 0.0
    x = img[..., :3].astype(np.float64)
    mx, mn = x.max(axis=2), x.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    # relative threshold: at night a white plate is only grey (V ~150-190), so compare to the region itself
    thr = max(100.0, 0.75 * float(np.percentile(mx, 95)))
    bright = ((mx > thr) & (sat < 0.25)).mean()
    dark = (mx < 0.5 * thr).mean()
    strokes = min(dark / 0.08, 1.0) if dark < 0.6 else 0.0   # some text, not a dark background
    return float(bright * strokes) if bright > 0.2 else 0.0


def clip_box(b: BBox, w: int, h: int) -> BBox:
    return BBox(max(0.0, b.x1), max(0.0, b.y1), min(float(w), b.x2), min(float(h), b.y2))


def propose(tracks: List[Track], frames: Iterable[Tuple[int, np.ndarray]], min_score: float = 0.15,
            height_ratio: float = 0.7) -> List[Track]:
    """One candidate track per main track, over the frames where the region scores >= min_score.

    `frames` is a stream of (frame_index, image), e.g. perception.frames.iter_frames(..., wanted=...),
    so long videos never have to sit in memory.
    """
    by_frame: Dict[int, List[Tuple[Track, BBox]]] = defaultdict(list)
    for t in tracks:
        if not t.is_supplement:
            for f, box in zip(t.frames, t.boxes):
                by_frame[f].append((t, box))
    kept: Dict[int, List[Tuple[int, BBox, float]]] = defaultdict(list)
    for f, img in frames:
        H, W = img.shape[:2]
        for t, box in by_frame.get(f, []):
            r = clip_box(region_below(box, height_ratio), W, H)
            if r.height < 4 or r.width < 4:
                continue
            s = panel_score(img[int(r.y1):int(r.y2), int(r.x1):int(r.x2)])
            if s >= min_score:
                kept[t.track_id].append((f, r, s))
    out: List[Track] = []
    for tid in sorted(kept):
        ks = kept[tid]
        mean = sum(k[2] for k in ks) / len(ks)
        out.append(Track(SUPP_ID_OFFSET + tid, [("supplement_candidate", round(mean, 3))],
                         [k[0] for k in ks], [k[1] for k in ks], is_supplement=True))
    return out


def frames_needed(tracks: List[Track]) -> Set[int]:
    return {f for t in tracks if not t.is_supplement for f in t.frames}
