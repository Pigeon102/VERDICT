"""Gold relations (overlap / supplement / override) between in-scope regulations, task D3.

A relation is a deterministic function of the codes, parameters, pass times and the ends of the zones (rule of 28/11,
asp/relations.lp). The gold relation of a pair is what relations.lp derives from the GOLD facts: gold pass times,
gold applies, and each gold zone end as an observed intersection event. A sample is checked by a person
(experiments/verdict/relations_check.csv) to catch ontology errors.

    python scripts/verdict_gold_relations.py      # -> experiments/verdict/gold_relations.json + relations_check.csv
"""
from __future__ import annotations

import csv
import json
import os
import random
import re
import sys
from collections import Counter

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))
import sv_bench as B  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402
from verdict.ontology.compiler import build as build_onto  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.reasoning.asp_runner import solve  # noqa: E402

SCOPE = ("P.130", "P.131a", "P.127", "P.102")
SCALE = 10          # ASP works on integers: tenths of a second


def atom(key):
    return "r_" + re.sub(r"[^a-z0-9]", "_", key.lower())


def speed(r_json):
    for src in (r_json.get("note") or "", json.dumps(r_json.get("review") or {}, ensure_ascii=False)):
        m = re.search(r"(\d{2,3})\s*km/?h", src)
        if m:
            return int(m.group(1))
    return None


def main():
    onto = load_ontology("ontology")
    facts_lp = build_onto("ontology", "ontology/build")["facts"]
    cfg, (idx, _) = B._index()
    labels = [r for r in sv.load_labels(B.LABELS, idx, {c: onto.extent_kind(c) for c in onto.main_codes()})
              if r["decision"] == "keep" and r["sign"] in SCOPE and r["pass_t"] is not None]
    raw = {}
    for f in os.listdir(B.LABELS):
        for r in json.load(open(os.path.join(B.LABELS, f), encoding="utf-8"))["regulations"]:
            raw[f"{f[:-5]}|{r['id']}"] = r
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml", encoding="utf-8"))
    split_of = {c: s for s in ("train", "val", "test") for c in splits[s]}
    out = []
    for chain in cfg["chains"]:
        R = [r for r in labels if r["chain"] == chain]
        facts, back = [], {}
        for i, r in enumerate(R):
            a = atom(r["key"]); back[a] = r
            facts += [f"regulation({a}).", f'reg_sign({a},"{r["sign"]}").', f"start_s({a},{round(r['pass_t'] * SCALE)})."]
            if r["applies"] in ("yes", "no", "unsure"):
                facts.append(f"applies({a},{r['applies']}).")
            v = speed(raw.get(r["key"], {})) if r["sign"] == "P.127" else None
            if v:
                facts.append(f"param({a},{v}).")
            if r["end_t"] is not None and r["zone_kind"] == "segment":
                e = f"e_{a}"
                facts += [f'event({e},"intersection",{round(r["end_t"] * SCALE)}).', f"event_conf({e},100).",
                          f"chosen_end({a},{e})."]
        model = solve([os.path.join("asp", "zone.lp"), os.path.join("asp", "relations.lp"), facts_lp], facts)
        for sym in model:
            m = re.match(r"relation\((\w+),(\w+),(\w+)\)", sym)
            if m:
                r1, r2 = back[m.group(1)], back[m.group(2)]
                out.append({"first": r1["key"], "second": r2["key"], "first_sign": r1["sign"], "second_sign": r2["sign"],
                            "relation": m.group(3), "gap_s": round(r2["pass_t"] - r1["pass_t"], 1),
                            "split": split_of[r1["clip"]]})
    out.sort(key=lambda x: (x["first"], x["second"]))
    os.makedirs("experiments/verdict", exist_ok=True)
    json.dump(out, open("experiments/verdict/gold_relations.json", "w", encoding="utf-8"), indent=1)
    rng = random.Random(20261129)
    by = {}
    for o in out:
        by.setdefault(o["relation"], []).append(o)
    sample = [o for rel, xs in sorted(by.items()) for o in rng.sample(xs, min(len(xs), 8))]
    # keep what a person already filled in (human_ok / note) when the file is regenerated (30/11)
    chk = "experiments/verdict/relations_check.csv"
    kept = {}
    if os.path.exists(chk):
        for r in csv.DictReader(open(chk, encoding="utf-8-sig")):
            if r.get("human_ok") or r.get("note"):
                kept[(r["first"], r["second"])] = r
    sample_keys = {(o["first"], o["second"]) for o in sample}
    sample += [o for o in out if (o["first"], o["second"]) in kept and (o["first"], o["second"]) not in sample_keys]
    with open(chk, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()) + ["human_ok", "note"] if out else ["empty"])
        w.writeheader()
        for o in sample:
            k = kept.get((o["first"], o["second"]), {})
            w.writerow({**o, "human_ok": k.get("human_ok", ""), "note": k.get("note", "")})
    print(len(out), "relations", dict(Counter(o["relation"] for o in out)),
          {s: dict(Counter(o["relation"] for o in out if o["split"] == s)) for s in ("train", "val", "test")},
          "| check sample:", len(sample))


if __name__ == "__main__":
    main()
