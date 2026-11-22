"""PP-OCRv6 small det + rec on real data: telemetry band and supplementary-sign candidate crops.

Checks: det output is a probability map; rec output is CTC softmax (rows sum to 1, C = blank + dict + space);
the 13-column digit view P~ is an exact aggregation of P (digit columns copied, the rest summed).
Usage: python scripts/checks/ppv6_det_rec_check.py <dir with small_det_inference.onnx, small_rec_inference.onnx, *.yml>
"""
import glob
import sys

import cv2
import numpy as np
import onnxruntime as ort
import yaml

D = sys.argv[1]
det = ort.InferenceSession(f"{D}/small_det_inference.onnx")
rec = ort.InferenceSession(f"{D}/small_rec_inference.onnx")
chars = ["<blank>"] + [str(c) for c in yaml.safe_load(open(f"{D}/small_rec_inference.yml", encoding="utf-8"))["PostProcess"]["character_dict"]] + [" "]
DIG = [chars.index(str(d)) for d in range(10)]
LET = [i for i, c in enumerate(chars) if len(c) == 1 and c.isalpha()]


def p_tilde(P):
    """(T, C) -> (T, 13): blank, 0..9, letters (summed), other symbols (summed). Exact: rows still sum to 1."""
    other = np.ones(P.shape[1], bool)
    other[[0] + DIG + LET] = False
    return np.concatenate([P[:, [0]], P[:, DIG], P[:, LET].sum(1, keepdims=True), P[:, other].sum(1, keepdims=True)], 1)


def detect(img, limit=960):
    h, w = img.shape[:2]
    r = min(1.0, limit / max(h, w))
    H, W = max(32, int(round(h * r / 32)) * 32), max(32, int(round(w * r / 32)) * 32)
    x = cv2.resize(img, (W, H)).astype(np.float32) / 255.
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    prob = det.run(None, {"x": x})[0][0, 0]
    cnts, _ = cv2.findContours((prob > 0.2).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        if cv2.contourArea(c) < 6:
            continue
        m = np.zeros_like(prob, np.uint8)
        cv2.drawContours(m, [c], -1, 1, -1)
        if prob[m > 0].mean() < 0.45:
            continue
        x0, y0, bw, bh = cv2.boundingRect(c)
        d = 1.4 * bw * bh / (2 * (bw + bh))                      # DB unclip distance, axis-aligned approximation
        x0, y0, x1, y1 = x0 - d, y0 - d, x0 + bw + d, y0 + bh + d
        boxes.append([int(max(0, x0 * w / W)), int(max(0, y0 * h / H)), int(min(w, x1 * w / W)), int(min(h, y1 * h / H))])
    return prob.shape, sorted(boxes, key=lambda b: (b[1] // 20, b[0]))


def recognize(crop):
    W = max(16, int(round(48 * crop.shape[1] / max(1, crop.shape[0]) / 8)) * 8)
    x = cv2.resize(crop, (W, 48)).astype(np.float32) / 255.
    P = rec.run(None, {"x": ((x - 0.5) / 0.5).transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
    a = P.argmax(1)
    txt = "".join(chars[k] for i, k in enumerate(a) if k and (i == 0 or k != a[i - 1]))
    return P, txt


print("rec classes", rec.get_outputs()[0].shape[-1], "= blank + dict + space =", len(chars))
worst_sum, worst_copy = 0.0, 0.0
cap = cv2.VideoCapture("data/subset_for_test/videos/rbv_test_341c6494_1000_clip_005_0028_0035_Y/video.mp4")
cap.set(cv2.CAP_PROP_POS_FRAMES, 100)
ok, frame = cap.read()
band = frame[int(frame.shape[0] * 0.88):]
shape, boxes = detect(band)
print(f"telemetry band {band.shape[:2]} -> det map {shape}, {len(boxes)} boxes")
for b in boxes:
    P, t = recognize(band[b[1]:b[3], b[0]:b[2]])
    Pt = p_tilde(P)
    worst_sum = max(worst_sum, abs(Pt.sum(1) - 1).max())
    worst_copy = max(worst_copy, abs(Pt[:, 1:11] - P[:, DIG]).max())
    print("  ", b, repr(t))
base = "results/kaggle_small/out/results/work_small"
n = 0
for f in sorted(glob.glob(f"{base}/*/crops/100*_0_*.jpg")):
    im = cv2.imread(f)
    if im is None or min(im.shape[:2]) < 12:
        continue
    _, boxes = detect(im, limit=640)
    texts = [recognize(im[b[1]:b[3], b[0]:b[2]])[1] for b in boxes if b[3] - b[1] > 6 and b[2] - b[0] > 6]
    texts = [t for t in texts if t.strip()]
    if texts:
        n += 1
        print("supp-candidate", f.replace("\\", "/").split("work_small/")[1], im.shape[:2], texts[:4])
print(f"P~ exact: max|rowsum-1|={worst_sum:.1e}, max|digit cols - P|={worst_copy:.1e}; candidates with text: {n}")
