"""Rules-only baseline B0 for the model ablation: answers written without any vision-language model.

    python scripts/baseline_rules_only.py --src results/kaggle_vlm_run_v3/out/results/work_I4 --dst results/work_B0
    verdict-run --clips-dir data/subset_for_test/videos --only validate reason --variant I4 --work-root results/work_B0

For every I4 packet: sign = the detector's top-1 code that is a regulation sign of the ontology, parameter = the one
the detector class implies (e.g. speed), end = the first timeline event after the sign whose type is in the sign's
ends_at and whose confidence is >= event_conf_min, else "open". The answer goes through the same validator and ASP as
the model's, so the comparison asks what the model adds over the detector + rules. When <clip>/speeds.json exists
(scripts/read_speed_crops.py), the P.127 speed is the number read from the crop, and left unknown when unreadable (never the class guess).
Writes <dst>/<clip>/ir_raw.jsonl and copies packets/I4.jsonl next to it.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.utils.config import load_yaml, project_paths  # noqa: E402


def answer(p: dict, onto, conf_min: float, speeds: dict) -> dict:
    main = set(onto.main_codes())
    codes = [c for c in (p.get("sign_group") or {}).get("main", {}).get("codes", []) if c["code"] in main]
    sign = codes[0]["code"] if codes else "unknown"
    params = dict((p.get("sign_group") or {}).get("main", {}).get("params") or {})
    tid = p["candidate_id"][1:]
    if sign == "P.127" and speeds:
        # the number read from the crop; the detector's class guess is never used (0/8 right on the subset):
        # unreadable means unknown
        read = (speeds.get(tid) or {}).get("speed_kmh")
        if read:
            params["speed_kmh"] = read
        else:
            params.pop("speed_kmh", None)
    end = "open"
    for e in sorted(p.get("timeline") or [], key=lambda e: e.get("s") or 0):
        if e["type"] in onto.ends_at(sign) and (e.get("conf") or 0) >= conf_min and (e.get("s") or 0) > (p.get("s_sign") or 0):
            end = e["id"]
            break
    return {"regulation_id": p["candidate_id"], "semantic": {"sign": sign, **({"param": params} if params else {})},
            "termination": {"event": end}, "evidence": [p["candidate_id"]] + ([end] if end != "open" else [])}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, help="work root with <clip>/packets/I4.jsonl")
    ap.add_argument("--dst", required=True)
    args = ap.parse_args()
    onto = load_ontology(project_paths()["ontology"])
    conf_min = load_yaml(ROOT / "configs" / "pipeline.yaml")["reasoning"]["event_conf_min"]
    n = 0
    for pk in sorted(Path(args.src).glob("*/packets/I4.jsonl")):
        clip = pk.parent.parent.name
        out = Path(args.dst) / clip
        (out / "packets").mkdir(parents=True, exist_ok=True)
        shutil.copy(pk, out / "packets" / "I4.jsonl")
        rows = [json.loads(l) for l in pk.read_text(encoding="utf-8").splitlines() if l.strip()]
        sp = pk.parent.parent / "speeds.json"
        speeds = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        with (out / "ir_raw.jsonl").open("w", encoding="utf-8") as fh:
            for p in rows:
                fh.write(json.dumps({"candidate_id": p["candidate_id"], "raw": json.dumps(answer(p, onto, conf_min, speeds))},
                                    ensure_ascii=False) + "\n")
                n += 1
    print(n, "answers ->", args.dst)


if __name__ == "__main__":
    main()
