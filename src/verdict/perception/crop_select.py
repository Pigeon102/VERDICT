"""Pick the best crops of a track for OCR and for the evidence packet.

score = box area x detector confidence x sharpness
sharpness = variance of a 4-neighbour Laplacian on the grey crop (numpy only,
so this runs without OpenCV and is unit-testable on CPU).
"""
from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img.astype(np.float64)
    return img[..., :3].astype(np.float64) @ np.array([0.114, 0.587, 0.299])   # BGR order


def laplacian_var(img: np.ndarray) -> float:
    g = to_gray(img)
    if g.shape[0] < 3 or g.shape[1] < 3:
        return 0.0
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    return float(lap.var())


def crop_score(img: np.ndarray, conf: float) -> float:
    h, w = img.shape[:2]
    return float(h * w) * float(conf) * laplacian_var(img)


def select_top_k(crops: Sequence[Tuple[np.ndarray, float]], k: int = 3) -> List[int]:
    """Indices of the k best (crop, conf) pairs, best first."""
    scores = [crop_score(img, conf) for img, conf in crops]
    return sorted(range(len(crops)), key=lambda i: scores[i], reverse=True)[:k]


def collect_crops(tracks, frames, out_dir, k: int = 3, pad: float = 0.1):
    """Stream frames, keep the k best crops per track, write them as JPEG.

    tracks: List[Track]; frames: iterable of (frame_index, BGR image).
    Returns {track_id: [relative crop paths, best first]} (relative to out_dir's parent).
    """
    import heapq
    from collections import defaultdict
    from pathlib import Path

    import cv2

    from verdict.perception.frames import crop

    by_frame = defaultdict(list)
    for t in tracks:
        conf = t.cls_topk[0][1] if t.cls_topk else 0.0
        for f, b in zip(t.frames, t.boxes):
            by_frame[f].append((t.track_id, (b.x1, b.y1, b.x2, b.y2), conf))
    heaps = defaultdict(list)                 # track_id -> min-heap of (score, frame, crop)
    for f, img in frames:
        for tid, box, conf in by_frame.get(f, []):
            c = crop(img, box, pad)
            if c.size == 0:
                continue
            item = (crop_score(c, conf), f, c)
            h = heaps[tid]
            if len(h) < k:
                heapq.heappush(h, item)
            elif item[0] > h[0][0]:
                heapq.heapreplace(h, item)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result = {}
    for tid, h in heaps.items():
        paths = []
        for rank, (_, f, c) in enumerate(sorted(h, key=lambda x: -x[0])):
            name = f"{tid}_{rank}_f{f}.jpg"
            cv2.imwrite(str(out / name), c)
            paths.append(f"{out.name}/{name}")
        result[tid] = paths
    return result
