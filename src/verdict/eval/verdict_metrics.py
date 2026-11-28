"""Metrics of the VERDICT main experiments (experiments/verdict/METRICS.md, task M1).

Builds on zone_match (one-to-one matching on the chain time axis, Zone IoU, risk-coverage) and adds:
  - matching by sign FAMILY (P.130 and P.131a are one family: same extent kind, and the labels themselves cannot always
    tell them apart at 720p); the exact code is scored separately as code accuracy on matched pairs;
  - end-time error and early / late termination rates;
  - balanced accuracy and MCC for the "applies to ego road" question, with abstentions reported as coverage;
  - relation accuracy (overlap / supplement / override);
  - hallucinated-evidence rate;
  - clip-level bootstrap confidence intervals and a paired bootstrap for comparing two methods on the same items.
"""
from __future__ import annotations

import math
import random
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from verdict.eval.zone_match import match, score

FAMILY = {"P.130": "stop_park", "P.131a": "stop_park", "P.131b": "stop_park", "P.131c": "stop_park",
          "P.127": "speed", "P.102": "entry"}


def family(code: Optional[str]) -> Optional[str]:
    return FAMILY.get(code, code) if code else None


def _with_family(rows: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for r in rows:
        code = r.get("sign") or r.get("detector_sign")
        out.append({**r, "code": code, "sign": family(code)})
    return out


def match_family(golds, preds, gate_s: float = 5.0):
    """zone_match.match on families. Rows keep their exact code in 'code'."""
    return match(_with_family(golds), _with_family(preds), gate_m=gate_s)


def zone_scores(golds, preds, gate_s: float = 5.0, iou_ok: float = 0.5, tol_s: float = 3.0) -> Dict[str, Any]:
    res = match_family(golds, preds, gate_s)
    s = score(res, iou_ok)
    decided = [m for m in res.matches if m.status == "decided"]
    matched = [m for m in res.matches if m.pred is not None]
    s["code_acc_matched"] = (round(sum(m.pred["code"] == m.gold["code"] for m in matched) / len(matched), 4)
                             if matched else None)
    errs = []
    early = late = open_ok = open_n = 0
    for m in decided:
        g1, p1 = m.gold["zone"][1], m.pred["zone"][1]
        if g1 is None:                       # censored gold: correct only if the prediction is open too
            open_n += 1
            open_ok += p1 is None
            continue
        if p1 is None:
            late += 1
            continue
        e = p1 - g1
        errs.append(e)
        early += e < -tol_s
        late += e > tol_s
    nd = len(decided) - open_n
    s.update({
        "end_err_median_abs_s": round(sorted(abs(e) for e in errs)[len(errs) // 2], 3) if errs else None,
        "end_within_tol": round(sum(abs(e) <= tol_s for e in errs) / nd, 4) if nd else None,
        "end_early": round(early / nd, 4) if nd else None,
        "end_late_or_open": round(late / nd, 4) if nd else None,
        "open_correct": f"{open_ok}/{open_n}", "tol_s": tol_s, "gate_s": gate_s,
    })
    return s


def false_zone_rate(nozone: Sequence[Dict[str, Any]], preds: Sequence[Dict[str, Any]], gate_s: float = 5.0
                    ) -> Dict[str, Any]:
    """No-zone golds (P.102, signs that do not govern ego's road) for which a prediction of the same family built a
    zone near the gold pass time."""
    zp = [p for p in _with_family(preds) if p.get("zone") and not p.get("abstain")]
    hit = []
    for g in _with_family(nozone):
        if any(p["clip_id"] == g["clip_id"] and p["sign"] == g["sign"] and p.get("start_s") is not None
               and abs(p["start_s"] - g["start_s"]) <= gate_s for p in zp):
            hit.append(g["key"])
    by: Dict[str, List[int]] = {}
    for g in nozone:
        by.setdefault(g["why"], [0, 0])
        by[g["why"]][1] += 1
        by[g["why"]][0] += g["key"] in hit
    return {"n": len(nozone), "false_zones": len(hit), "rate": round(len(hit) / len(nozone), 4) if nozone else None,
            "by_reason": {k: {"false_zones": a, "n": b} for k, (a, b) in by.items()}, "keys": hit}


def binary_scores(gold: Sequence[str], pred: Sequence[Optional[str]], pos: str = "yes", neg: str = "no"
                  ) -> Dict[str, Any]:
    """Balanced accuracy and MCC over items the method answered (pred in {pos, neg}); coverage = answered / all.
    Gold items outside {pos, neg} (e.g. 'unsure') must be removed by the caller."""
    assert all(g in (pos, neg) for g in gold)
    pairs = [(g, p) for g, p in zip(gold, pred) if p in (pos, neg)]
    tp = sum(g == pos and p == pos for g, p in pairs)
    tn = sum(g == neg and p == neg for g, p in pairs)
    fp = sum(g == neg and p == pos for g, p in pairs)
    fn = sum(g == pos and p == neg for g, p in pairs)
    tpr = tp / (tp + fn) if tp + fn else None
    tnr = tn / (tn + fp) if tn + fp else None
    ba = (tpr + tnr) / 2 if tpr is not None and tnr is not None else None
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = (tp * tn - fp * fn) / den if den else 0.0
    return {"n": len(gold), "answered": len(pairs), "coverage": round(len(pairs) / len(gold), 4) if gold else None,
            "balanced_acc": round(ba, 4) if ba is not None else None, "mcc": round(mcc, 4),
            "tpr": round(tpr, 4) if tpr is not None else None, "tnr": round(tnr, 4) if tnr is not None else None,
            "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn}}


def accuracy(gold: Sequence[Any], pred: Sequence[Any]) -> Dict[str, Any]:
    answered = [(g, p) for g, p in zip(gold, pred) if p is not None]
    return {"n": len(gold), "answered": len(answered),
            "acc_answered": round(sum(g == p for g, p in answered) / len(answered), 4) if answered else None,
            "acc_all": round(sum(g == p for g, p in answered) / len(gold), 4) if gold else None}


def hallucination_rate(outputs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """outputs: {'cited': [ids], 'available': [ids]} per VLM answer. An answer hallucinates when it cites an id that is
    not in its evidence packet."""
    bad = [o for o in outputs if set(o.get("cited") or []) - set(o.get("available") or [])]
    return {"n": len(outputs), "hallucinated": len(bad), "rate": round(len(bad) / len(outputs), 4) if outputs else None}


def clip_of(row: Dict[str, Any]) -> str:
    k = row.get("key") or ""
    return k.split("|")[0] if "|" in k else str(row.get("clip") or row.get("clip_id"))


def bootstrap_ci(items: Sequence[Any], stat: Callable[[List[Any]], Optional[float]], cluster: Callable[[Any], str],
                 n: int = 10000, alpha: float = 0.05, seed: int = 0) -> Dict[str, Any]:
    """Percentile CI of stat(items), resampling clusters (clips) with replacement: items of one clip are correlated
    (same road, same light, signs on one pole), so resampling items would understate the variance."""
    groups: Dict[str, List[Any]] = {}
    for it in items:
        groups.setdefault(cluster(it), []).append(it)
    keys = sorted(groups)
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        sample = [it for k in (rng.choice(keys) for _ in keys) for it in groups[k]]
        v = stat(sample)
        if v is not None:
            vals.append(v)
    vals.sort()
    point = stat(list(items))
    if not vals:
        return {"point": point, "lo": None, "hi": None, "n_boot": 0}
    lo, hi = vals[int(alpha / 2 * len(vals))], vals[min(len(vals) - 1, int((1 - alpha / 2) * len(vals)))]
    return {"point": point, "lo": round(lo, 4), "hi": round(hi, 4), "n_boot": len(vals), "clusters": len(keys)}


def paired_bootstrap(items: Sequence[Any], stat_a: Callable[[List[Any]], Optional[float]],
                     stat_b: Callable[[List[Any]], Optional[float]], cluster: Callable[[Any], str],
                     n: int = 10000, seed: int = 0) -> Dict[str, Any]:
    """Difference stat_a - stat_b on the same resampled clips; p = share of resamples where the sign flips (two-sided)."""
    groups: Dict[str, List[Any]] = {}
    for it in items:
        groups.setdefault(cluster(it), []).append(it)
    keys = sorted(groups)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n):
        sample = [it for k in (rng.choice(keys) for _ in keys) for it in groups[k]]
        a, b = stat_a(sample), stat_b(sample)
        if a is not None and b is not None:
            diffs.append(a - b)
    diffs.sort()
    d0 = (stat_a(list(items)) or 0) - (stat_b(list(items)) or 0)
    if not diffs:
        return {"diff": d0, "lo": None, "hi": None, "p": None}
    p = 2 * min(sum(d <= 0 for d in diffs), sum(d >= 0 for d in diffs)) / len(diffs)
    return {"diff": round(d0, 4), "lo": round(diffs[int(0.025 * len(diffs))], 4),
            "hi": round(diffs[int(0.975 * len(diffs)) - 1], 4), "p": round(min(1.0, p), 4)}
