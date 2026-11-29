"""Run the "VLM alone" experiment on one split (experiments/verdict/PLAN.md §6 #1).

    python experiments/verdict/run_vlm_window.py --model Qwen/Qwen3.5-4B --variant ontology --split val \
        --run vlm_alone_onto_q4b_val

Writes results/verdict/<run>/: config.json, raw.jsonl (one line per window: prompt meta + raw answer, resumable),
preds.json (rows for verdict.eval.verdict_metrics), state.json.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

import yaml  # noqa: E402

from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.sv import vlm_window as W  # noqa: E402


def img_part(path):
    b = base64.b64encode(open(path, "rb").read()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b}"}}


def messages(sys_prompt, state_text, frames, frames_dir):
    content = [{"type": "text", "text": state_text + "\nFrames of this window:"}]
    for clip, f, t in frames:
        content.append({"type": "text", "text": f"t={t:.1f}"})
        content.append(img_part(os.path.join(frames_dir, clip, f"{f:05d}.jpg")))
    content.append({"type": "text", "text": "Answer for this window (JSON only)."})
    return [{"role": "system", "content": sys_prompt}, {"role": "user", "content": content}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--variant", choices=["no_ontology", "ontology"], required=True)
    ap.add_argument("--split", choices=["train", "val", "test"], required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--frames", default="results/verdict/frames_2fps")
    ap.add_argument("--win_s", type=float, default=16.0)
    ap.add_argument("--max_frames", type=int, default=32)
    ap.add_argument("--max_model_len", type=int, default=32768)
    ap.add_argument("--tp", type=int, default=1)
    ap.add_argument("--quantization", default=None)
    ap.add_argument("--mm_kwargs", default=None, help="JSON for the image processor (e.g. Idefics3 without image splitting)")
    ap.add_argument("--thinking", action="store_true")
    ap.add_argument("--max_tokens", type=int, default=1024)
    ap.add_argument("--max_num_seqs", type=int, default=8, help="windows run one at a time; small value frees cache "
                                                                    "for big models (27B: Mamba cache blocks)")
    ap.add_argument("--limit_windows", type=int, default=0, help="debug: stop after N windows")
    a = ap.parse_args()

    out = os.path.join("results/verdict", a.run)
    os.makedirs(out, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    json.dump({**vars(a), "commit": commit, "started": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(out, "config.json"), "w"), indent=1)

    onto = load_ontology("ontology")
    splits = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))
    index = {k: [tuple(x) for x in v] for k, v in json.load(open(os.path.join(a.frames, "index.json"))).items()}
    clips = [c for c in splits[a.split] if c in index]
    chains = yaml.safe_load(open("configs/datasets/streetview.yaml"))["chains"]
    chain_of = {c: ch for ch, cl in chains.items() for c in cl}
    sys_prompt = W.system_prompt(a.variant, onto)

    # windows per chain (state resets when the chain changes: chains are separate drives)
    plans = []
    for ch in dict.fromkeys(chain_of[c] for c in clips):
        cc = [c for c in clips if chain_of[c] == ch]
        plans.append((ch, W.window_plan(index, cc, a.win_s)))

    raw_f = os.path.join(out, "raw.jsonl")
    done = [json.loads(l) for l in open(raw_f)] if os.path.exists(raw_f) else []

    from vllm import LLM, SamplingParams
    llm = LLM(a.model, max_model_len=a.max_model_len, tensor_parallel_size=a.tp, quantization=a.quantization,
              limit_mm_per_prompt={"image": a.max_frames + 2}, gpu_memory_utilization=0.9, seed=0,
              max_num_seqs=a.max_num_seqs, mm_processor_kwargs=json.loads(a.mm_kwargs) if a.mm_kwargs else None)
    sp = SamplingParams(temperature=0, max_tokens=a.max_tokens)

    all_preds, k = [], 0
    for ch, plan in plans:
        state = W.State()
        for t0, t1, frames in plan:
            if len(frames) > a.max_frames:
                step = len(frames) / a.max_frames
                frames = [frames[int(i * step)] for i in range(a.max_frames)]
            if k < len(done):                        # resume: replay the stored answer
                rec = done[k]
                W.update(state, W.parse_json(rec["answer"]), a.variant, t0, t1)
            else:
                msgs = messages(sys_prompt, state.open_text(a.variant), frames, a.frames)
                tt = time.time()
                o = llm.chat(msgs, sp, chat_template_kwargs={"enable_thinking": a.thinking}, use_tqdm=False)[0]
                ans = o.outputs[0].text
                info = W.update(state, W.parse_json(ans), a.variant, t0, t1)
                rec = {"k": k, "chain": ch, "t0": t0, "t1": t1, "n_frames": len(frames),
                       "prompt_tokens": len(o.prompt_token_ids), "secs": round(time.time() - tt, 2),
                       "answer": ans, **info}
                with open(raw_f, "a") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(f"[{k}] {ch} t={t0:.0f}-{t1:.0f} {rec['prompt_tokens']} tok {rec['secs']}s parsed={info['parsed']}",
                      flush=True)
            k += 1
            if a.limit_windows and k >= a.limit_windows:
                break
        if a.variant == "no_ontology":
            all_preds += W.preds_no_ontology(state, ch)
        else:
            from verdict.reasoning.asp_runner import solve
            model = solve(["asp/zone.lp", "asp/relations.lp", "ontology/build/facts.lp"],
                          W.asp_facts(state, t_end=plan[-1][1] if plan else None))
            all_preds += W.preds_from_asp(state, ch, model)
        json.dump({"regs": state.regs, "events": state.events}, open(os.path.join(out, f"state_{ch}.json"), "w"),
                  indent=1)
        if a.limit_windows and k >= a.limit_windows:
            break
    json.dump(all_preds, open(os.path.join(out, "preds.json"), "w"), indent=1)
    print("RUN_DONE", len(all_preds), "predictions")


if __name__ == "__main__":
    main()
