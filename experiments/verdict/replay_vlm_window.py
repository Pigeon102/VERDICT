"""Rebuild the predictions of a "VLM alone" run from its stored answers (raw.jsonl), without calling the model.

    python experiments/verdict/replay_vlm_window.py --run vlm_alone_onto_q4b_test [--check]

Same state machine and ASP call as run_vlm_window.py (per chain, windows in their stored order; t_end of a chain = end of
its last window). Used after the parser gained a Python-literal fallback (29/11, Idefics3 answers in dict syntax) so every
run is read with the same parser. --check: compare with the stored preds.json and report differences, write nothing.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from verdict.sv import vlm_window as W  # noqa: E402


def replay(run):
    d = os.path.join(ROOT, "results/verdict", run)
    cfg = json.load(open(os.path.join(d, "config.json")))
    rows = [json.loads(l) for l in open(os.path.join(d, "raw.jsonl"), encoding="utf-8")]
    preds, parsed = [], 0
    chains = list(dict.fromkeys(r["chain"] for r in rows))
    for ch in chains:
        rs = [r for r in rows if r["chain"] == ch]
        state = W.State()
        for r in rs:
            ans = W.parse_json(r["answer"])
            parsed += ans is not None
            W.update(state, ans, cfg["variant"], r["t0"], r["t1"])
        if cfg["variant"] == "no_ontology":
            preds += W.preds_no_ontology(state, ch)
        else:
            from verdict.reasoning.asp_runner import solve
            model = solve([os.path.join(ROOT, "asp/zone.lp"), os.path.join(ROOT, "asp/relations.lp"),
                           os.path.join(ROOT, "ontology/build/facts.lp")], W.asp_facts(state, t_end=rs[-1]["t1"]))
            preds += W.preds_from_asp(state, ch, model)
    return preds, parsed, len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    preds, parsed, n = replay(a.run)
    old = json.load(open(os.path.join(ROOT, "results/verdict", a.run, "preds.json")))
    same = json.dumps(preds, sort_keys=True) == json.dumps(old, sort_keys=True)
    print(f"{a.run}: parsed {parsed}/{n}; identical to stored preds: {same} ({len(old)} -> {len(preds)} predictions)")
    if not a.check and not same:
        json.dump(old, open(os.path.join(ROOT, "results/verdict", a.run, "preds_before_replay.json"), "w"), indent=1)
        json.dump(preds, open(os.path.join(ROOT, "results/verdict", a.run, "preds.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
