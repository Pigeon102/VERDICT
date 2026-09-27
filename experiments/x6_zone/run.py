"""X6: score predicted zones against the frozen gold set D9.

zones.jsonl: {"regulation", "zone": [s0, s1|null] | null, "abstain": [...], "confidence"}
gold.jsonl:  {"regulation", "zone": [s0, s1|null], "clip_end": metres, "end_reason"}
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

from verdict.eval.metrics import aurc, risk_coverage, zone_iou
from verdict.utils.config import REPO_ROOT, load_yaml
from verdict.utils.jsonl import read_jsonl
from verdict.utils.rundir import start_run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x6_zone.yaml"))
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--system", default="VERDICT")
    ap.add_argument("--iou-ok", type=float, default=0.5)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    gold = {g["regulation"]: g for g in read_jsonl(REPO_ROOT / cfg["gold"] / "gold.jsonl")}
    pred = {p["regulation"]: p for p in read_jsonl(args.predictions)}
    run = start_run("x6_zone", {**cfg, "system": args.system}, args.system)

    ious, conf, correct, reasons = [], [], [], Counter()
    for rid, g in gold.items():
        p = pred.get(rid, {"zone": None, "abstain": ["missing"]})
        if p.get("abstain"):
            reasons.update(p["abstain"])
            continue
        iou = zone_iou(tuple(p["zone"]) if p["zone"] else None, tuple(g["zone"]), g["clip_end"])
        ious.append(iou)
        conf.append(p.get("confidence", 1.0))
        correct.append(iou >= args.iou_ok)
    pts = risk_coverage(conf, correct)
    metrics = {"system": args.system, "n_gold": len(gold), "decided": len(ious),
               "coverage": len(ious) / max(len(gold), 1),
               "mean_zone_iou_decided": sum(ious) / max(len(ious), 1),
               "aurc": aurc(pts), "abstain_reasons": dict(reasons)}
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(metrics)


if __name__ == "__main__":
    main()
