"""Metrics for X2-X6 (detection metrics for X1 live in verdict.eval.detection).

    cer              character error rate of OCR (X2)
    event_recall     events matched to gold within a +- window on the s axis (X5)
    rule_prf         precision / recall / F1 of extracted rules, MapDR-style matching (X3)
    zone_iou         1-D IoU of predicted vs gold zone on the s axis (X6)
    risk_coverage    error rate among decided items as the confidence threshold rises (X3/X6)
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(pred: str, gold: str) -> float:
    if not gold:
        return 0.0 if not pred else 1.0
    return edit_distance(pred, gold) / len(gold)


def event_recall(pred: Sequence[Tuple[str, float]], gold: Sequence[Tuple[str, float]], window_m: float = 10.0) -> float:
    """(type, s) pairs; a gold event is found if a same-type prediction lies within window_m."""
    if not gold:
        return 1.0
    used = set()
    hit = 0
    for gt, gs in gold:
        best = None
        for i, (pt, ps) in enumerate(pred):
            if i in used or pt != gt or abs(ps - gs) > window_m:
                continue
            if best is None or abs(ps - gs) < abs(pred[best][1] - gs):
                best = i
        if best is not None:
            used.add(best)
            hit += 1
    return hit / len(gold)


def rule_key(rule: Dict) -> tuple:
    """Fields a predicted rule must match exactly to count as correct."""
    return (rule.get("sign"), rule.get("end_type"), tuple(sorted((rule.get("condition") or {}).items())))


def rule_prf(pred: List[Dict], gold: List[Dict]) -> Dict[str, float]:
    pk = [rule_key(r) for r in pred]
    gk = [rule_key(r) for r in gold]
    remaining = list(gk)
    tp = 0
    for k in pk:
        if k in remaining:
            remaining.remove(k)
            tp += 1
    p = tp / len(pk) if pk else 0.0
    r = tp / len(gk) if gk else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": p, "recall": r, "f1": f1, "tp": tp, "n_pred": len(pk), "n_gold": len(gk)}


def zone_iou(pred: Optional[Tuple[float, Optional[float]]], gold: Tuple[float, Optional[float]],
             clip_end: float) -> float:
    """1-D IoU; an open end (None) extends to clip_end."""
    if pred is None:
        return 0.0
    p0, p1 = pred[0], pred[1] if pred[1] is not None else clip_end
    g0, g1 = gold[0], gold[1] if gold[1] is not None else clip_end
    inter = max(0.0, min(p1, g1) - max(p0, g0))
    union = max(p1, g1) - min(p0, g0)
    return inter / union if union > 0 else 0.0


def risk_coverage(conf: Sequence[float], correct: Sequence[bool]) -> List[Tuple[float, float]]:
    """(coverage, risk) points, sweeping the threshold over sorted confidences."""
    order = sorted(range(len(conf)), key=lambda i: -conf[i])
    pts, errors = [], 0
    for n, i in enumerate(order, 1):
        errors += not correct[i]
        pts.append((n / len(order), errors / n))
    return pts


def aurc(points: Sequence[Tuple[float, float]]) -> float:
    """Area under the risk-coverage curve (lower is better)."""
    return sum(r for _, r in points) / len(points) if points else 0.0
