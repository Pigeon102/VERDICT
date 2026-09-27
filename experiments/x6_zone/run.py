"""X6: score predicted zones against the frozen gold set D9 (or any gold file).

    python experiments/x6_zone/run.py --system VERDICT                                  # results/work/*/zones.jsonl
    python experiments/x6_zone/run.py --system VERDICT --work-root results/work --gold data/07_test/d9_gold_zone/gold.jsonl

predictions: zones.jsonl rows written by the `reason` stage (one per regulation candidate, with clip_id,
             sign, start_s, zone, end_type, abstain, confidence), read from <work-root>/*/zones.jsonl or --predictions
gold:        gold.jsonl from scripts/import_annotations.py --x6-gold (regulation, clip_id, sign, zone, clip_end, end_reason)
Matching and scores: verdict.eval.zone_match. Writes metrics.json and per_gold.jsonl.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verdict.eval.zone_match import match, per_gold_rows, score
from verdict.utils.config import REPO_ROOT, load_yaml, project_paths
from verdict.utils.jsonl import read_jsonl, write_jsonl
from verdict.utils.rundir import start_run


def load_predictions(work_root: Path, predictions: str = None):
    if predictions:
        return read_jsonl(predictions)
    rows = []
    for f in sorted(work_root.glob("*/zones.jsonl")):
        for r in read_jsonl(f):
            r.setdefault("clip_id", f.parent.name)
            rows.append(r)
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x6_zone.yaml"))
    ap.add_argument("--gold", default=None, help="default: <config gold>/gold.jsonl")
    ap.add_argument("--work-root", default=None, help="default: results/work")
    ap.add_argument("--predictions", default=None, help="one jsonl with clip_id per row, instead of --work-root")
    ap.add_argument("--system", default="VERDICT")
    ap.add_argument("--gate-m", type=float, default=None, help="max start distance for a match (config match_gate_m)")
    ap.add_argument("--iou-ok", type=float, default=None, help="IoU counted as correct (config iou_ok)")
    ap.add_argument("--results-root", default=None)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    gate = args.gate_m if args.gate_m is not None else cfg.get("match_gate_m", 20.0)
    iou_ok = args.iou_ok if args.iou_ok is not None else cfg.get("iou_ok", 0.5)
    gold_path = Path(args.gold) if args.gold else REPO_ROOT / cfg["gold"] / "gold.jsonl"
    work_root = Path(args.work_root) if args.work_root else project_paths()["results"] / "work"
    golds = read_jsonl(gold_path)
    preds = load_predictions(work_root, args.predictions)
    run = start_run("x6_zone", {**cfg, "system": args.system, "gold": str(gold_path), "match_gate_m": gate,
                                "iou_ok": iou_ok}, args.system, results_root=args.results_root)
    res = match(golds, preds, gate_m=gate)
    metrics = {"system": args.system, **score(res, iou_ok=iou_ok)}
    write_jsonl(run / "per_gold.jsonl", per_gold_rows(res))
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"-> {run}")


if __name__ == "__main__":
    main()
