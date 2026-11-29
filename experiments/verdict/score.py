"""Score one run (results/verdict/<run>/preds.json) on a split, with clip-bootstrap CIs.

    python experiments/verdict/score.py --run vlm_alone_onto_q4b_val --split val [--boot 2000]

Writes results/verdict/<run>/metrics_<split>.json. Gold: labels/streetview_v3 (verdict.eval.streetview), paper scope only
(P.130 / P.131a / P.127 zones; P.102 and not-ego signs as no-zone golds). See experiments/verdict/METRICS.md.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import yaml  # noqa: E402

import sv_bench as B  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402
from verdict.eval import verdict_metrics as vm  # noqa: E402
from verdict.eval.zone_match import match  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402

SCOPE = ("P.130", "P.131a", "P.127", "P.102")
GATE_S = 5.0


def golds_for(split):
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    clips = set(splits[split])
    onto = load_ontology("ontology")
    _, (idx, tot) = B._index()
    labels = [r for r in sv.load_labels(B.LABELS, idx, {c: onto.extent_kind(c) for c in onto.main_codes()})
              if r["clip"] in clips]
    zone, nozone, unsure = sv.gold_rows(labels, tot)
    zone = [g for g in zone if g["sign"] in SCOPE]
    nozone = [g for g in nozone if g["sign"] in SCOPE]
    ignore = [g for g in unsure if g["sign"] in SCOPE] + [
        {"clip_id": r["chain"], "sign": r["sign"], "start_s": r["pass_t"], "key": r["key"]}
        for r in labels if r.get("decision", "keep") != "keep" and r["sign"] in SCOPE]
    applies = [{"clip_id": r["chain"], "sign": r["sign"], "start_s": r["pass_t"], "key": r["key"],
                "applies": r["applies"]} for r in labels
               if r["decision"] == "keep" and r["sign"] in SCOPE and r["applies"] in ("yes", "no")]
    t_lo = min(idx[c].t0 for c in clips)
    t_hi = max(idx[c].t0 + idx[c].duration for c in clips)
    return zone, nozone, ignore, applies, (t_lo, t_hi)


def drop_ignored(preds, ignore, keep=()):
    """Remove predictions that fall on an excluded gold (unsure / duplicate / not a sign), so they are not counted as
    false positives. A prediction that also lies on a VALID gold of the same family (`keep`: zone and no-zone golds) is
    kept: a duplicate entry on the same pole must not delete the prediction of the real sign (bug found 30/11 when the
    round-4 review marked duplicates at the same instant as kept signs: MOVI1584 r1/r2, MOVI1581 m2, MOVI1582 s6)."""
    fam = vm.family

    def near(p, gs):
        return any(p["clip_id"] == g["clip_id"] and fam(p.get("sign")) == fam(g["sign"])
                   and p.get("start_s") is not None and abs(p["start_s"] - g["start_s"]) <= GATE_S for g in gs)
    return [p for p in preds if not near(p, ignore) or near(p, keep)]


def applies_pairs(applies, preds):
    res = match(vm._with_family(applies), vm._with_family(preds), gate_m=GATE_S)
    out = []
    for m in res.matches:
        p = m.pred.get("applies") if m.pred else None
        out.append({"key": m.gold["key"], "gold": m.gold["applies"], "pred": p if p in ("yes", "no") else None})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--gate", type=float, default=5.0, help="matching gate in s (sensitivity analysis: 15)")
    a = ap.parse_args()
    global GATE_S
    GATE_S = a.gate
    d = os.path.join("results/verdict", a.run)
    zone, nozone, ignore, applies, (t_lo, t_hi) = golds_for(a.split)
    preds = [p for p in json.load(open(os.path.join(d, "preds.json")))
             if p.get("start_s") is not None and t_lo - GATE_S <= p["start_s"] <= t_hi + GATE_S]
    preds = [p for p in preds if p.get("sign") in SCOPE]
    preds = drop_ignored(preds, ignore, keep=zone + nozone)
    zp = [p for p in preds if p.get("sign") != "P.102"]
    zs = vm.zone_scores(zone, zp, gate_s=GATE_S)
    fz = vm.false_zone_rate(nozone, preds, gate_s=GATE_S)
    ap_pairs = applies_pairs(applies, preds)
    bs = vm.binary_scores([x["gold"] for x in ap_pairs], [x["pred"] for x in ap_pairs])

    # per-gold rows for bootstrap
    res = vm.match_family(zone, zp, GATE_S)
    from verdict.eval.metrics import zone_iou
    rows = []
    for m in res.matches:
        iou = 0.0
        if m.status == "decided":
            z = m.pred["zone"]
            iou = zone_iou((z[0], z[1]), (m.gold["zone"][0], m.gold["zone"][1]), m.gold["clip_end"])
        rows.append({"key": m.gold["key"], "iou": iou, "found": m.pred is not None})
    ci = {}
    if rows and a.boot:
        ci["zone_iou_e2e"] = vm.bootstrap_ci(rows, lambda xs: sum(x["iou"] for x in xs) / len(xs), vm.clip_of, a.boot)
        ci["correct_at_iou"] = vm.bootstrap_ci(rows, lambda xs: sum(x["iou"] >= 0.5 for x in xs) / len(xs), vm.clip_of,
                                               a.boot)
        ci["recall"] = vm.bootstrap_ci(rows, lambda xs: sum(x["found"] for x in xs) / len(xs), vm.clip_of, a.boot)

        def ba(xs):
            r = vm.binary_scores([x["gold"] for x in xs], [x["pred"] for x in xs])
            return r["balanced_acc"]
        ci["applies_balanced_acc"] = vm.bootstrap_ci(ap_pairs, ba, vm.clip_of, a.boot)
    out = {"run": a.run, "split": a.split, "n_preds_in_split": len(preds), "zone": zs, "false_zones": fz,
           "applies": bs, "ci95": ci}
    out["gate_s"] = GATE_S
    suffix = "" if GATE_S == 5.0 else f"_gate{int(GATE_S)}"
    json.dump(out, open(os.path.join(d, f"metrics_{a.split}{suffix}.json"), "w"), indent=1)
    keys = ["n_gold", "n_pred", "recall", "precision", "zone_iou_decided", "zone_iou_e2e", "correct_at_iou",
            "end_within_tol", "end_early", "code_acc_matched"]
    print(json.dumps({k: zs.get(k) for k in keys}), "| false_zones", f"{fz['false_zones']}/{fz['n']}",
          "| applies BA", bs["balanced_acc"], "MCC", bs["mcc"], "cov", bs["coverage"])


if __name__ == "__main__":
    main()
