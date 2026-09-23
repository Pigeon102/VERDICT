"""
Shared, model-agnostic metrics computation for the E1 detector bake-off.
Consumes:
  - a COCO ground-truth json (our data/vn_bbox_star092304/coco/instances_test.json)
  - a COCO-format predictions json: a plain list of
    {"image_id": int, "category_id": int, "bbox": [x,y,w,h], "score": float}
    (category_id 0-indexed, matching our instances_test.json -- see bug #4
    in results/E1_detector_bakeoff/README.md for why that matters)
  - optionally, per-image inference times (seconds) for latency/FPS

Produces the metrics the roadmap requires: mAP50, mAP50:95, Precision,
Recall, F1, Recall_small-sign, plus Latency/FPS when timings are given.

Usage as a library:
    from compute_metrics import compute_all_metrics
    m = compute_all_metrics(gt_json, pred_json, per_image_times_sec=[...])
    json.dump(m, open(out_path, "w"), indent=2)
"""
import json
import time
from collections import defaultdict

from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def coco_ap_ar(gt_json_path, pred_json_path):
    """Standard 12-stat COCO AP/AR array via pycocotools -- the canonical
    mAP50, mAP50:95, and per-size AP/AR (index 9 = AR@small = our
    'Recall_small-sign', since our sign dataset's small-area boxes ARE the
    small-sign case)."""
    coco_gt = COCO(gt_json_path)
    coco_dt = coco_gt.loadRes(pred_json_path)
    ev = COCOeval(coco_gt, coco_dt, iouType="bbox")
    ev.evaluate()
    ev.accumulate()
    ev.summarize()
    s = ev.stats
    return {
        "mAP50_95": float(s[0]),
        "mAP50": float(s[1]),
        "mAP75": float(s[2]),
        "AP_small": float(s[3]),
        "AP_medium": float(s[4]),
        "AP_large": float(s[5]),
        "AR_maxDet1": float(s[6]),
        "AR_maxDet10": float(s[7]),
        "AR_maxDet100": float(s[8]),
        "Recall_small_sign": float(s[9]),  # AR @ IoU=0.50:0.95, area=small, maxDets=100
        "AR_medium": float(s[10]),
        "AR_large": float(s[11]),
    }


def _iou_xywh(a, b):
    ax1, ay1, aw, ah = a
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx1, by1, bw, bh = b
    bx2, by2 = bx1 + bw, by1 + bh
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


def precision_recall_f1(gt_json_path, pred_json_path, iou_thresh=0.5):
    """Single-pass PR curve (sort all detections by score desc, greedily
    match each to the best unmatched same-category, same-image GT box at
    IoU >= iou_thresh) -- report P/R/F1 at the confidence threshold that
    maximizes F1. This is the same "best operating point" convention
    ultralytics reports for YOLO, so it's comparable across all 4 models
    instead of an arbitrary fixed confidence cutoff."""
    coco_gt = COCO(gt_json_path)
    preds = json.load(open(pred_json_path))
    preds = sorted(preds, key=lambda d: -d["score"])

    gt_by_img_cat = defaultdict(list)
    n_gt = 0
    for ann in coco_gt.anns.values():
        gt_by_img_cat[(ann["image_id"], ann["category_id"])].append(
            {"bbox": ann["bbox"], "used": False}
        )
        n_gt += 1

    tp_cum = 0
    fp_cum = 0
    best = {"f1": -1.0, "precision": 0.0, "recall": 0.0, "conf_threshold": 0.0}
    for d in preds:
        gts = gt_by_img_cat.get((d["image_id"], d["category_id"]), [])
        best_iou, best_g = 0.0, None
        for g in gts:
            if g["used"]:
                continue
            iouv = _iou_xywh(g["bbox"], d["bbox"])
            if iouv > best_iou:
                best_iou, best_g = iouv, g
        if best_iou >= iou_thresh and best_g is not None:
            best_g["used"] = True
            tp_cum += 1
        else:
            fp_cum += 1
        precision = tp_cum / (tp_cum + fp_cum)
        recall = tp_cum / n_gt if n_gt > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        if f1 > best["f1"]:
            best = {
                "f1": f1,
                "precision": precision,
                "recall": recall,
                "conf_threshold": float(d["score"]),
            }
    return best


def compute_all_metrics(gt_json_path, pred_json_path, per_image_times_sec=None, model_name=None):
    ap_ar = coco_ap_ar(gt_json_path, pred_json_path)
    prf1 = precision_recall_f1(gt_json_path, pred_json_path, iou_thresh=0.5)

    metrics = {
        "model": model_name,
        "mAP50": ap_ar["mAP50"],
        "mAP50_95": ap_ar["mAP50_95"],
        "Precision": prf1["precision"],
        "Recall": prf1["recall"],
        "F1": prf1["f1"],
        "F1_conf_threshold": prf1["conf_threshold"],
        "Recall_small_sign": ap_ar["Recall_small_sign"],
        "_full_coco_stats": ap_ar,
    }
    if per_image_times_sec:
        avg_latency_ms = 1000.0 * sum(per_image_times_sec) / len(per_image_times_sec)
        metrics["Latency_ms"] = avg_latency_ms
        metrics["FPS"] = 1000.0 / avg_latency_ms if avg_latency_ms > 0 else None
    return metrics


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--gt", required=True)
    p.add_argument("--pred", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--model-name", default=None)
    p.add_argument("--times-json", default=None, help="optional json list of per-image seconds")
    args = p.parse_args()

    times = json.load(open(args.times_json)) if args.times_json else None
    m = compute_all_metrics(args.gt, args.pred, per_image_times_sec=times, model_name=args.model_name)
    json.dump(m, open(args.out, "w"), indent=2)
    print(json.dumps(m, indent=2))
