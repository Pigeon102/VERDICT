"""P5b: OCR of supplementary plates as a DRAFT for the VLM (the VLM confirms or corrects; the ontology checks the plate).

Pipeline (user instruction 29/11): PP-OCRv6 small det (ONNX, verdict.perception.ocr_det) finds the text lines,
VietOCR (vgg_transformer, pretrained Vietnamese weights; no fine-tuning yet) only recognises each line. Lines are joined
with " / " (the label format); confidence = mean VietOCR probability over lines.

eval    star092304 plate crops that are readable Vietnamese, in the TEST groups of perception_plates.split_of_group
        (grouped by text, so a plate text is never in two splits). Plate region = original image around plate_box
        (candidates_f.json), widened to the sign width and down to the plate box bottom. Reports CER (edit distance /
        label length) and exact match, per crop and per unique text (mean over its crops).
drafts  streetview: for every perception sign event, the region under the sign at its closest view (1.6 x sign height,
        1.4 x sign width) -> results/verdict/perception/ocr_drafts.json {event key: {"text", "conf"}}.

    python experiments/verdict/perception_ocr.py eval --weights <vgg_transformer.pth>
    python experiments/verdict/perception_ocr.py drafts --weights <vgg_transformer.pth>
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import defaultdict

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))


def reader(weights):
    from vietocr.tool.config import Cfg
    from vietocr.tool.predictor import Predictor
    cfg = Cfg.load_config_from_name("vgg_transformer")
    cfg["weights"] = weights
    cfg["device"] = "cuda:0"
    cfg["predictor"]["beamsearch"] = False
    return Predictor(cfg)


DET = None
MIN_LINE_P = 0.0          # lines read with a lower VietOCR probability are dropped (threshold chosen on val)


def read(pred, img):
    from PIL import Image
    import cv2
    lines = DET(img)
    texts, probs = [], []
    for x0, y0, x1, y1 in lines:
        if y1 - y0 < 6 or x1 - x0 < 6:
            continue
        crop = img[y0:y1, x0:x1]
        t, p = pred.predict(Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)), return_prob=True)
        if t.strip() and float(p) >= MIN_LINE_P:
            texts.append(t.strip()); probs.append(float(p))
    return " / ".join(texts), (float(np.mean(probs)) if probs else 0.0)


def cer(a, b):
    a, b = a.upper().replace(" ", ""), b.upper().replace(" ", "")
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (a[i - 1] != b[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(b)] / max(1, len(b))


def evaluate(a):
    import cv2
    from perception_plates import plate_groups, split_of_group
    pred = reader(a.weights)
    cand = {c["id"]: c for c in json.load(open("labels/supp_star092304/candidates_f.json"))}
    rows = [r for r in csv.DictReader(open("labels/supp_star092304/labels_all.csv", encoding="utf-8-sig"))
            if r["readable"] == "yes" and r["lang"] == "vi" and r["text"] and r["plate"] == "yes" and r["id"] in cand]
    allrows = list(csv.DictReader(open("labels/supp_star092304/labels_all.csv", encoding="utf-8-sig")))
    group = plate_groups(allrows, json.load(open("labels/supp_star092304/dup_map.json")))
    root = "data/00_raw/vn_bbox_star092304/dataset"
    out, by_text = [], defaultdict(list)
    for r in rows:
        if split_of_group(group[r["id"]]) != a.split:
            continue
        c = cand[r["id"]]
        im = cv2.imread(os.path.join(root, c["image"]))
        if im is None:
            continue
        sx1, sy1, sx2, sy2 = c["sign_box"]
        px1, py1, px2, py2 = c["plate_box"]
        x1, x2 = max(0, min(sx1, px1) - 4), min(im.shape[1], max(sx2, px2) + 4)
        y1, y2 = max(0, sy2), min(im.shape[0], py2 + 2)     # v2: stop at the plate box bottom
        if y2 - y1 < 6:
            continue
        crop = cv2.resize(im[y1:y2, x1:x2], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        t, p = read(pred, crop)
        e = cer(t, r["text"])
        out.append({"id": r["id"], "gold": r["text"], "ocr": t, "conf": round(p, 3), "cer": round(e, 3)})
        by_text[r["text"].strip().upper()].append(e)
    res = {"split": a.split, "crops": len(out), "unique_texts": len(by_text),
           "cer_per_crop": round(float(np.mean([o["cer"] for o in out])), 4) if out else None,
           "exact_per_crop": round(float(np.mean([o["cer"] == 0 for o in out])), 4) if out else None,
           "cer_per_text": round(float(np.mean([np.mean(v) for v in by_text.values()])), 4) if by_text else None}
    os.makedirs("results/verdict/perception", exist_ok=True)
    res["min_line_p"] = MIN_LINE_P
    json.dump({"summary": res, "rows": out}, open(f"results/verdict/perception/ocr_{a.split}_p{MIN_LINE_P}.json", "w"),
              ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))


def drafts(a):
    import run_vlm_perception as RV
    import sv_bench as B
    from streetview_tracks_vs_labels import build_tracks
    from verdict.eval.streetview import load_config
    from verdict.ontology.loader import load_ontology
    from verdict.sv import evidence as EV
    pred = reader(a.weights)
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    events = EV.sign_events(idx, list(idx), "results/streetview/dets_gpu", load_ontology("ontology").class_map(),
                            build_tracks)
    vid = RV.Video(cfg)
    out = {}
    import cv2
    for e in events:
        f = EV.best_frames(e["boxes"], 1)[0]
        im = vid.frame(e["clip"], f)
        if im is None:
            continue
        x1, y1, x2, y2 = e["boxes"][str(f)]
        w, h = x2 - x1, y2 - y1
        reg = im[int(y2):min(im.shape[0], int(y2 + 1.6 * h)), max(0, int(x1 - 0.2 * w)):int(x2 + 0.2 * w)]
        if reg.shape[0] < 6 or reg.shape[1] < 6:
            continue
        t, p = read(pred, cv2.resize(reg, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
        out[f"{e['clip']}|{e['first_f']}"] = {"text": t, "conf": round(p, 3)}
    json.dump(out, open("results/verdict/perception/ocr_drafts.json", "w"), ensure_ascii=False, indent=0)
    print(len(out), "drafts;", sum(v["conf"] >= 0.8 and len(v["text"]) >= 3 for v in out.values()), "confident")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["eval", "drafts"])
    ap.add_argument("--weights", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--det", default="../verdict_x/ppv6/small_det_inference.onnx", help="PP-OCRv6 small det ONNX")
    ap.add_argument("--min_line_p", type=float, default=0.0)
    a = ap.parse_args()
    global DET, MIN_LINE_P
    MIN_LINE_P = a.min_line_p
    from verdict.perception.ocr_det import TextDetector
    DET = TextDetector(a.det)
    evaluate(a) if a.cmd == "eval" else drafts(a)


if __name__ == "__main__":
    main()
