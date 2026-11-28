"""Target forms from the gold labels, for training the VLM channels (LoRA text control and latent hub, PLAN.md §6 #3).

For a perception sign event matched to a gold regulation (same family, pass within GATE_S):
    governs_my_road   gold applies (yes / no; unsure gold -> not used for training)
    junctions         a candidate within TOL_S of the gold end -> "intersection"; a candidate strictly inside the gold
                      zone (after pass + 1 s, before end - TOL_S) -> "none" (the zone ends at the FIRST intersection, so
                      nothing inside it is one); other candidates are left out of the target
    end_event         the candidate closest to the gold end within TOL_S; "open" if the gold zone is censored; when no
                      candidate lies near the gold end the event is "unknown" (perception missed it)
P.102 and not-ego signs: governs as labelled, no junction verdicts, end_event "open" is not asked (no zone).
Events matched to no gold are not used (no target).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from verdict.eval.verdict_metrics import family

GATE_S, TOL_S = 5.0, 3.0


def match_event(e: Dict[str, Any], labels: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    best = None
    for r in labels:
        if r["chain"] != e["chain"] or family(r["sign"]) != family(e["code"]) or r["pass_t"] is None:
            continue
        d = abs(r["pass_t"] - e["pass_t"])
        if d <= GATE_S and (best is None or d < best[0]):
            best = (d, r)
    return best[1] if best else None


def gold_form(e: Dict[str, Any], cands: List[Dict[str, Any]], gold: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if gold["applies"] not in ("yes", "no"):
        return None
    form: Dict[str, Any] = {"code": gold["sign"], "governs_my_road": gold["applies"], "junctions": {},
                            "evidence": [e["id"]]}
    zoned = gold["zone_kind"] == "segment" and gold["applies"] == "yes"
    if not zoned:
        form["end_event"] = "open"
        return form
    t0, t1 = gold["pass_t"], gold["end_t"]
    if t1 is None:
        form["end_event"] = "open"
        return form
    near = [j for j in cands if abs(j["t"] - t1) <= TOL_S]
    for j in cands:
        if abs(j["t"] - t1) <= TOL_S:
            form["junctions"][j["id"]] = "intersection"
        elif t0 + 1.0 < j["t"] < t1 - TOL_S:
            form["junctions"][j["id"]] = "none"
    if near:
        best = min(near, key=lambda j: abs(j["t"] - t1))
        form["end_event"] = best["id"]
        form["evidence"].append(best["id"])
    else:
        form["end_event"] = "unknown"
    return form
