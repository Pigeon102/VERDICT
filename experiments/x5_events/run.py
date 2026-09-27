"""X5: turn per-frame intersection scores into events and score recall against D6.

--scores holds one <clip>.json per clip: {"frame_step": 6, "scores": [...]}
(written by the feature/model step, TODO). Recall is measured in frames here;
convert to metres through s(t) once X4 is ready.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verdict.eval.metrics import event_recall
from verdict.events.intersection import from_scores
from verdict.utils.config import REPO_ROOT, load_yaml, pipeline_config
from verdict.utils.rundir import start_run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x5_events.yaml"))
    ap.add_argument("--scores", required=True)
    ap.add_argument("--run-name", default=None)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    thr = pipeline_config(args.config)["events"]["intersection_threshold"]
    fps = pipeline_config()["ego_s"]["fps"]
    run = start_run("x5_events", {**cfg, "threshold": thr}, args.run_name)

    recalls = []
    for f in sorted(Path(args.scores).glob("*.json")):
        sc = json.loads(f.read_text(encoding="utf-8"))
        pred = [(e.type, float(e.frame)) for e in from_scores(sc["scores"], sc["frame_step"], [], thr)]
        gold_file = REPO_ROOT / cfg["labels"] / f.stem / "events.json"
        gold = [(g["type"], float(g["frame"])) for g in json.loads(gold_file.read_text(encoding="utf-8"))
                if g["type"] == "intersection"]
        recalls.append(event_recall(pred, gold, window_m=cfg["metric_window_s"] * fps))
    metrics = {"clips": len(recalls), "intersection_recall": sum(recalls) / max(len(recalls), 1)}
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(metrics)


if __name__ == "__main__":
    main()
