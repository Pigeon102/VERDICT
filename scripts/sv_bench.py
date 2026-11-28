"""Streetview benchmark: sign events from detector tracks, baseline zones, scoring on the chain time axis.

    python scripts/sv_bench.py events      # detector tracks -> results/streetview/bench/sign_events.json
    python scripts/sv_bench.py z0          # Z0 predictions (zone = while the sign is visible)
    python scripts/sv_bench.py z1          # Z1: pass -> next junction event (scripts/sv_junctions.py), every sign
    python scripts/sv_bench.py b0          # B0: Z1 + QCVN rules (P.102 has no zone), no VLM
    python scripts/sv_bench.py score M...  # score results/streetview/bench/pred_<M>.json for each method M

Sign events (shared by every method that uses perception):
    tracks of P.102 / P.127 / P.130 / P.131a with score >= --min_score and >= 2 detections; fragments of one sign
    (same code, gap <= 2 s) are merged; pass_t = last frame seen + PASS_OFFSET frames (median offset between
    'sign leaves the image' and the human pass frame, labels/streetview_v3/REVIEW_NHAN.md).
Prediction rows (zone_match format): {"clip_id": chain, "sign", "start_s": pass_t, "zone": [t0, t1] | null,
    "end_type", "confidence", "abstain"}; t in seconds on the chain axis, t1 None = open.
Scoring: golds from verdict.eval.streetview; predictions within the gate of an excluded / unsure gold are dropped.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from streetview_tracks_vs_labels import IN_SCOPE, build_tracks  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402
from verdict.eval.zone_match import match, per_gold_rows, score  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402

OUT = "results/streetview/bench"
LABELS = "labels/streetview_v3/annotations"
PASS_OFFSET = 28          # frames
GATE_S = 5.0


def _index():
    cfg = sv.load_config("configs/datasets/streetview.yaml")
    meta_f = os.path.join(OUT, "video_meta.json")
    if os.path.exists(meta_f):
        meta = {k: tuple(v) for k, v in json.load(open(meta_f)).items()}
    else:
        meta = sv.probe_videos(cfg)
        os.makedirs(OUT, exist_ok=True)
        json.dump(meta, open(meta_f, "w"), indent=0)
    return cfg, sv.build_index(cfg, meta)


def golds():
    onto = load_ontology("ontology")
    cfg, (idx, tot) = _index()
    labels = sv.load_labels(LABELS, idx, {c: onto.extent_kind(c) for c in onto.main_codes()})
    zone, nozone, unsure = sv.gold_rows(labels, tot)
    ignore = unsure + [{"clip_id": r["chain"], "sign": r["sign"], "start_s": r["pass_t"], "key": r["key"]}
                       for r in labels if r.get("decision", "keep") != "keep"]
    return zone, nozone, ignore, idx


def cmd_events(a):
    cmap = load_ontology("ontology").class_map()
    cfg, (idx, _) = _index()
    events = []
    for clip, pos in sorted(idx.items(), key=lambda kv: (kv[1].chain, kv[1].order)):
        f = os.path.join(a.dets, clip + ".jsonl")
        if not os.path.exists(f):
            continue
        tr = [t for t in build_tracks(f, cmap) if t["code"] in IN_SCOPE and t["score"] >= a.min_score and t["n"] >= 2]
        tr.sort(key=lambda t: (t["code"], t["first"]))
        merged = []
        for t in tr:
            m = merged[-1] if merged else None
            if m and m["code"] == t["code"] and (t["first"] - m["last"]) / pos.fps <= 2.0:
                m["last"] = max(m["last"], t["last"]); m["score"] = max(m["score"], t["score"]); m["n"] += t["n"]
            else:
                merged.append({k: t[k] for k in ("code", "first", "last", "score", "n")})
        for m in merged:
            events.append({"clip": clip, "chain": pos.chain, "code": m["code"], "score": m["score"], "n": m["n"],
                           "first_f": m["first"], "last_f": m["last"],
                           "first_t": sv.chain_time(idx, clip, m["first"]), "last_t": sv.chain_time(idx, clip, m["last"]),
                           "pass_t": sv.chain_time(idx, clip, m["last"] + PASS_OFFSET)})
    os.makedirs(OUT, exist_ok=True)
    json.dump(events, open(os.path.join(OUT, "sign_events.json"), "w"), indent=0)
    print(len(events), "sign events", {c: sum(e["code"] == c for e in events) for c in IN_SCOPE})


def cmd_z0(a):
    ev = json.load(open(os.path.join(OUT, "sign_events.json")))
    preds = [{"clip_id": e["chain"], "sign": e["code"], "start_s": e["pass_t"], "zone": [e["first_t"], e["pass_t"]],
              "end_type": "sign_not_visible", "confidence": e["score"]} for e in ev]
    json.dump(preds, open(os.path.join(OUT, "pred_Z0.json"), "w"), indent=0)
    print(len(preds), "Z0 predictions")


def _next_junction(chain, t, junc, after=1.0):
    nxt = [e["t"] for e in junc if e["chain"] == chain and e["t"] > t + after]
    return min(nxt) if nxt else None


def _zone_preds(rules):
    ev = json.load(open(os.path.join(OUT, "sign_events.json")))
    junc = json.load(open(os.path.join(OUT, "junction_events.json")))
    preds = []
    for e in ev:
        p = {"clip_id": e["chain"], "sign": e["code"], "start_s": e["pass_t"], "confidence": e["score"]}
        if rules and e["code"] == "P.102":            # QCVN: road_entry sign, no zone along ego's road
            preds.append({**p, "zone": None, "end_type": "road_entry"})
            continue
        t1 = _next_junction(e["chain"], e["pass_t"], junc)
        preds.append({**p, "zone": [e["pass_t"], t1], "end_type": "intersection" if t1 is not None else "open"})
    return preds


def cmd_z1(a):
    """Z1: every detected sign opens a zone from the pass to the next junction event (no sign semantics)."""
    preds = _zone_preds(rules=False)
    json.dump(preds, open(os.path.join(OUT, "pred_Z1.json"), "w"), indent=0)
    print(len(preds), "Z1 predictions")


def cmd_b0(a):
    """B0: perception + QCVN rules, no VLM: P.102 has no zone; segment signs run from the pass to the next junction."""
    preds = _zone_preds(rules=True)
    json.dump(preds, open(os.path.join(OUT, "pred_B0.json"), "w"), indent=0)
    print(len(preds), "B0 predictions")


def drop_ignored(preds, ignore):
    return [p for p in preds if not any(p["clip_id"] == g["clip_id"] and p.get("sign") == g["sign"]
                                        and abs(p["start_s"] - g["start_s"]) <= GATE_S for g in ignore)]


def cmd_score(a):
    zone, nozone, ignore, _ = golds()
    table = {}
    for m in a.methods:
        preds = drop_ignored(json.load(open(os.path.join(OUT, f"pred_{m}.json"))), ignore)
        zp = [p for p in preds if p.get("sign") != "P.102"] if not a.keep_p102 else preds
        res = match(zone, zp, gate_m=GATE_S)
        s = score(res)
        fz = sv.false_zones(nozone, preds, gate_s=GATE_S)
        table[m] = {**{k: s[k] for k in ("n_gold", "n_pred", "recall", "precision", "coverage", "zone_iou_decided",
                                          "zone_iou_e2e", "correct_at_iou", "end_type_acc", "aurc")},
                    "false_zones": fz["false_zones"], "nozone_n": fz["n"], "false_zones_by_reason": fz["by_reason"],
                    "extra_zones": s["false_positives"]}
        json.dump(per_gold_rows(res), open(os.path.join(OUT, f"rows_{m}.json"), "w"), indent=0, default=str)
    json.dump(table, open(os.path.join(OUT, "table.json"), "w"), indent=1)
    print(json.dumps(table, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("events"); e.add_argument("--dets", default="results/streetview/dets_gpu")
    e.add_argument("--min_score", type=float, default=0.25)
    sub.add_parser("z0"); sub.add_parser("z1"); sub.add_parser("b0")
    s = sub.add_parser("score"); s.add_argument("methods", nargs="+"); s.add_argument("--keep_p102", action="store_true")
    a = ap.parse_args()
    {"events": cmd_events, "z0": cmd_z0, "z1": cmd_z1, "b0": cmd_b0, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
