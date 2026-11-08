"""Score pipeline zones (results/work*/<clip>/zones.jsonl) against labelled regulations, per clip and sign code.

    python scripts/eval_subset_zones.py --labels data/subset_for_test_v2 \
        --run I0=results/kaggle_vlm_run/out/results/work_I0 --run I4=results/kaggle_vlm_run/out/results/work_I4 \
        --out results/subset_for_test/zones_report.md

A regulation candidate of the pipeline is one detector track. Candidates are collapsed per (clip, sign):
the pipeline "has" a sign in a clip when at least one candidate with that sign got a zone (no abstention).
Labels marked [not_passed] (the car never reaches the sign in the clip) are reported apart: the pipeline,
which starts the zone where the sign is seen, cannot know this yet.
Reported per run: sign recall and extras, end decision (open vs closed) against the label, abstentions by reason.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List


def read_jsonl(p: Path) -> List[Dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def load_labels(d: Path) -> Dict[str, Dict[str, Dict]]:
    out: Dict[str, Dict[str, Dict]] = {}
    for f in sorted(d.glob("rbv_*.json")):
        regs = {}
        for r in json.loads(f.read_text(encoding="utf-8")).get("regulations") or []:
            regs.setdefault(r["sign"], {"open": True, "not_passed": False, "end_reason": None})
            if not r.get("end_open"):
                regs[r["sign"]].update(open=False, end_reason=r.get("end_reason"))
            if "[not_passed]" in (r.get("note") or ""):
                regs[r["sign"]]["not_passed"] = True
        out[f.stem] = regs
    return out


def score(run_dir: Path, labels: Dict[str, Dict[str, Dict]]) -> Dict:
    s = Counter()
    abstain = Counter()
    per_clip = []
    for clip, gold in labels.items():
        rows = read_jsonl(run_dir / clip / "zones.jsonl")
        s["candidates"] += len(rows)
        pred: Dict[str, Dict] = defaultdict(lambda: {"zone": False, "closed": False})
        for r in rows:
            if r.get("abstain"):
                for a in r["abstain"]:
                    abstain[a.split(":")[0] + (":" + a.split(":")[1] if a.startswith("validator") else "")] += 1
                continue
            if r.get("sign"):
                p = pred[r["sign"]]
                p["zone"] = True
                p["closed"] |= r.get("end_type") not in (None, "open")
        for sign, g in gold.items():
            key = "np" if g["not_passed"] else "ok"
            s[f"gold_{key}"] += 1
            if pred.get(sign, {}).get("zone"):
                s[f"hit_{key}"] += 1
                closed = pred[sign]["closed"]
                s[f"end_right_{key}"] += int(closed == (not g["open"]))
                s[f"false_end_{key}"] += int(closed and g["open"])
        extra = [k for k, v in pred.items() if v["zone"] and k not in gold]
        s["extra"] += len(extra)
        per_clip.append((clip, sorted(gold), sorted(k for k, v in pred.items() if v["zone"]), extra))
    return {"s": s, "abstain": abstain, "per_clip": per_clip}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--run", action="append", required=True, help="NAME=work_root, repeatable")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    labels = load_labels(Path(args.labels))
    runs = {n: score(Path(p), labels) for n, p in (r.split("=", 1) for r in args.run)}
    pct = lambda a, b: f"{a}/{b} ({a / b:.0%})" if b else "-"  # noqa: E731
    md = ["# Pipeline zones vs labelled regulations", "",
          f"Labels: `{args.labels}`, {len(labels)} clips. 'Passed' = labelled regulations whose sign the car passes "
          "inside the clip; 'not passed' = [not_passed] labels.", "",
          "| Run | Candidates | Sign found (passed) | Sign found (not passed) | End decision right (passed) | "
          "False end (passed) | Extra signs |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for n, r in runs.items():
        s = r["s"]
        md.append(f"| {n} | {s['candidates']} | {pct(s['hit_ok'], s['gold_ok'])} | {pct(s['hit_np'], s['gold_np'])} | "
                  f"{pct(s['end_right_ok'], s['hit_ok'])} | {pct(s['false_end_ok'], s['hit_ok'])} | {s['extra']} |")
    md += ["", "## Abstentions (per candidate)", "", "| Run | Reason | Count |", "| --- | --- | --- |"]
    for n, r in runs.items():
        for k, v in r["abstain"].most_common():
            md.append(f"| {n} | {k} | {v} |")
    md += ["", "## Per clip", "", "| Clip | Labelled | " + " | ".join(runs) + " |",
           "| --- | --- | " + " | ".join("---" for _ in runs) + " |"]
    for i, (clip, gold, _, _) in enumerate(next(iter(runs.values()))["per_clip"]):
        cells = [", ".join(r["per_clip"][i][2]) or "-" for r in runs.values()]
        md.append(f"| {clip.replace('rbv_test_', '')[:8]} | {', '.join(gold)} | " + " | ".join(cells) + " |")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:8 + len(runs)]))


if __name__ == "__main__":
    main()
