"""Copy the small, reproducibility-relevant files of every run into experiments/verdict/runs/ (tracked by git; results/
is git-ignored). Lets anyone re-score every table without the server.

    python experiments/verdict/export_runs.py

Per run: preds.json, metrics_*.json, config.json, thr.json, cost.json, the raw VLM answers (raw*.jsonl) and packets.json
(perception events and junction candidates). Not copied: images, model weights, caches (hub/, perception/ weights,
frames). Plus the perception quality / timing JSONs and the violation zone list.
"""
from __future__ import annotations

import glob
import os
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "results/verdict")
DST = os.path.join(ROOT, "experiments/verdict/runs")
KEEP = ("preds.json", "config.json", "thr.json", "cost.json", "packets.json", "junction_verdicts.json")
SKIP_DIRS = {"hub", "perception", "violations", "server_logs", "frames_2fps", "_ablation_tmp", "_margin_tmp", "_merge_tmp"}
EXTRA = ["perception/plates_v3.json", "perception/plates_v3_data.json", "perception/timing.json", "perception/vehicles_ft.json",
         "perception/vehicles_ft_train.json", "perception/quality/p7_merge.json", "perception/quality/sample_scores.json",
         "perception/quality/sample/meta.json", "violations/zones.json"]


def main():
    n, size = 0, 0
    for d in sorted(glob.glob(os.path.join(SRC, "*"))):
        name = os.path.basename(d)
        if not os.path.isdir(d) or name in SKIP_DIRS or name.startswith(("_", "smoke")):
            continue
        files = [f for f in os.listdir(d) if f in KEEP or f.startswith(("metrics_", "raw")) and f.endswith((".json", ".jsonl"))]
        if "preds.json" not in files:
            continue
        os.makedirs(os.path.join(DST, name), exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(d, f), os.path.join(DST, name, f))
            size += os.path.getsize(os.path.join(d, f))
        n += 1
    for e in EXTRA:
        src = os.path.join(SRC, e)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(os.path.join(DST, "_extra", e)), exist_ok=True)
            shutil.copy2(src, os.path.join(DST, "_extra", e))
            size += os.path.getsize(src)
    print(f"{n} runs exported to {DST}, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
