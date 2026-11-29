"""Per-run threshold for P(intersection), chosen on VAL, then applied unchanged to test (AUDIT B4).

A fixed threshold is wrong across models: LoRA-tuned models are far more confident than the zero-shot model
(0.15 was chosen for zero-shot v3; on hub_enc_rb it calls every candidate an intersection). Criterion: balanced accuracy
of the junction verdicts against the gold-derived candidate labels on val (35 labelled candidates; more stable than
Zone IoU on 23 zones, and not the final metric). Ties -> the higher threshold.

    python experiments/verdict/select_thr.py --run hub_text_rb2      # reads results/verdict/<run>_val/
Writes results/verdict/<run>_val/thr.json {"thr", "grid"} and re-assembles <run>_val/preds.json at that threshold.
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

from junction_check import labels_for  # noqa: E402
from score import golds_for  # noqa: E402

GRID = [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]


def reassemble(d, events, cands, thr):
    import run_vlm_perception as RV
    from verdict.sv import vlm_window as W
    sign_forms = {}
    for l in open(os.path.join(d, "raw_sign.jsonl")):
        r = json.loads(l)
        sign_forms[r["id"]] = W.parse_json(r["answer"]) or {}
    pint = {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(d, "raw_junction.jsonl"))}
    preds = RV.assemble(events, sign_forms, RV.junction_events(cands, pint, thr), d)
    json.dump(preds, open(os.path.join(d, "preds.json"), "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="run name; reads <run>_val (or the run dir itself with --dir)")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--hub_packets", default="results/verdict/hub/val/packets.json")
    ap.add_argument("--apply_test", default=None, help="test run dir: re-assemble it with the threshold chosen on val")
    ap.add_argument("--mode", choices=["val", "prior"], default="val",
                    help="prior = label-free: threshold at the quantile that calls the TRAIN intersection rate of this "
                         "run's own candidates (primary protocol from 29/11, chosen before any final hub test result)")
    ap.add_argument("--dir_any", default=None, help="with --mode prior: the run dir to re-assemble (val or test)")
    ap.add_argument("--rate", type=float, default=None,
                    help="prior rate override, computed on TRAIN for the run's candidate type (uniform candidates: "
                         "0.1318, LOG 29/11); default: rate of the segmentation candidates on train")
    a = ap.parse_args()
    if a.mode == "prior":
        d = a.dir_any
        tr = [json.loads(l) for l in open("results/verdict/hub/train/samples.jsonl")]
        lab = [s["target"] for s in tr if s["kind"] == "junction" and s["target"] is not None]
        rate = a.rate if a.rate is not None else sum(t == "intersection" for t in lab) / len(lab)
        ps = sorted((json.loads(l)["p"].get("intersection", 0.0) for l in open(os.path.join(d, "raw_junction.jsonl"))),
                    reverse=True)
        k = max(1, int(round(rate * len(ps))))
        thr = ps[k - 1]
        # split from the directory name: "<run>_test", "<run>_test_null", "<run>_test_v3", ... (a suffix check
        # misread "_test_null" as val and re-assembled it with the val events: fixed 29/11)
        split = "test" if "_test" in os.path.basename(d.rstrip("/")) else "val"
        own = os.path.join(d, "packets.json")
        pk = json.load(open(own))
        if "events" not in pk:
            pk = json.load(open(f"results/verdict/hub/{split}/packets.json"))
        reassemble(d, pk["events"], pk["junction_candidates"], thr)
        json.dump({"thr": thr, "mode": "prior", "train_rate": round(rate, 4), "k": k, "n": len(ps)},
                  open(os.path.join(d, "thr.json"), "w"), indent=1)
        print(d, "prior-matched thr", round(thr, 4), "rate", round(rate, 3), f"{k}/{len(ps)}")
        return
    if a.apply_test:
        d = a.dir or os.path.join("results/verdict", f"{a.run}_val")
        thr = json.load(open(os.path.join(d, "thr.json")))["thr"]
        own = os.path.join(a.apply_test, "packets.json")
        pk = json.load(open(own))
        if "events" not in pk:                     # hub runs keep events in the shared hub packets
            pk = json.load(open("results/verdict/hub/test/packets.json"))
        reassemble(a.apply_test, pk["events"], pk["junction_candidates"], thr)
        json.dump({"thr": thr, "chosen_on": d}, open(os.path.join(a.apply_test, "thr.json"), "w"), indent=1)
        print(a.apply_test, "re-assembled at val threshold", thr)
        return
    d = a.dir or os.path.join("results/verdict", f"{a.run}_val")
    own = os.path.join(d, "packets.json")
    pk = json.load(open(own)) if os.path.exists(own) else {}
    if "events" not in pk:                         # hub runs: events live in the shared hub packets
        pk = json.load(open(a.hub_packets))
    cands = pk["junction_candidates"]
    pint = {json.loads(l)["id"]: json.loads(l)["p"].get("intersection", 0.0)
            for l in open(os.path.join(d, "raw_junction.jsonl"))}
    zone, *_ = golds_for("val")
    lab = labels_for(cands, zone)
    pos = [k for k, v in lab.items() if v == "intersection"]
    neg = [k for k, v in lab.items() if v == "not"]
    grid = {}
    for t in GRID:
        tpr = sum(pint.get(k, 0) >= t for k in pos) / len(pos)
        tnr = sum(pint.get(k, 0) < t for k in neg) / len(neg)
        grid[t] = round((tpr + tnr) / 2, 4)
    best = max(GRID, key=lambda t: (grid[t], t))
    json.dump({"thr": best, "criterion": "junction balanced accuracy on val", "grid": grid},
              open(os.path.join(d, "thr.json"), "w"), indent=1)
    reassemble(d, pk["events"], cands, best)
    print(a.run, "thr", best, "BA", grid[best])


if __name__ == "__main__":
    main()
