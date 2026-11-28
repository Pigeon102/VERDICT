"""Dataset statistics per split for the VERDICT streetview set (task D2 in experiments/verdict/PLAN.md).

Counts are computed from labels/streetview_v3/annotations with the same reader the scorer uses
(verdict.eval.streetview), restricted to the paper scope: zone signs P.130 / P.131a / P.127, road-entry sign P.102.
Writes experiments/verdict/data_stats.json and prints a markdown table.

    python scripts/verdict_data_stats.py
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
import sv_bench as B  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402

ZONE_CODES = ("P.130", "P.131a", "P.127")
ENTRY_CODES = ("P.102",)
OUT = "experiments/verdict/data_stats.json"


def main():
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml", encoding="utf-8"))
    onto = load_ontology("ontology")
    cfg, (idx, _) = B._index()
    allc = [c for ch in cfg["chains"].values() for c in ch]
    listed = [c for s in ("train", "val", "test") for c in splits[s]]
    assert sorted(listed) == sorted(allc) and len(set(listed)) == len(listed), "split must cover every clip once"
    labels = sv.load_labels(B.LABELS, idx, {c: onto.extent_kind(c) for c in onto.main_codes()})
    out = {}
    for s in ("train", "val", "test"):
        cl = set(splits[s])
        R = [r for r in labels if r["clip"] in cl]
        keep = [r for r in R if r["decision"] == "keep"]
        scope = [r for r in keep if r["sign"] in ZONE_CODES + ENTRY_CODES]
        zones = [r for r in scope if r["sign"] in ZONE_CODES and r["applies"] not in ("no", "unsure")]
        out[s] = {
            "clips": len(cl), "minutes": round(sum(idx[c].duration for c in cl) / 60, 1),
            "regulations_all_codes": len(keep), "excluded_or_merged": len(R) - len(keep),
            "in_scope": len(scope),
            "zones": len(zones), "zones_by_code": dict(Counter(r["sign"] for r in zones)),
            "zones_open": sum(r["end_t"] is None for r in zones),
            "zone_signs_not_ego": sum(r["sign"] in ZONE_CODES and r["applies"] == "no" for r in scope),
            "zone_signs_unsure": sum(r["sign"] in ZONE_CODES and r["applies"] == "unsure" for r in scope),
            "p102": sum(r["sign"] == "P.102" for r in scope),
            "applies_question": dict(Counter(r["applies"] for r in scope)),
            "out_of_scope_codes": dict(Counter(r["sign"] for r in keep if r not in scope)),
        }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    keys = ["clips", "minutes", "in_scope", "zones", "zones_open", "zone_signs_not_ego", "zone_signs_unsure", "p102"]
    print("| | " + " | ".join(keys) + " |\n|" + "---|" * (len(keys) + 1))
    for s in out:
        print(f"| {s} | " + " | ".join(str(out[s][k]) for k in keys) + " |")
    for s in out:
        print(s, out[s]["zones_by_code"], out[s]["applies_question"])


if __name__ == "__main__":
    main()
