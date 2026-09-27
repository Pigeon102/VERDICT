"""OCR on supplementary sign crops.

1. split_lines: binarise the crop (Otsu) and cut it into text lines with a
   horizontal projection profile. Pure numpy, tested on CPU.
2. recognize: VietOCR on each line crop (lazy import; needs the `train` extra).
3. read_supplement: vote the text over the top-k crops of the track, then parse
   it with verdict.perception.ocr_grammar.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, List, Optional, Sequence, Tuple

import numpy as np

from verdict.perception.crop_select import to_gray
from verdict.perception.ocr_grammar import parse
from verdict.schemas.io import OcrResult


def otsu_threshold(gray: np.ndarray) -> float:
    hist, edges = np.histogram(gray, bins=256, range=(0, 256))
    total = gray.size
    cum = np.cumsum(hist)
    cum_mean = np.cumsum(hist * edges[:-1])
    best_t, best_var = 0.0, -1.0
    for t in range(1, 256):
        w0, w1 = cum[t - 1], total - cum[t - 1]
        if w0 == 0 or w1 == 0:
            continue
        m0 = cum_mean[t - 1] / w0
        m1 = (cum_mean[-1] - cum_mean[t - 1]) / w1
        var = w0 * w1 * (m0 - m1) ** 2
        if var > best_var:
            best_t, best_var = float(t), var
    return best_t


def split_lines(img: np.ndarray, min_height: int = 4) -> List[Tuple[int, int]]:
    """(y_start, y_end) of each text line. Assumes dark text on a light sign."""
    g = to_gray(img)
    ink = g < otsu_threshold(g)
    profile = ink.mean(axis=1)
    rows = profile > 0.02
    lines, start = [], None
    for y, on in enumerate(rows):
        if on and start is None:
            start = y
        elif not on and start is not None:
            if y - start >= min_height:
                lines.append((start, y))
            start = None
    if start is not None and len(rows) - start >= min_height:
        lines.append((start, len(rows)))
    return lines


class VietOcrRecognizer:
    """Thin wrapper; the model is loaded on first use."""

    def __init__(self, config_name: str = "vgg_transformer", device: str = "cpu"):
        self.config_name = config_name
        self.device = device
        self._predictor: Optional[Any] = None

    def _load(self) -> Any:
        from PIL import Image  # noqa: F401  (vietocr needs PIL)
        from vietocr.tool.config import Cfg
        from vietocr.tool.predictor import Predictor

        cfg = Cfg.load_config_from_name(self.config_name)
        cfg["device"] = self.device
        return Predictor(cfg)

    def __call__(self, line_img: np.ndarray) -> str:
        from PIL import Image

        if self._predictor is None:
            self._predictor = self._load()
        rgb = line_img[..., ::-1] if line_img.ndim == 3 else line_img
        return str(self._predictor.predict(Image.fromarray(np.ascontiguousarray(rgb))))


def recognize(img: np.ndarray, recognizer: VietOcrRecognizer) -> List[str]:
    lines = split_lines(img) or [(0, img.shape[0])]
    return [recognizer(img[y0:y1]) for y0, y1 in lines]


def read_supplement(
    track_id: int, supp_code: str, crops: Sequence[np.ndarray], recognizer: VietOcrRecognizer
) -> OcrResult:
    readings = [tuple(recognize(c, recognizer)) for c in crops]
    if not readings:
        return OcrResult(track_id, supp_code, [], {"status": "unknown"}, 0.0)
    best, votes = Counter(readings).most_common(1)[0]
    return OcrResult(track_id, supp_code, list(best), parse(supp_code, list(best)), votes / len(readings))
