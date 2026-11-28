"""Merge the full sign inventory (round 4) into labels/streetview_v3/annotations.

The round-1/2 labels covered only P.102 / P.127 / P.130 / P.131a; the human review flagged "thiếu biển": poles carry
several regulatory signs and only one was labelled. Four Sonnet agents re-inventoried every pole (instructions and raw
per-clip proposals in labels/streetview_v3/inventory/). This script:
  - adds every new sign as a regulation with id s<k> (label_source sonnet-inventory-E), keeping pole / position / side,
    plates, code alternatives and confidence;
  - adds pole / position / side to existing regulations the agents tied to a sign (existing_id);
  - excludes from scoring (review.decision = exclude): lane-level signs (R.411, R.412*, R.415a, future work), codes
    outside the ontology, segment signs without an end that is not censored by the chain end;
  - does NOT apply corrections_to_existing automatically; those are listed in inventory/corrections.json and applied by
    hand in DECISIONS below after checking frames.
Idempotent: s* regulations are rebuilt on every run.

    python scripts/streetview_apply_inventory.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from verdict.ontology.loader import load_ontology  # noqa: E402

ANN = "labels/streetview_v3/annotations"
INV = "labels/streetview_v3/inventory"
LANE = ("R.411", "R.415a") + tuple(f"R.412{c}" for c in "abcdefghijklmnop")


def eol(path):
    """Keep each file's line ending (the repo has both CRLF and LF annotation files) so diffs show real changes."""
    return "\r\n" if os.path.exists(path) and b"\r\n" in open(path, "rb").read(4096) else "\n"


def load_props():
    props = {}
    for f in sorted(glob.glob(os.path.join(INV, "E*", "MOVI*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        props[d.get("clip") or os.path.basename(f)[:-5]] = {**d, "_agent": os.path.basename(os.path.dirname(f))}
    return props


def _frame(x, clip, nframes):
    """A frame the agent gave as {clip, frame} in the next clip -> frame index past the end of this clip (the chain
    time axis is continuous, so chain_time(clip, n_frames + f) is the right time)."""
    if isinstance(x, dict):
        return nframes.get(clip, 0) + x["frame"] if x.get("clip") != clip else x["frame"]
    return x


def to_reg(s, rid, agent, main, kinds, clip=None, nframes=None):
    code = s["code"]
    s = {**s, "pass_frame": _frame(s.get("pass_frame"), clip, nframes or {}),
         "sign_frame": _frame(s.get("sign_frame"), clip, nframes or {})}
    ap = s.get("applies_to_ego_road") or {}
    ext = s.get("extent") or {}
    r = {"id": rid, "sign": code, "sign_frame": s.get("sign_frame"), "frame_start": s.get("pass_frame"),
         "pass_source": "model", "pole": s.get("pole"), "position": s.get("position"), "side": s.get("side"),
         "supplements_observed": s.get("supplements") or [],
         "applies_to_ego_road": {"value": ap.get("value", "unsure"),
                                 "evidence": " | ".join(x for x in (ap.get("reason"), ap.get("evidence")) if x)},
         "code_confidence": s.get("code_confidence", "high"), "code_alt": s.get("code_alt"),
         "confidence": s.get("confidence"), "note": s.get("note"),
         "label_source": "sonnet-inventory-E", "inventory_agent": agent}
    kind = kinds.get(code)
    if ext.get("end"):
        r["end"] = ext["end"]
    if ext.get("junction"):
        r["junction"] = ext["junction"]
        r["ego_maneuver"] = ext.get("ego_maneuver")
    if ext.get("faces"):
        r["faces"] = ext["faces"]
    why = None
    if code in LANE:
        why = "lane-level sign (future work)"
    elif code not in main:
        why = "code not in the ontology"
    elif kind == "segment" and ap.get("value") != "no" and not ext.get("end"):
        why = "segment sign without an end"
    if why:
        r["review"] = {"decision": "exclude", "reason": why, "by": "inventory-merge"}
    if s.get("confidence") == "low" or s.get("code_confidence") == "low" or s.get("pass_frame") is None:
        r["needs_human"] = True
    return r


def main():
    onto = load_ontology("ontology")
    main_codes = set(onto.main_codes())
    kinds = {c: onto.extent_kind(c) for c in main_codes}
    props = load_props()
    meta = json.load(open("results/streetview/bench/video_meta.json"))      # clip -> [fps, n_frames]
    nframes = {c: int(v[1]) for c, v in meta.items()}
    corrections, stats = [], {"new": 0, "tied": 0, "excluded": 0, "needs_human": 0, "dup_warn": []}
    for clip, p in sorted(props.items()):
        f = os.path.join(ANN, clip + ".json")
        ann = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {
            "format": "verdict-annotations/2", "ontology_version": "0.3", "video": {"file": clip + ".mp4"},
            "annotator": "sonnet-inventory-E", "regulations": [], "events": []}
        regs = [r for r in ann["regulations"] if not r["id"].startswith("s")]
        by_id = {r["id"]: r for r in regs}
        k = 0
        for s in p.get("signs", []):
            eid = s.get("existing_id")
            if eid and eid in by_id:
                for key in ("pole", "position", "side"):
                    if s.get(key) is not None:
                        by_id[eid][key] = s[key]
                stats["tied"] += 1
                continue
            # a sign the agent did not tie but that sits next to a label of the same code: often a real second board
            # (gantry per lane, left + right pole), sometimes the same sign twice -> flagged for the human pass
            dup = [r["id"] for r in regs if r["sign"] == s["code"] and s.get("sign_frame") is not None
                   and abs(r["sign_frame"] - s["sign_frame"]) <= 40]
            stats["dup_warn"] += [f"{clip} {s['code']} f{s['sign_frame']} ~ {d}" for d in dup]
            k += 1
            r = to_reg(s, f"s{k}", p["_agent"], main_codes, kinds, clip, nframes)
            if dup:
                r["possible_duplicate_of"] = dup
                r["needs_human"] = True
            regs.append(r)
            stats["new"] += 1
            stats["excluded"] += (r.get("review") or {}).get("decision") == "exclude"
            stats["needs_human"] += bool(r.get("needs_human"))
        for c in p.get("corrections_to_existing", []):
            corrections.append({"clip": clip, "agent": p["_agent"], **c})
        ann["regulations"] = regs
        ann["inventory"] = {k2: p.get(k2) for k2 in ("false_candidates", "other_signs_seen", "notes")}
        nl = eol(f)
        json.dump(ann, open(f, "w", encoding="utf-8", newline=nl), ensure_ascii=False, indent=1)
    cf = os.path.join(INV, "corrections.json")
    json.dump(corrections, open(cf, "w", encoding="utf-8", newline=eol(cf)),
              ensure_ascii=False, indent=1)
    print(json.dumps({**stats, "corrections": len(corrections)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
