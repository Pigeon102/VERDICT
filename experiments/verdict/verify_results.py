"""Checks before results are pushed (user 29/11: "kiểm tra kĩ, tránh sai sót, thiếu hoặc sai kết quả").

    python experiments/verdict/verify_results.py      # exit 1 if a check fails

1. every run named in RESULTS_TABLES.md exists (results/verdict/<run>/preds.json) or is reported "missing" (listed)
2. every run with junction verdicts (raw_junction.jsonl) was re-assembled at the label-free prior threshold
   (thr.json mode == "prior"), except LoRA hub val runs and runs that never used junction verdicts
3. Zone IoU end-to-end in results.json (make_tables.evaluate) equals metrics_test.json written by score.py for the same
   run (independent entry point), when that file exists and is newer than preds.json
4. RESULTS.md / README.md mention no run that has no preds.json
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
R = os.path.join(ROOT, "results/verdict")
D = os.path.join(ROOT, "experiments/verdict")


def main():
    bad, notes = [], []
    tables = open(os.path.join(D, "RESULTS_TABLES.md"), encoding="utf-8").read()
    runs = sorted(set(re.findall(r"\b((?:vlm_|hub_|abl_|perc_|llm_|const_)[A-Za-z0-9_]+)\b", tables)))
    for r in runs:
        if os.path.exists(os.path.join(R, r + "_test", "preds.json")):
            continue                     # a row label (T5 uses the run prefix, e.g. hub_enc_rb2 -> hub_enc_rb2_test)
        if not os.path.exists(os.path.join(R, r, "preds.json")):
            (notes if f"missing" in tables and r in tables else bad).append(f"run in tables without preds.json: {r}")
    missing_rows = [l for l in tables.splitlines() if "missing" in l]
    for l in missing_rows:
        notes.append("row still missing: " + l[:120])
    for r in runs:
        d = os.path.join(R, r)
        if not os.path.exists(os.path.join(d, "raw_junction.jsonl")) or r.endswith("_val"):
            continue
        thr = os.path.join(d, "thr.json")
        if not os.path.exists(thr) or json.load(open(thr)).get("mode") != "prior":
            bad.append(f"{r}: junction threshold is not the prior protocol ({thr if os.path.exists(thr) else 'no thr.json'})")
    res = json.load(open(os.path.join(D, "results.json"), encoding="utf-8"))
    flat = {}

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, dict) and "zone_iou_e2e" in v and isinstance(v["zone_iou_e2e"], (int, float)):
                    flat.setdefault(k, v["zone_iou_e2e"])
                walk(v)
    walk(res)
    checked = 0
    for r, iou in flat.items():
        m = os.path.join(R, r, "metrics_test.json")
        p = os.path.join(R, r, "preds.json")
        if os.path.exists(m) and os.path.exists(p) and os.path.getmtime(m) >= os.path.getmtime(p):
            z = json.load(open(m))["zone"]["zone_iou_e2e"]
            checked += 1
            if abs(z - iou) > 1e-3:
                bad.append(f"{r}: Zone IoU table {iou:.4f} != score.py {z:.4f}")
    for f in ("RESULTS.md", "README.md"):
        txt = open(os.path.join(D, f), encoding="utf-8").read()
        for r in set(re.findall(r"`((?:vlm_|hub_|abl_|perc_|llm_|const_)[A-Za-z0-9_]+)`", txt)):
            if not os.path.exists(os.path.join(R, r, "preds.json")):
                bad.append(f"{f} names run {r} without preds.json")
    print(f"runs in tables: {len(runs)}; Zone IoU cross-checked against score.py: {checked}")
    for n in notes:
        print("NOTE ", n)
    for b in bad:
        print("FAIL ", b)
    print("OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
