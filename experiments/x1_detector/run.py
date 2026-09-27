"""X1: fine-tune the E1 YOLO26-M detector (needs the `train` extra and a GPU)."""
from __future__ import annotations

import argparse

from verdict.utils.config import REPO_ROOT, deep_merge, load_yaml
from verdict.utils.rundir import start_run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x1_detector.yaml"))
    ap.add_argument("--variant", default="x1a_main")
    ap.add_argument("--run-name", default=None)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    var = cfg.get("variants", {}).get(args.variant, {})
    train = deep_merge(cfg["train"], {k: v for k, v in var.items() if k != "data_yaml"})
    data_yaml = var.get("data_yaml", cfg["data_yaml"])
    run = start_run("x1_detector", {**cfg, "variant": args.variant}, args.run_name or args.variant)

    from ultralytics import YOLO

    model = YOLO(str(REPO_ROOT / cfg["init_weights"]))
    model.train(data=str(REPO_ROOT / data_yaml), project=str(run), name="train", exist_ok=True, **train)
    print(f"done -> {run}; export predictions and run verdict.eval.detection.compute for metrics.json")


if __name__ == "__main__":
    main()
