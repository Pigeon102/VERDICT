"""Compare all MLLM smoke runs: results/x3_mllm/smoke_*/metrics.json -> one table.

    python experiments/x3_mllm/compare_smoke.py
Writes results/x3_mllm/smoke_comparison.md and prints it.
"""
from __future__ import annotations

import json
from pathlib import Path

from verdict.utils.config import project_paths


def main() -> None:
    root = project_paths()["results"] / "x3_mllm"
    runs = sorted(root.glob("smoke_*/metrics.json"))
    if not runs:
        raise SystemExit(f"no smoke runs under {root}")
    lines = ["| Model | Variant | n | JSON ok | IR ok | Validator ok | Sign = detector top-1 | Latency median (s) | Weights (GiB) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m in runs:
        d = json.loads(m.read_text(encoding="utf-8"))
        mem_file = m.parent / "vram.txt"
        mem = mem_file.read_text(encoding="utf-8").strip() if mem_file.exists() else ""
        for v, s in d.items():
            if isinstance(s, dict):
                lines.append(f"| {d['model']} | {v} | {s['n']} | {s['json_ok']} | {s['ir_ok']} | {s['valid']} "
                             f"| {s['sign_is_top1']} | {s['latency_median_s']} | {mem} |")
    text = "\n".join(lines) + "\n"
    (root / "smoke_comparison.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
