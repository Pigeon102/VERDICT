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
