"""Experiment "VLM + perception" (PLAN.md §6 #2) and the reference "Perception + rules" (--vlm none).

For every perception sign event the VLM fills ONE form from an evidence packet (ids + crops + candidate junction frames):
    governs_my_road (yes/no/unsure), plate type, a verdict per junction candidate (intersection / alley / none),
    end_event (a candidate id | open | unknown), evidence ids used.
The sign code is a perception fact (D/H type): the VLM's code is logged but not used. ASP (asp/zone.lp +
asp/relations.lp + ontology facts) derives zones, relations and abstentions over each chain.

--vlm none   Perception + rules: no VLM; applies = yes (P.102 has no zone by rule); junctions = the strict heuristic
             events (results/streetview/bench/junction_events.json), end = first of them after the pass (ASP).

    python experiments/verdict/run_vlm_perception.py --vlm Qwen/Qwen3.5-4B --split val --run vlm_perc_text_q4b_val
Writes results/verdict/<run>/: config.json, packets.json, raw.jsonl, preds.json, asp_model_<chain>.txt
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
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import yaml  # noqa: E402

import sv_bench as B  # noqa: E402
import sv_junctions as SJ  # noqa: E402
from streetview_tracks_vs_labels import build_tracks  # noqa: E402
from verdict.eval.streetview import load_config  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.reasoning.asp_runner import solve  # noqa: E402
from verdict.sv import evidence as EV  # noqa: E402
from verdict.sv import vlm_window as W  # noqa: E402

SCALE = 10
FORM = """Fill this form for the sign in the evidence packet. Reply with JSON only:
{"code": "<P.130|P.131a|P.127|P.102|other>", "speed_kmh": <number or null>,
 "governs_my_road": "<yes|no|unsure>", "plate": "<none|time|vehicle|text|other>",
 "junctions": {"<candidate id>": "<intersection|alley|none>", ...},
 "end_event": "<candidate id|open|unknown>", "evidence": ["<ids you used>"]}
Rules: judge every junction candidate from its frame (intersection = a crossing or joining road wide enough for a car;
alley = a lane, driveway or parking entrance; none = no opening). end_event is the first candidate that ends this sign's
zone under the rules, "open" if none of the candidates does, "unknown" if you cannot tell. Use only ids from the packet."""


def b64(img):
    import cv2
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(buf).decode()}}


class Video:
    def __init__(self, cfg):
        self.cfg, self.caps = cfg, {}

    def frame(self, clip, f):
        import cv2
        if clip not in self.caps:
            vp = next(p for d in self.cfg["video_dirs"] for p in [os.path.join(d, clip + ".mp4")] if os.path.exists(p))
            self.caps[clip] = cv2.VideoCapture(vp)
        cap = self.caps[clip]
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
        ok, im = cap.read()
        return im if ok else None


def sign_images(vid, e):
    import cv2
    parts = []
    for f in EV.best_frames(e["boxes"], 2):
        im = vid.frame(e["clip"], f)
        if im is None:
            continue
        x1, y1, x2, y2 = e["boxes"][str(f)]
        w, h = x2 - x1, y2 - y1
        H, W_ = im.shape[:2]
        c = im[max(0, int(y1 - h)):min(H, int(y2 + 2.5 * h)), max(0, int(x1 - 1.2 * w)):min(W_, int(x2 + 1.2 * w))]
        scale = 256 / max(1, c.shape[0])
        parts.append(("close-up of the sign (with the pole and any plate below)",
                      cv2.resize(c, (max(1, int(c.shape[1] * scale)), 256), interpolation=cv2.INTER_CUBIC)))
    f = EV.best_frames(e["boxes"], 1)[0]
    im = vid.frame(e["clip"], f)
    if im is not None:
        x1, y1, x2, y2 = (int(v) for v in e["boxes"][str(f)])
        im = im.copy()
        cv2.rectangle(im, (x1, y1), (x2, y2), (0, 255, 255), 3)
        parts.append(("whole frame, the sign is in the yellow box", cv2.resize(im, (640, 360))))
    return parts


def packet(e, cands):
    return {"sign": {"id": e["id"], "perception_code": e["code"], "perception_confidence": round(e["score"], 2),
                     "t_pass": round(e["pass_t"], 1)},
            "junction_candidates": [{"id": j["id"], "t": round(j["t"], 1), "seconds_after_pass":
                                     round(j["t"] - e["pass_t"], 1), "cues": j["cues"]} for j in cands]}


def messages(sys_prompt, pk, sign_parts, cand_frames):
    content = [{"type": "text", "text": "Evidence packet:\n" + json.dumps(pk)}]
    for cap, img in sign_parts:
        content += [{"type": "text", "text": f"{pk['sign']['id']}: {cap}"}, b64(img)]
    for jid, t, img in cand_frames:
        content += [{"type": "text", "text": f"{jid} (t={t:.1f}):"}, b64(img)]
    content.append({"type": "text", "text": FORM})
    return [{"role": "system", "content": sys_prompt}, {"role": "user", "content": content}]


def asp_for_chain(events, forms, junc_by_id, strict_events=None):
    facts = []
    for e in events:
        k = e["id"].lower()
        fm = forms.get(e["id"]) or {}
        facts += [f"regulation({k}).", f'reg_sign({k},"{e["code"]}").', f"start_s({k},{round(e['pass_t'] * SCALE)})."]
        g = fm.get("governs_my_road", "yes") if strict_events is None else "yes"
        facts.append(f"applies({k},{g if g in ('yes', 'no', 'unsure') else 'unsure'}).")
        sp = fm.get("speed_kmh")
        if isinstance(sp, (int, float)) and sp > 0:
            facts.append(f"param({k},{int(sp)}).")
        if strict_events is not None:
            continue
        end = str(fm.get("end_event", "unknown"))
        if end == "open":
            facts.append(f"chosen_open({k}).")
        elif end in junc_by_id and fm.get("junctions", {}).get(end) in ("intersection", "alley"):
            facts.append(f"chosen_end({k},{end.lower()}).")
        else:
            facts.append(f"chosen_unknown({k}).")
    if strict_events is not None:       # Perception + rules: every strict event is an intersection; ASP's earliest
        for i, j in enumerate(strict_events):
            facts += [f'event(h{i},"intersection",{round(j["t"] * SCALE)}).', f"event_conf(h{i},90)."]
        for e in events:                 # choose the first strict event after the pass (rule), else open
            k = e["id"].lower()
            nxt = [i for i, j in enumerate(strict_events) if j["t"] > e["pass_t"] + 1.0]
            facts.append(f"chosen_end({k},h{nxt[0]})." if nxt else f"chosen_open({k}).")
        return facts
    seen = set()
    for e in events:
        for jid, verdict in ((forms.get(e["id"]) or {}).get("junctions") or {}).items():
            if jid in junc_by_id and jid not in seen and verdict in ("intersection", "alley"):
                seen.add(jid)
                typ = "intersection" if verdict == "intersection" else "minor_access"
                facts += [f'event({jid.lower()},"{typ}",{round(junc_by_id[jid]["t"] * SCALE)}).',
                          f"event_conf({jid.lower()},90)."]
    return facts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vlm", required=True, help="model id, or 'none' for Perception + rules")
    ap.add_argument("--split", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--codes", default=None, help="json {event key: code} from the P2 classifier")
    ap.add_argument("--max_model_len", type=int, default=32768)
    ap.add_argument("--thinking", action="store_true")
    a = ap.parse_args()
    out = os.path.join("results/verdict", a.run)
    os.makedirs(out, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    json.dump({**vars(a), "commit": commit, "pass_offset": EV.PASS_OFFSET, "loose": EV.LOOSE},
              open(os.path.join(out, "config.json"), "w"), indent=1)
    onto = load_ontology("ontology")
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    clips = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))[a.split]
    events = EV.sign_events(idx, clips, "results/streetview/dets_gpu", onto.class_map(), build_tracks)
    codes = json.load(open(a.codes)) if a.codes else {}
    for e in events:
        e["code"] = codes.get(f"{e['clip']}|{e['first_f']}", e["detector_code"])
    junc = EV.junction_candidates(idx, clips, SJ.SEG, SJ.features, SJ.runs)
    junc_by_id = {j["id"]: j for j in junc}

    forms, raws = {}, []
    if a.vlm != "none":
        import cv2
        from vllm import LLM, SamplingParams
        frames_idx = json.load(open("results/verdict/frames_2fps/index.json"))
        vid = Video(cfg)
        sys_prompt = W.TASK + "\n\n" + W.ontology_rules(onto)
        msgs, pks = [], []
        for e in events:
            cands = EV.candidates_after(junc, e["chain"], e["pass_t"])
            cf = []
            for j in cands:      # nearest cached 2 fps frame
                fr = min(frames_idx[j["clip"]], key=lambda x: abs(x[0] - j["frame"]))[0]
                img = cv2.imread(os.path.join("results/verdict/frames_2fps", j["clip"], f"{fr:05d}.jpg"))
                if img is not None:
                    cf.append((j["id"], j["t"], img))
            pk = packet(e, cands)
            pks.append(pk)
            msgs.append(messages(sys_prompt, pk, sign_images(vid, e), cf))
        json.dump(pks, open(os.path.join(out, "packets.json"), "w"), indent=0)
        llm = LLM(a.vlm, max_model_len=a.max_model_len, limit_mm_per_prompt={"image": 20},
                  gpu_memory_utilization=0.88, seed=0)
        t = time.time()
        outs = llm.chat(msgs, SamplingParams(temperature=0, max_tokens=1024),
                        chat_template_kwargs={"enable_thinking": a.thinking})
        print(f"{len(outs)} forms in {time.time() - t:.0f}s", flush=True)
        with open(os.path.join(out, "raw.jsonl"), "w") as fh:
            for e, pk, o in zip(events, pks, outs):
                txt = o.outputs[0].text
                fm = W.parse_json(txt)
                forms[e["id"]] = fm or {}
                avail = {e["id"]} | {j["id"] for j in pk["junction_candidates"]}
                rec = {"id": e["id"], "parsed": fm is not None, "answer": txt,
                       "cited": (fm or {}).get("evidence") or [], "available": sorted(avail),
                       "prompt_tokens": len(o.prompt_token_ids)}
                raws.append(rec)
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    strict = json.load(open(os.path.join(B.OUT, "junction_events.json"))) if a.vlm == "none" else None
    preds = []
    for ch in dict.fromkeys(e["chain"] for e in events):
        evs = [e for e in events if e["chain"] == ch]
        st = [j for j in strict if j["chain"] == ch] if strict is not None else None
        facts = asp_for_chain(evs, forms, junc_by_id, st)
        model = solve(["asp/zone.lp", "asp/relations.lp", "ontology/build/facts.lp"], facts)
        open(os.path.join(out, f"asp_model_{ch}.txt"), "w").write("\n".join(sorted(model)))
        state = W.State()
        for e in evs:
            fm = forms.get(e["id"]) or {}
            state.regs[e["id"].lower()] = {"code": e["code"], "t_pass": e["pass_t"],
                                           "governs": fm.get("governs_my_road", "yes") if strict is None else "yes"}
        for p in W.preds_from_asp(state, ch, model):
            p["confidence"] = round(next(e["score"] for e in evs if e["id"].lower() == p["rid"]), 3)
            p["vlm_code"] = (forms.get(p["rid"].upper()) or {}).get("code")
            preds.append(p)
    json.dump(preds, open(os.path.join(out, "preds.json"), "w"), indent=1)
    print("RUN_DONE", len(events), "sign events", len(junc), "junction candidates", len(preds), "predictions")


if __name__ == "__main__":
    main()
