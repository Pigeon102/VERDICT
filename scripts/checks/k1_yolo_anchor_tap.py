"""K1.1: the 256-d feature at a detection's anchor reproduces the detector's logits.

YOLO26-M under ultralytics 8.3.183 runs with end2end=False (cv2/cv3 + NMS), so the tap is head.cv3[l][-2].
Usage: python scripts/checks/k1_yolo_anchor_tap.py [video] [frame ...]
"""
import sys

import cv2
import numpy as np
import torch
from ultralytics import YOLO
from ultralytics.data.augment import LetterBox
from ultralytics.utils.ops import non_max_suppression, xywh2xyxy

video = sys.argv[1] if len(sys.argv) > 1 else "data/subset_for_test/videos/rbv_test_341c6494_1000_clip_005_0028_0035_Y/video.mp4"
frames = [int(f) for f in sys.argv[2:]] or [5, 20]
m = YOLO("checkpoints/e1_yolo26m_best.pt").model.eval().float()
head = m.model[-1]
print("end2end:", head.end2end)
feats = {}
for l in range(3):
    head.cv3[l][-2].register_forward_hook(lambda mod, i, o, l=l: feats.__setitem__(l, o.detach()))
cap = cv2.VideoCapture(video)
worst, n = 0.0, 0
for fr in frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
    ok, frame = cap.read()
    if not ok:
        continue
    img = LetterBox((640, 640), auto=False)(image=frame)
    x = torch.from_numpy(img[:, :, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
    with torch.no_grad():
        y, raw = m(x)
    sizes = [t.shape[-2:] for t in raw]
    offs = np.cumsum([0] + [int(s[0] * s[1]) for s in sizes])
    logits = torch.cat([t[:, 4:].flatten(2) for t in raw], 2)[0].T          # (A, nc), pre-sigmoid
    boxes = xywh2xyxy(y[0, :4].T.clone())                                    # copy BEFORE nms (it edits in place)
    det = non_max_suppression(y, conf_thres=0.15, iou_thres=0.7)[0]
    for d in det:
        a = int((boxes - d[:4]).abs().sum(1).argmin())
        l = int(np.searchsorted(offs, a, side="right") - 1)
        i, j = divmod(int(a - offs[l]), int(sizes[l][1]))
        h = feats[l][0, :, i, j]
        rec = head.cv3[l][-1](h[None, :, None, None]).flatten()
        dl = (rec - logits[a]).abs().max().item()
        worst, n = max(worst, dl), n + 1
        print(f"f{fr} {m.names[int(d[5])]:26s} conf {d[4]:.3f} sigmoid(rec) {rec.sigmoid()[int(d[5])]:.3f} "
              f"box match {(boxes[a] - d[:4]).abs().max():.1e} |dlogit| {dl:.1e}")
print(f"K1.1 detections={n} worst |dlogit|={worst:.2e}", "PASS" if n and worst < 1e-4 else "FAIL")
