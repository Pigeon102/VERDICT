"""Experiment "VLM + perception, text channel" (PLAN.md §6 #2) and the reference "Perception + rules" (--vlm none).

v2 (29/11, chosen on val): two kinds of forms instead of one form per sign.
  sign form       per perception sign event, from crops + the whole frame + a JSON packet with ids:
                  governs_my_road (yes / no / unsure), plate type, speed (km/h, P.127 only), evidence ids.
  junction form   per junction candidate (loose segmentation heuristic, P4), ONCE, from 3 frames around its time:
                  intersection / alley / none. A junction is a fact about the road, not about one sign; v1 asked it
                  inside every sign form and the answers contradicted each other across forms (ASP abstained on 32/59).
The sign code is a perception fact (P2 classifier): the VLM's code is logged, not used. ASP decides the zones: the end of a
zone is the first VLM-confirmed intersection after the pass (chosen_end), checked by asp/zone.lp + asp/relations.lp
against every confirmed event and the relation rules.

--vlm none   Perception + rules: no VLM; applies = yes (P.102 has no zone by rule); intersections = the strict heuristic
             events (results/streetview/bench/junction_events.json).

    python experiments/verdict/run_vlm_perception.py --vlm Qwen/Qwen3.5-4B --split val --run vlm_perc_text_q4b_val \
        --codes results/verdict/perception/event_codes.json
Writes results/verdict/<run>/: config.json, packets.json, raw_sign.jsonl, raw_junction.jsonl, preds.json,
junction_verdicts.json, asp_model_<chain>.txt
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
SIGN_FORM = """Fill this form for the sign in the evidence packet. Reply with JSON only:
{"code": "<P.130|P.131a|P.127|P.102|other>", "speed_kmh": <number or null>,
 "governs_my_road": "<yes|no|unsure>", "plate": "<none|time|vehicle|text|other>", "evidence": ["<ids you used>"]}
governs_my_road: does this sign regulate the road / carriageway the car is driving on (yes), or a side road, the other
direction, a lane or slip road the car is not in, or the head of a median (no)? Use only ids from the packet."""
JUNCTION_FORM = """These frames show the moment {jid} (t={t:.1f}s) and one second before and after it.
Perception cues at this moment: {cues}.
Is the car passing an intersection at this moment? intersection = a crossing or joining road wide enough for a car
(with or without traffic lights or a crosswalk); alley = a narrow lane, driveway, parking or building entrance;
none = no opening on either side. Answer with one word: intersection, alley or none."""
CUE_TEXT = {"crosswalk": "a crosswalk is marked across the road ahead",
            "side_opening": "the road surface reaches the left or right image edge (an opening on that side)"}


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


def sign_packet(e):
    return {"sign": {"id": e["id"], "perception_code": e["code"], "perception_confidence": round(e["score"], 2),
                     "t_pass": round(e["pass_t"], 1)}}


def sign_messages(sys_prompt, pk, parts):
    content = [{"type": "text", "text": "Evidence packet:\n" + json.dumps(pk)}]
    for cap, img in parts:
        content += [{"type": "text", "text": f"{pk['sign']['id']}: {cap}"}, b64(img)]
    content.append({"type": "text", "text": SIGN_FORM})
    return [{"role": "system", "content": sys_prompt}, {"role": "user", "content": content}]


def junction_messages(sys_prompt, j, frames):
    content = []
    for lab, img in frames:
        content += [{"type": "text", "text": lab}, b64(img)]
    cues = "; ".join(CUE_TEXT.get(c, c) for c in j.get("cues", [])) or "none"
    content.append({"type": "text", "text": JUNCTION_FORM.format(jid=j["id"], t=j["t"], cues=cues)})
    return [{"role": "system", "content": sys_prompt}, {"role": "user", "content": content}]


def junction_frames(j, frames_idx, frames_dir):
    import cv2
    out = []
    pos = frames_idx[j["clip"]]
    i = min(range(len(pos)), key=lambda k: abs(pos[k][0] - j["frame"]))
    for d, lab in ((-2, "1 s before"), (0, "at the moment"), (2, "1 s after")):
        k = min(max(0, i + d), len(pos) - 1)
        img = cv2.imread(os.path.join(frames_dir, j["clip"], f"{pos[k][0]:05d}.jpg"))
        if img is not None:
            out.append((lab, img))
    return out


def needed_candidates(events, junc):
    """Candidates that can end a zone: inside the horizon after a sign that can have one."""
    need = {}
    for e in events:
        if e["code"] == "P.102":
            continue
        for j in EV.candidates_after(junc, e["chain"], e["pass_t"], max_n=50):
            need[j["id"]] = j
    return sorted(need.values(), key=lambda j: (j["chain"], j["t"]))


def asp_facts(events, sign_forms, intersections, applies_default=None):
    """intersections: [(id, t, type)] of confirmed events on this chain."""
    facts = []
    for e in events:
        k = e["id"].lower()
        fm = sign_forms.get(e["id"]) or {}
        facts += [f"regulation({k}).", f'reg_sign({k},"{e["code"]}").', f"start_s({k},{round(e['pass_t'] * SCALE)})."]
        g = applies_default or fm.get("governs_my_road", "unsure")
        facts.append(f"applies({k},{g if g in ('yes', 'no', 'unsure') else 'unsure'}).")
        sp = fm.get("speed_kmh")
        if e["code"] == "P.127" and isinstance(sp, (int, float)) and sp > 0:
            facts.append(f"param({k},{int(sp)}).")
        nxt = [jid for jid, t, typ in intersections if typ == "intersection" and t > e["pass_t"] + 1.0]
        facts.append(f"chosen_end({k},{nxt[0].lower()})." if nxt else f"chosen_open({k}).")
    for jid, t, typ in intersections:
        facts += [f'event({jid.lower()},"{typ}",{round(t * SCALE)}).', f"event_conf({jid.lower()},90)."]
    return facts


def first_token_probs(output):
    """Probability mass of the three answers at the first generated token (vLLM logprobs, top 20)."""
    import math
    lp = output.logprobs[0] if output.logprobs else {}
    mass = {"intersection": 0.0, "alley": 0.0, "none": 0.0}
    for tok in lp.values():
        w = (tok.decoded_token or "").strip().lower()
        p = math.exp(tok.logprob)
        if w and "intersection".startswith(w) and len(w) >= 2:
            mass["intersection"] += p
        elif w and "alley".startswith(w) and len(w) >= 2:
            mass["alley"] += p
        elif w and ("none".startswith(w) or w in ("no",)) and len(w) >= 2:
            mass["none"] += p
    tot = sum(mass.values()) or 1.0
    return {k: round(v / tot, 4) for k, v in mass.items()}


def junction_events(cands, pint, thr):
    """Confirmed events: P(intersection) >= thr -> intersection; else alley if it is the most likely answer."""
    out = []
    for j in cands:
        p = pint.get(j["id"]) or {}
        if p.get("intersection", 0) >= thr:
            out.append((j["id"], j["t"], "intersection", j["chain"]))
        elif p and max(p, key=p.get) == "alley":
            out.append((j["id"], j["t"], "minor_access", j["chain"]))
    return out


def assemble(events, sign_forms, conf_events, out, applies_default=None):
    """Facts -> ASP -> prediction rows, per chain. conf_events: [(id, t, type, chain)] of confirmed junction events."""
    preds = []
    for ch in dict.fromkeys(e["chain"] for e in events):
        evs = [e for e in events if e["chain"] == ch]
        inter = [(i, t, ty) for i, t, ty, c in conf_events if c == ch]
        facts = asp_facts(evs, sign_forms, inter, applies_default=applies_default)
        model = solve(["asp/zone.lp", "asp/relations.lp", "ontology/build/facts.lp"], facts)
        open(os.path.join(out, f"asp_model_{ch}.txt"), "w").write("\n".join(sorted(model)))
        state = W.State()
        for e in evs:
            g = applies_default or (sign_forms.get(e["id"]) or {}).get("governs_my_road", "unsure")
            state.regs[e["id"].lower()] = {"code": e["code"], "t_pass": e["pass_t"], "governs": g}
        for p in W.preds_from_asp(state, ch, model):
            p["confidence"] = round(next(e["score"] for e in evs if e["id"].lower() == p["rid"]), 3)
            p["vlm_code"] = (sign_forms.get(p["rid"].upper()) or {}).get("code")
            preds.append(p)
    return preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vlm", required=True, help="model id, or 'none' for Perception + rules")
    ap.add_argument("--split", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--codes", default=None, help="json {clip|first_frame: code} from the P2 classifier")
    ap.add_argument("--max_model_len", type=int, default=32768)
    ap.add_argument("--thinking", action="store_true")
    ap.add_argument("--junction_thr", type=float, default=0.5, help="P(intersection) threshold (chosen on val)")
    ap.add_argument("--reuse_raw", action="store_true", help="re-assemble from the stored VLM answers (no VLM call)")
    a = ap.parse_args()
    out = os.path.join("results/verdict", a.run)
    os.makedirs(out, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    json.dump({**vars(a), "commit": commit, "pass_offset": EV.PASS_OFFSET, "loose": EV.LOOSE, "protocol": "v2"},
              open(os.path.join(out, "config.json"), "w"), indent=1)
    onto = load_ontology("ontology")
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    clips = yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))[a.split]
    events = EV.sign_events(idx, clips, "results/streetview/dets_gpu", onto.class_map(), build_tracks)
    codes = json.load(open(a.codes)) if a.codes else {}
    for e in events:
        e["code"] = codes.get(f"{e['clip']}|{e['first_f']}", e["detector_code"])

    sign_forms, verdicts = {}, {}
    if a.vlm == "none":
        strict = json.load(open(os.path.join(B.OUT, "junction_events.json")))
        conf_events = [(f"H{i}", j["t"], "intersection", j["chain"]) for i, j in enumerate(strict)
                       if j["clip"] in set(clips)]
    elif a.reuse_raw:
        cands = json.load(open(os.path.join(out, "packets.json")))["junction_candidates"]
        for l in open(os.path.join(out, "raw_sign.jsonl")):
            r = json.loads(l)
            sign_forms[r["id"]] = W.parse_json(r["answer"]) or {}
        pint = {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(out, "raw_junction.jsonl"))}
        conf_events = junction_events(cands, pint, a.junction_thr)
    else:
        from vllm import LLM, SamplingParams
        junc = EV.junction_candidates(idx, clips, SJ.SEG, SJ.features, SJ.runs)
        cands = needed_candidates(events, junc)
        frames_idx = json.load(open("results/verdict/frames_2fps/index.json"))
        vid = Video(cfg)
        sys_prompt = W.TASK + "\n\n" + W.ontology_rules(onto)
        s_msgs, pks = [], []
        for e in events:
            pk = sign_packet(e)
            pks.append(pk)
            s_msgs.append(sign_messages(sys_prompt, pk, sign_images(vid, e)))
        j_msgs = [junction_messages(sys_prompt, j, junction_frames(j, frames_idx, "results/verdict/frames_2fps"))
                  for j in cands]
        json.dump({"signs": pks, "junction_candidates": cands}, open(os.path.join(out, "packets.json"), "w"), indent=0)
        llm = LLM(a.vlm, max_model_len=a.max_model_len, limit_mm_per_prompt={"image": 6},
                  gpu_memory_utilization=0.88, seed=0, max_num_seqs=32)
        kw = {"chat_template_kwargs": {"enable_thinking": a.thinking}}
        t = time.time()
        s_out = llm.chat(s_msgs, SamplingParams(temperature=0, max_tokens=512), **kw)
        j_out = llm.chat(j_msgs, SamplingParams(temperature=0, max_tokens=3, logprobs=20), **kw)
        print(f"{len(s_out)} sign forms, {len(j_out)} junction forms in {time.time() - t:.0f}s", flush=True)
        with open(os.path.join(out, "raw_sign.jsonl"), "w") as fh:
            for e, o in zip(events, s_out):
                txt = o.outputs[0].text
                fm = W.parse_json(txt)
                sign_forms[e["id"]] = fm or {}
                fh.write(json.dumps({"id": e["id"], "parsed": fm is not None, "answer": txt,
                                     "cited": (fm or {}).get("evidence") or [], "available": [e["id"]],
                                     "prompt_tokens": len(o.prompt_token_ids)}, ensure_ascii=False) + "\n")
        pint = {}
        with open(os.path.join(out, "raw_junction.jsonl"), "w") as fh:
            for j, o in zip(cands, j_out):
                probs = first_token_probs(o.outputs[0])
                pint[j["id"]] = probs
                fh.write(json.dumps({"id": j["id"], "answer": o.outputs[0].text, "p": probs}) + "\n")
        conf_events = junction_events(cands, pint, a.junction_thr)
    if a.vlm != "none":
        json.dump({j: (t, ty) for j, t, ty, _ in conf_events}, open(os.path.join(out, "junction_verdicts.json"), "w"),
                  indent=0)
    preds = assemble(events, sign_forms, conf_events, out, applies_default="yes" if a.vlm == "none" else None)
    json.dump(preds, open(os.path.join(out, "preds.json"), "w"), indent=1)
    print("RUN_DONE", len(events), "sign events", len(conf_events), "confirmed events", len(preds), "predictions")


if __name__ == "__main__":
    main()
