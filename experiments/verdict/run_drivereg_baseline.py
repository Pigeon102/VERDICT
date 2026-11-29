"""Baseline "DriveReg-style": retrieval-augmented LLM reasoning instead of symbolic reasoning (ASP).

    python experiments/verdict/run_drivereg_baseline.py --run drivereg_q4b_test      # GPU (vLLM)

DriveReg (Cai et al., "Driving with Regulation", AAAI; arXiv 2410.04759) retrieves the relevant regulation text and lets an
LLM reason over it to judge compliance; there is no deterministic reasoner. Transfer to our task, everything else equal to
the main system (vlm_perc_text_q4b_test_v3 = abl_full_test):
  same perception      the same sign events, the same stored sign answers (code, governs my road) and the same stored
                       junction verdicts P(intersection / alley / none) of every candidate
  retrieval            for the sign's code, the ontology entry: extent rule, allowed end events with their descriptions,
                       and the cited QCVN 41 clause text (source.quote)
  reasoning            the same VLM (Qwen3.5-4B, text only here) reads the retrieved regulation, the sign and the list of
                       candidates after the pass (time after the pass, cues, junction verdict probabilities, later signs)
                       and chooses where the regulation stops: a candidate id or "open"
  no ASP               the zone is [pass, chosen candidate time] or open; no consistency check, no abstention
Signs that do not govern ego's road / P.102 get no zone, unsure gets none (as the main system abstains), so only the end
decision differs.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

SRC = "results/verdict/abl_full_test"
SEGMENT = ("P.130", "P.131a", "P.127")
HORIZON_S = 240.0
SYS = ("You decide where a Vietnamese traffic regulation stops applying. You are given the regulation text retrieved for "
       "this sign, the sign itself, and the perception evidence after the vehicle passed it. Read the regulation, check "
       "each candidate against it, and choose the FIRST place where the regulation legally ends. Answer with JSON only: "
       '{"end_event": "<candidate id or open>", "reason": "<one sentence citing the rule>"}')


def retrieve(onto, code):
    e = onto.entries[code]
    ends = onto.ends_at(code)
    lines = [f"Regulation {code} ({e.get('name')}). Extent: {onto.extent_rule(code)}",
             "It ends at: " + "; ".join(f"{t} ({onto.event_description(t)})" for t in ends),
             "Not an end: minor_access (" + onto.event_description("minor_access") + ")"]
    q = (e.get("source") or {}).get("quote")
    if q:
        lines.append("QCVN 41:2024 text: " + " ".join(str(q).split()))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--vlm", default="Qwen/Qwen3.5-4B")
    a = ap.parse_args()
    from vllm import LLM, SamplingParams
    from verdict.ontology.loader import load_ontology
    from verdict.sv import vlm_window as W
    onto = load_ontology("ontology")
    pk = json.load(open(os.path.join(SRC, "packets.json")))
    forms = {}
    for l in open(os.path.join(SRC, "raw_sign.jsonl")):
        r = json.loads(l)
        forms[r["id"]] = W.parse_json(r["answer"]) or {}
    pint = {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(SRC, "raw_junction.jsonl"))}
    cands = pk["junction_candidates"]
    events = pk["events"]
    chain_end = {}
    for j in cands + [{"chain": e["chain"], "t": e["last_t"]} for e in events]:
        chain_end[j["chain"]] = max(chain_end.get(j["chain"], 0), j["t"])
    out = os.path.join("results/verdict", a.run)
    os.makedirs(out, exist_ok=True)
    json.dump({**vars(a), "source_run": SRC, "horizon_s": HORIZON_S}, open(os.path.join(out, "config.json"), "w"), indent=1)
    asks, msgs = [], []
    for e in events:
        f = forms.get(e["id"], {})
        if e["code"] not in SEGMENT or f.get("governs_my_road") != "yes":
            continue
        cs = sorted((j for j in cands if j["chain"] == e["chain"] and 0 < j["t"] - e["pass_t"] <= HORIZON_S), key=lambda j: j["t"])
        later = [s for s in events if s["chain"] == e["chain"] and 0 < s["pass_t"] - e["pass_t"] <= HORIZON_S
                 and s["code"] in SEGMENT + ("P.102",)]
        ev_lines = []
        for j in cs:
            p = pint.get(j["id"]) or {}
            ev_lines.append(f"{j['id']}: {j['t'] - e['pass_t']:+.1f} s after the pass; cues: {', '.join(j['cues'])}; "
                            f"junction check P(intersection)={p.get('intersection', 0):.2f}, P(alley)={p.get('alley', 0):.2f}, "
                            f"P(none)={p.get('none', 0):.2f}")
        sg = [f"{s['id']}: {s['code']} passed {s['pass_t'] - e['pass_t']:+.1f} s after" for s in later]
        user = (f"Retrieved regulation:\n{retrieve(onto, e['code'])}\n\nSign {e['id']}: {e['code']}, governs my road: yes, "
                f"passed at t=0.\nCandidates after the pass:\n" + ("\n".join(ev_lines) or "(none)") +
                "\nLater signs:\n" + ("\n".join(sg) or "(none)") +
                f"\nThe video ends {chain_end[e['chain']] - e['pass_t']:+.1f} s after the pass.")
        asks.append((e, {c["id"]: c["t"] for c in cs}))
        msgs.append([{"role": "system", "content": SYS}, {"role": "user", "content": user}])
    llm = LLM(a.vlm, max_model_len=16384, gpu_memory_utilization=0.88, seed=0, max_num_seqs=32)
    t = time.time()
    outs = llm.chat(msgs, SamplingParams(temperature=0, max_tokens=256), chat_template_kwargs={"enable_thinking": False})
    secs = time.time() - t
    preds, n_tok = [], 0
    chosen = {}
    with open(os.path.join(out, "raw_end.jsonl"), "w") as fh:
        for (e, cmap), o, m in zip(asks, outs, msgs):
            ans = o.outputs[0].text
            js = W.parse_json(ans) or {}
            ce = str(js.get("end_event", "")).strip()
            chosen[e["id"]] = (ce, cmap.get(ce))
            n_tok += len(o.prompt_token_ids)
            fh.write(json.dumps({"id": e["id"], "prompt": m[1]["content"], "answer": ans, "parsed": bool(js)}, ensure_ascii=False) + "\n")
    for e in events:
        f = forms.get(e["id"], {})
        g = f.get("governs_my_road")
        z, et = None, None
        if e["id"] in chosen:
            ce, te = chosen[e["id"]]
            z, et = ([e["pass_t"], te], "intersection") if te is not None else ([e["pass_t"], None], "open")
        preds.append({"clip_id": e["chain"], "sign": e["code"], "start_s": e["pass_t"], "zone": z,
                      "applies": g if g in ("yes", "no") else None, "end_type": et, "confidence": e["score"],
                      "rid": e["id"].lower()})
    json.dump(preds, open(os.path.join(out, "preds.json"), "w"), indent=1)
    json.dump({"vlm_calls": len(msgs), "prompt_tokens": n_tok, "vlm_seconds": round(secs, 1),
               "note": "end-decision calls only; sign and junction answers reused from " + SRC},
              open(os.path.join(out, "cost.json"), "w"), indent=1)
    print(len(msgs), "end decisions in", round(secs, 1), "s")


if __name__ == "__main__":
    main()
