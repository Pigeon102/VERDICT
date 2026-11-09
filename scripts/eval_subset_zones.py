"""Score pipeline zones (results/work*/<clip>/zones.jsonl) against labelled regulations, per clip and sign code.

    python scripts/eval_subset_zones.py --labels data/subset_for_test_v2 \
        --run I0=results/kaggle_vlm_run/out/results/work_I0 --run I4=results/kaggle_vlm_run/out/results/work_I4 \
        --out results/subset_for_test/zones_report.md

A regulation candidate of the pipeline is one detector track. Candidates are collapsed per (clip, sign):
the pipeline "has" a sign in a clip when at least one candidate with that sign got a zone (no abstention).
Labels marked [not_passed] (the car never reaches the sign in the clip) are reported apart: the pipeline,
which starts the zone where the sign is seen, cannot know this yet.
Reported per run: sign recall and extras, end decision (open vs closed) against the label, speed value of P.127
(right when the accepted answers for that sign give exactly the labelled speed), abstentions by reason.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.mllm.parse import parse_ir  # noqa: E402


def read_jsonl(p: Path) -> List[Dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def load_labels(d: Path, skip_low: bool = False) -> Dict[str, Dict[str, Dict]]:
    """Labelled regulations per clip and sign; skip_low drops proposals marked confidence 'low' (v2 labels)."""
    out: Dict[str, Dict[str, Dict]] = {}
    for f in sorted(d.glob("rbv_*.json")):
        regs = {}
        for r in json.loads(f.read_text(encoding="utf-8")).get("regulations") or []:
            if skip_low and r.get("confidence") == "low":
                continue
            regs.setdefault(r["sign"], {"open": True, "not_passed": False, "end_reason": None,
                                        "speed": (r.get("params") or {}).get("speed_kmh")})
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
        speeds = defaultdict(set)   # sign -> speed values the model wrote in accepted answers
        for ir in read_jsonl(run_dir / clip / "ir.jsonl"):
            sem = ir.get("semantic") or {}
            if (sem.get("param") or {}).get("speed_kmh"):
                speeds[sem.get("sign")].add(int(sem["param"]["speed_kmh"]))
        s["candidates"] += len(rows)
        # answer content before the validator: which codes / speeds the model wrote, whatever happened afterwards
        raw_signs: Dict[str, set] = defaultdict(set)
        for row in read_jsonl(run_dir / clip / "ir_raw.jsonl"):
            try:
                ir = parse_ir(row["raw"])
            except Exception:  # noqa: BLE001 - unreadable answers count as not naming anything
                continue
            s["parsed"] += 1
            prm = ir.semantic.get("param") if isinstance(ir.semantic.get("param"), dict) else {}
            raw_signs[ir.sign].add(prm.get("speed_kmh"))
        for sign, g in gold.items():
            s["raw_hit"] += int(sign in raw_signs)
            if g.get("speed"):
                s["raw_speed_right"] += int(any(v is not None and int(v) == int(g["speed"]) for v in raw_signs.get(sign, ())))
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
            if g.get("speed"):
                s["speed_gold"] += 1
                s["speed_right"] += int(speeds.get(sign) == {int(g["speed"])})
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
    ap.add_argument("--skip-low", action="store_true", help="ignore labels whose confidence is 'low'")
    args = ap.parse_args()

    labels = load_labels(Path(args.labels), args.skip_low)
    runs = {n: score(Path(p), labels) for n, p in (r.split("=", 1) for r in args.run)}
    pct = lambda a, b: f"{a}/{b} ({a / b:.0%})" if b else "-"  # noqa: E731
    md = ["# Pipeline zones vs labelled regulations", "",
          f"Labels: `{args.labels}`, {len(labels)} clips. 'Passed' = labelled regulations whose sign the car passes "
          "inside the clip; 'not passed' = [not_passed] labels.", "",
          "| Run | Candidates | Sign found (passed) | Sign found (not passed) | End decision right (passed) | "
          "False end (passed) | Extra signs | Speed right (P.127) |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n, r in runs.items():
        s = r["s"]
        md.append(f"| {n} | {s['candidates']} | {pct(s['hit_ok'], s['gold_ok'])} | {pct(s['hit_np'], s['gold_np'])} | "
                  f"{pct(s['end_right_ok'], s['hit_ok'])} | {pct(s['false_end_ok'], s['hit_ok'])} | {s['extra']} | "
                  f"{pct(s['speed_right'], s['speed_gold'])} |")
    n_gold = sum(len(g) for g in labels.values())
    md += ["", "## Answer content before the validator", "",
           "What the model wrote, whether or not the validator and ASP accepted it: readable answers, labelled signs whose "
           "code appears in some answer of the clip, and P.127 labels whose speed appears with that code.", "",
           "| Run | Readable answers | Labelled sign named | Speed named right (P.127) |", "| --- | --- | --- | --- |"]
    for n, r in runs.items():
        s = r["s"]
        md.append(f"| {n} | {pct(s['parsed'], s['candidates'])} | {pct(s['raw_hit'], n_gold)} | "
                  f"{pct(s['raw_speed_right'], s['speed_gold'])} |")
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
