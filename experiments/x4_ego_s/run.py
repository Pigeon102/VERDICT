"""X4: estimate s(t) on map-measured segments and score ordering + relative error.

map_segments.json: [{"video": ..., "fps": 30, "marks": [{"frame": f, "s_map": metres}, ...]}, ...]
"""
from __future__ import annotations

import argparse
import itertools
import json

from verdict.geometry.ego_s import estimate, s_at
from verdict.utils.config import REPO_ROOT, load_yaml
from verdict.utils.rundir import start_run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(REPO_ROOT / "configs/experiments/x4_ego_s.yaml"))
    ap.add_argument("--method", default="constant_speed")
    ap.add_argument("--run-name", default=None)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    segments = json.loads((REPO_ROOT / cfg["eval"]["map_segments"]).read_text(encoding="utf-8"))
    run = start_run("x4_ego_s", {**cfg, "method": args.method}, args.run_name or args.method)

    pairs = correct = 0
    rel_err = []
    for seg in segments:
        marks = seg["marks"]
        kwargs = {"num_frames": max(m["frame"] for m in marks) + 1, "fps": seg.get("fps", 30)} \
            if args.method == "constant_speed" else {}
        states = estimate(seg["video"], args.method, **kwargs)
        for a, b in itertools.combinations(marks, 2):
            d_true = b["s_map"] - a["s_map"]
            d_est = s_at(states, b["frame"]).s - s_at(states, a["frame"]).s
            pairs += 1
            correct += (d_true > 0) == (d_est > 0)
            if d_true:
                rel_err.append(abs(d_est - d_true) / abs(d_true))
    rel_err.sort()
    metrics = {"pairs": pairs, "order_acc": correct / max(pairs, 1),
               "median_rel_err": rel_err[len(rel_err) // 2] if rel_err else None}
    (run / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(metrics)


if __name__ == "__main__":
    main()
