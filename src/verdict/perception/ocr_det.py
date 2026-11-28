"""Text-line detection with PP-OCRv6 small det (ONNX), for supplementary plates.

OCR pipeline of the project (user instruction, 29/11): PP-OCRv6 detection finds the text lines (accurate and fast),
VietOCR only recognises each line. DB post-processing: probability > 0.3, contour mean probability >= 0.4, box expanded
by the DB unclip rule (offset = area * 1.5 / perimeter), boxes on the same line merged, lines ordered top to bottom.
"""
from __future__ import annotations

from typing import List, Tuple

import numpy as np

Box = Tuple[int, int, int, int]


class TextDetector:
    def __init__(self, onnx_path: str, providers=("CPUExecutionProvider",)):
        import onnxruntime as ort
        self.sess = ort.InferenceSession(onnx_path, providers=list(providers))
        self.inp = self.sess.get_inputs()[0].name

    def __call__(self, img: np.ndarray, thr: float = 0.3, box_thr: float = 0.4, unclip: float = 1.5) -> List[Box]:
        import cv2
        h, w = img.shape[:2]
        H, W = max(32, int(round(h / 32)) * 32), max(32, int(round(w / 32)) * 32)
        x = cv2.resize(img, (W, H)).astype(np.float32) / 255.0
        x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
        prob = self.sess.run(None, {self.inp: x})[0][0, 0]
        cnts, _ = cv2.findContours((prob > thr).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        out = []
        for c in cnts:
            if cv2.contourArea(c) < 8:
                continue
            x0, y0, bw, bh = cv2.boundingRect(c)
            if prob[y0:y0 + bh, x0:x0 + bw].mean() < box_thr:
                continue
            d = (bw * bh) * unclip / max(1, 2 * (bw + bh))
            x1, y1 = max(0, x0 - d), max(0, y0 - d)
            x2, y2 = min(W, x0 + bw + d), min(H, y0 + bh + d)
            out.append((int(x1 * w / W), int(y1 * h / H), int(x2 * w / W), int(y2 * h / H)))
        return merge_lines(out)


def merge_lines(boxes: List[Box]) -> List[Box]:
    """Merge boxes whose vertical overlap is > 50 % of the smaller height; order top to bottom."""
    boxes = sorted(boxes, key=lambda b: (b[1] + b[3]) / 2)
    lines: List[List[int]] = []
    for b in boxes:
        for L in lines:
            ov = min(L[3], b[3]) - max(L[1], b[1])
            if ov > 0.5 * min(L[3] - L[1], b[3] - b[1]):
                L[0], L[1], L[2], L[3] = min(L[0], b[0]), min(L[1], b[1]), max(L[2], b[2]), max(L[3], b[3])
                break
        else:
            lines.append(list(b))
    return [tuple(L) for L in sorted(lines, key=lambda L: L[1])]
