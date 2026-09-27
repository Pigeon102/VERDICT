"""Match predicted regulations to gold regulations (X6) and score the zones.

Matching, per clip:
    * a prediction can only match a gold regulation with the SAME sign code (a wrong code is one false
      positive plus one miss, never a match); a candidate without a usable IR uses the detector's top-1
      code (`detector_sign`) and, when matched, counts as abstained;
    * cost = |start_s(pred) - start_s(gold)| on the s axis; both come from the clip's ego_s.csv, so they
      are directly comparable; pairs farther apart than `gate_m` cannot match;
    * the assignment minimises the total cost (exact search: a clip holds only a few regulations of one
      code; greedy "closest pair first" can be worse when two signs of a code are close together).

Scores (gold-centric unless said otherwise):
    status per gold    missed (no prediction matched) | abstained (matched, no zone) | decided
    coverage           decided / n_gold
    zone_iou_decided   mean IoU over decided golds
    zone_iou_e2e       mean IoU over all golds (missed and abstained count 0)
    end_type_acc       decided golds whose end type (event type, "open" or "length") equals the gold reason
    precision/recall   of regulations: matched / n_pred, matched / n_gold
    risk-coverage      over decided golds ranked by prediction confidence; correct = IoU >= iou_ok
"""
from __future__ import annotations

import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from verdict.eval.metrics import aurc, risk_coverage, zone_iou

OPEN_TYPES = ("open", "video_end")


@dataclass
class Match:
    gold: Dict[str, Any]
    pred: Optional[Dict[str, Any]]
    distance_m: Optional[float] = None

    @property
    def status(self) -> str:
        if self.pred is None:
            return "missed"
        if self.pred.get("zone") is None or self.pred.get("abstain"):
            return "abstained"
        return "decided"


@dataclass
class MatchResult:
    matches: List[Match] = field(default_factory=list)
    false_positives: List[Dict[str, Any]] = field(default_factory=list)


def _start(row: Dict[str, Any]) -> Optional[float]:
    if row.get("start_s") is not None:
        return float(row["start_s"])
    z = row.get("zone")
    return float(z[0]) if z else None


def _assign(golds: List[Dict], preds: List[Dict], gate_m: float) -> List[Tuple[int, int, float]]:
    """Assignment within the gate that maximises the number of matches, then minimises the total distance.
    Exact search over all injections of the smaller side (<= 5 items); greedy beyond that."""
    cost = {}
    for i, g in enumerate(golds):
        for j, p in enumerate(preds):
            sg, sp = _start(g), _start(p)
            if sg is not None and sp is not None and abs(sg - sp) <= gate_m:
                cost[i, j] = abs(sg - sp)
    if not cost:
        return []
    best: Tuple[int, float, List[Tuple[int, int, float]]] = (-1, 0.0, [])
    small, large, flip = (golds, preds, False) if len(golds) <= len(preds) else (preds, golds, True)
    if len(small) > 5:        # P(n+k, k) grows fast; > 5 signs of one code in one clip is not expected -> greedy
        pairs, used_i, used_j = [], set(), set()
        for (i, j), c in sorted(cost.items(), key=lambda x: x[1]):
            if i not in used_i and j not in used_j:
                pairs.append((i, j, c)); used_i.add(i); used_j.add(j)
        return pairs
    idx_large = list(range(len(large))) + [None] * len(small)
    for perm in itertools.permutations(idx_large, len(small)):
        pairs = []
        for a, b in enumerate(perm):
            if b is None:
                continue
            i, j = (b, a) if flip else (a, b)
            if (i, j) in cost:
                pairs.append((i, j, cost[i, j]))
        n, total = len(pairs), sum(c for _, _, c in pairs)
        if n > best[0] or (n == best[0] and total < best[1]):
            best = (n, total, pairs)
    return best[2]


def match(golds: Sequence[Dict[str, Any]], preds: Sequence[Dict[str, Any]], gate_m: float = 20.0) -> MatchResult:
    """golds / preds: rows with clip_id, sign, start_s (or zone[0]); preds also zone, abstain, end_type."""
    res = MatchResult()
    groups_g: Dict[Tuple[str, str], List[Dict]] = defaultdict(list)
    groups_p: Dict[Tuple[str, str], List[Dict]] = defaultdict(list)
    for g in golds:
        groups_g[(g["clip_id"], g["sign"])].append(g)
    for p in preds:
        # a candidate without a usable IR still matches on the detector's top-1 code, so a sign the system saw
        # but abstained on counts as "abstained", not as a miss plus a false positive
        code = p.get("sign") or p.get("detector_sign")
        if code is None:
            res.false_positives.append(p)
            continue
        groups_p[(p["clip_id"], code)].append(p)
    for key in sorted(set(groups_g) | set(groups_p)):
        gs, ps = groups_g.get(key, []), groups_p.get(key, [])
        pairs = _assign(gs, ps, gate_m)
        mg = {i: (j, c) for i, j, c in pairs}
        mp = {j for _, j, _ in pairs}
        for i, g in enumerate(gs):
            if i in mg:
                j, c = mg[i]
                res.matches.append(Match(g, ps[j], round(c, 3)))
            else:
                res.matches.append(Match(g, None))
        res.false_positives += [p for j, p in enumerate(ps) if j not in mp]
    return res


def _gold_end_type(g: Dict[str, Any]) -> Optional[str]:
    if g.get("zone") and g["zone"][1] is None:
        return "open"
    return g.get("end_reason")


def _pred_end_type(p: Dict[str, Any]) -> Optional[str]:
    t = p.get("end_type")
    return "open" if t in OPEN_TYPES else t


def score(result: MatchResult, iou_ok: float = 0.5) -> Dict[str, Any]:
    ms = result.matches
    n_gold = len(ms)
    matched = [m for m in ms if m.pred is not None]
    decided = [m for m in ms if m.status == "decided"]
    n_pred = len(matched) + len(result.false_positives)
    ious = []
    for m in decided:
        z = m.pred["zone"]
        ious.append(zone_iou((z[0], z[1]), (m.gold["zone"][0], m.gold["zone"][1]), m.gold["clip_end"]))
    end_known = [(m, _gold_end_type(m.gold)) for m in decided if _gold_end_type(m.gold) is not None]
    end_ok = sum(_pred_end_type(m.pred) == t for m, t in end_known)
    conf = [float(m.pred.get("confidence") if m.pred.get("confidence") is not None else 1.0) for m in decided]
    pts = risk_coverage(conf, [iou >= iou_ok for iou in ious]) if decided else []
    abstain = Counter(r for m in ms if m.status == "abstained" for r in (m.pred.get("abstain") or ["no_zone"]))
    status = Counter(m.status for m in ms)
    return {
        "n_gold": n_gold, "n_pred": n_pred, "matched": len(matched),
        "missed": status["missed"], "abstained": status["abstained"], "decided": status["decided"],
        "false_positives": len(result.false_positives),
        "precision": round(len(matched) / n_pred, 4) if n_pred else None,
        "recall": round(len(matched) / n_gold, 4) if n_gold else None,
        "coverage": round(len(decided) / n_gold, 4) if n_gold else None,
        "zone_iou_decided": round(sum(ious) / len(ious), 4) if ious else None,
        "zone_iou_e2e": round(sum(ious) / n_gold, 4) if n_gold else None,
        "correct_at_iou": round(sum(i >= iou_ok for i in ious) / n_gold, 4) if n_gold else None,
        "end_type_acc": round(end_ok / len(end_known), 4) if end_known else None,
        "end_type_evaluated": len(end_known),
        "aurc": round(aurc(pts), 4) if pts else None,
        "iou_ok": iou_ok,
        "abstain_reasons": dict(abstain),
        "confidence_missing": sum(m.pred.get("confidence") is None for m in decided),
    }


def per_gold_rows(result: MatchResult) -> List[Dict[str, Any]]:
    """Flat table for inspection: one row per gold + one per false positive."""
    rows = []
    for m in result.matches:
        g, p = m.gold, m.pred or {}
        iou = None
        if m.status == "decided":
            iou = round(zone_iou(tuple(p["zone"]), tuple(g["zone"]), g["clip_end"]), 4)
        rows.append({"clip_id": g["clip_id"], "gold": g.get("regulation"), "sign": g["sign"], "status": m.status,
                     "pred": p.get("regulation"), "distance_m": m.distance_m, "gold_zone": g["zone"],
                     "pred_zone": p.get("zone"), "iou": iou, "gold_end": _gold_end_type(g),
                     "pred_end": _pred_end_type(p) if p else None, "abstain": p.get("abstain")})
    for p in result.false_positives:
        rows.append({"clip_id": p.get("clip_id"), "gold": None, "sign": p.get("sign"), "status": "false_positive",
                     "pred": p.get("regulation"), "pred_zone": p.get("zone"), "abstain": p.get("abstain")})
    return rows
