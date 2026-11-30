"""Real-scene material for the paper figures (runs on the GPU server; the figures are composed locally).

    python experiments/verdict/make_paper_scenes.py --clip MOVI1585 --frames 600,640,672,700,747,1000,1150,1255,1300 \
        --det_range 560,760 --out results/verdict/paper_scenes/MOVI1585

For every listed frame: the full-resolution RGB frame, the Mask2Former (Mapillary Vistas) class map at 640x360 (same model
as P0) and the YOLO26-M detections (P1, same weights and threshold family as the pipeline). For every detection in
--det_range (every 2nd frame, as P1): box, class, score, and the P2 code-classifier prediction on the crop.
Output: <out>/frame_<f>.jpg, <out>/sem_<f>.png (uint8 class ids), <out>/crop_<f>_<i>.jpg, <out>/scene.json
Nothing here feeds back into results; it only visualises what the pipeline components see.
"""
from __future__ import annotations

import argparse
import json
import os

SEG_ID = "facebook/mask2former-swin-large-mapillary-vistas-semantic"
DET = "checkpoints/e1_yolo26m_best.pt"
CLS = "runs/classify/results/verdict/perception/cls/weights/best.pt"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", required=True)
    ap.add_argument("--video", default=None)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--det_range", default=None, help="a,b: run the detector on every 2nd frame in [a, b]")
    ap.add_argument("--det_conf", type=float, default=0.05)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda", help="cuda or cpu (cpu when the GPUs are busy with experiments)")
    a = ap.parse_args()
    import cv2
    import numpy as np
    import torch
    from PIL import Image
    from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
    from ultralytics import YOLO

    os.makedirs(a.out, exist_ok=True)
    video = a.video or f"data/streetview_subset/videos/{a.clip}.mp4"
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)

    def read(f):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        if not ok:
            raise SystemExit(f"cannot read frame {f} of {video}")
        return img

    frames = [int(x) for x in a.frames.split(",")]
    proc = AutoImageProcessor.from_pretrained(SEG_ID)
    seg = Mask2FormerForUniversalSegmentation.from_pretrained(SEG_ID, dtype=torch.float16 if a.device == "cuda" else torch.float32).to(a.device).eval()
    labels = seg.config.id2label
    det = YOLO(DET)
    cls = YOLO(CLS)
    old = os.path.join(a.out, "scene.json")
    out = {"clip": a.clip, "fps": fps, "labels": {int(k): v for k, v in labels.items()}, "frames": {}, "detections": []}
    for f in frames:
        img = read(f)
        cv2.imwrite(os.path.join(a.out, f"frame_{f}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        small = cv2.resize(img, (640, 360))
        inp = proc(images=Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), return_tensors="pt").to(a.device)
        if a.device == "cuda":
            inp = {k: (v.half() if v.dtype == torch.float32 else v) for k, v in inp.items()}
        with torch.no_grad():
            o = seg(**inp)
        sem = proc.post_process_semantic_segmentation(o, target_sizes=[(360, 640)])[0].cpu().numpy().astype(np.uint8)
        cv2.imwrite(os.path.join(a.out, f"sem_{f}.png"), sem)
        r = det.predict(img, conf=a.det_conf, verbose=False, device=a.device)[0]
        boxes = [{"xyxy": [round(float(v), 1) for v in b.xyxy[0]], "cls": det.names[int(b.cls)], "score": round(float(b.conf), 3)}
                 for b in r.boxes]
        out["frames"][f] = {"t": round(f / fps, 2), "boxes": boxes}
    if a.det_range:
        lo, hi = (int(x) for x in a.det_range.split(","))
        for f in range(lo, hi + 1, 2):
            img = read(f)
            r = det.predict(img, conf=a.det_conf, verbose=False, device=a.device)[0]
            for i, b in enumerate(r.boxes):
                x0, y0, x1, y1 = (int(round(float(v))) for v in b.xyxy[0])
                crop = img[max(0, y0):y1, max(0, x0):x1]
                if crop.size == 0:
                    continue
                c = cls.predict(crop, imgsz=128, verbose=False, device=a.device)[0]
                top = int(c.probs.top1)
                name = f"crop_{f}_{i}.jpg"
                cv2.imwrite(os.path.join(a.out, name), crop)
                out["detections"].append({"frame": f, "xyxy": [x0, y0, x1, y1], "det_cls": det.names[int(b.cls)],
                                          "det_score": round(float(b.conf), 3), "p2_code": cls.names[top],
                                          "p2_conf": round(float(c.probs.top1conf), 3), "crop": name})
    if os.path.exists(old):  # add frames to an earlier run of the same clip
        prev = json.load(open(old))
        prev["frames"].update({str(k): v for k, v in out["frames"].items()})
        prev["detections"] += [d for d in out["detections"] if d not in prev["detections"]]
        out = prev
    json.dump(out, open(os.path.join(a.out, "scene.json"), "w"), indent=1)
    print("frames", len(frames), "detections", len(out["detections"]), "->", a.out)


if __name__ == "__main__":
    main()
