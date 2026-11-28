"""Accuracy of the junction verdicts of a run against gold-derived candidate labels (verdict.sv.forms rule).

A candidate within TOL_S of a gold zone end -> intersection; strictly inside a gold zone -> not an intersection;
others unlabelled. Reports recall on intersections, specificity on the inside candidates, balanced accuracy.

    python experiments/verdict/junction_check.py --run vlm_perc_text_q4b_val --split val
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

from score import golds_for  # noqa: E402
from verdict.sv.forms import TOL_S  # noqa: E402


def labels_for(cands, zone):
    lab = {}
    for j in cands:
        for g in zone:
            t0, t1 = g["zone"]
            if g["clip_id"] != j["chain"] or t1 is None:
                continue
            if abs(j["t"] - t1) <= TOL_S:
                lab[j["id"]] = "intersection"
            elif t0 + 1.0 < j["t"] < t1 - TOL_S and lab.get(j["id"]) != "intersection":
                lab[j["id"]] = "not"
    return lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--thr", type=float, nargs="*", default=[0.5])
    a = ap.parse_args()
    d = os.path.join("results/verdict", a.run)
    cands = json.load(open(os.path.join(d, "packets.json")))["junction_candidates"]
    pint = {}
    for l in open(os.path.join(d, "raw_junction.jsonl")):
        r = json.loads(l)
        pint[r["id"]] = (r.get("p") or {}).get("intersection", 1.0 if r.get("verdict") == "intersection" else 0.0)
    zone, *_ = golds_for(a.split)
    lab = labels_for(cands, zone)
    pos = [k for k, v in lab.items() if v == "intersection"]
    neg = [k for k, v in lab.items() if v == "not"]
    import math
    ys = [1] * len(pos) + [0] * len(neg)
    ps = [pint.get(k, 0.0) for k in pos] + [pint.get(k, 0.0) for k in neg]
    # AUROC (rank form) and NLL of P(intersection): threshold-free, per candidate; the most sensitive comparison of
    # channels (LATENT_V3_RESEARCH.md); Zone IoU is secondary
    auc = None
    if pos and neg:
        wins = sum((a > b) + 0.5 * (a == b) for a in ps[:len(pos)] for b in ps[len(pos):])
        auc = round(wins / (len(pos) * len(neg)), 4)
    eps = 1e-4
    nll = round(-sum(math.log(max(eps, p if y else 1 - p)) for y, p in zip(ys, ps)) / len(ys), 4) if ys else None
    print(json.dumps({"auroc": auc, "nll": nll, "n": len(ys)}))
    allres = {"auroc": auc, "nll": nll}
    for thr in a.thr:
        tp = sum(pint.get(k, 0) >= thr for k in pos)
        tn = sum(pint.get(k, 0) < thr for k in neg)
        res = {"labelled": len(lab), "pos": len(pos), "neg": len(neg), "unlabelled": len(cands) - len(lab),
               "recall_intersection": round(tp / len(pos), 3) if pos else None,
               "specificity": round(tn / len(neg), 3) if neg else None}
        if pos and neg:
            res["balanced_acc"] = round((tp / len(pos) + tn / len(neg)) / 2, 3)
        allres[thr] = res
        print(thr, json.dumps(res))
    json.dump(allres, open(os.path.join(d, f"junction_check_{a.split}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
