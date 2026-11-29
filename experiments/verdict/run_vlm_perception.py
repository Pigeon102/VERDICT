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


NO_IMAGES = False      # ablation: text-only evidence packets (does the VLM use the images at all?)


def sign_messages(sys_prompt, pk, parts):
    content = [{"type": "text", "text": "Evidence packet:\n" + json.dumps(pk)}]
    for cap, img in ([] if NO_IMAGES else parts):
        content += [{"type": "text", "text": f"{pk['sign']['id']}: {cap}"}, b64(img)]
    content.append({"type": "text", "text": SIGN_FORM})
    return [{"role": "system", "content": sys_prompt}, {"role": "user", "content": content}]


NO_CUES = False


def junction_messages(sys_prompt, j, frames):
    content = []
    for lab, img in ([] if NO_IMAGES else frames):
        content += [{"type": "text", "text": lab}, b64(img)]
    cues = "; ".join(CUE_TEXT.get(c, c) for c in j.get("cues", [])) or "none"
    form = JUNCTION_FORM.format(jid=j["id"], t=j["t"], cues=cues)
    if NO_CUES:          # ablation: the perception-cue line is removed entirely (not replaced by "none")
        form = "\n".join(l for l in form.split("\n") if not l.startswith("Perception cues"))
    content.append({"type": "text", "text": form})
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


# A confirmed intersection must lie more than END_MARGIN_S after the pass point to be chosen as the zone end. zone.lp
# accepts any event after the start, so an intersection inside (0, END_MARGIN_S] makes ASP abstain (AUDIT B8). 1.0 is the
# value of every reported run; 0.0 is the post-hoc sensitivity analysis (decided after seeing test, reported as such).
END_MARGIN_S = 1.0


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
        nxt = [jid for jid, t, typ in intersections if typ == "intersection" and t > e["pass_t"] + END_MARGIN_S]
        facts.append(f"chosen_end({k},{nxt[0].lower()})." if nxt else f"chosen_open({k}).")
    for jid, t, typ in intersections:
        facts += [f'event({jid.lower()},"{typ}",{round(t * SCALE)}).', f"event_conf({jid.lower()},90)."]
    return facts


# ---------------------------------------------------------------- per-perception ablations (PLAN.md section 8)
def uniform_candidates(events, idx, frames_idx, step=2.0, horizon=120.0):
    """No segmentation (P4 removed): a candidate every `step` s in the horizon after each sign; the VLM judges them all."""
    seen, out, by_chain = set(), [], {}
    for c, pos in idx.items():
        by_chain.setdefault(pos.chain, []).append(c)
    for e in events:
        if e["code"] == "P.102":
            continue
        t = e["pass_t"] + step
        while t <= e["pass_t"] + horizon:
            key = (e["chain"], round(t / step))
            if key not in seen:
                seen.add(key)
                clip = max((c for c in by_chain[e["chain"]] if idx[c].t0 <= t), key=lambda c: idx[c].t0)
                f = int((t - idx[clip].t0) * idx[clip].fps)
                if clip in frames_idx and f < idx[clip].n_frames:
                    out.append({"clip": clip, "chain": e["chain"], "frame": f, "t": t, "cues": []})
            t += step
    out.sort(key=lambda j: (j["chain"], j["t"]))
    for i, j in enumerate(out):
        j["id"] = f"U{i + 1}"
    return out


def traffic_tracks(clip, vdir="results/verdict/vehicles"):
    p = os.path.join(vdir, clip + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def _box_overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def traffic_merge(events, idx, max_gap_s=6.0):
    """P7 (mixed traffic): merge consecutive same-family fragments of one clip when a car / bus / truck covers the
    sign region during the gap (a sign hidden by a bus is one sign, not two). Adds a traffic summary to every event."""
    from verdict.eval.verdict_metrics import family
    cache, out = {}, []
    for e in sorted(events, key=lambda e: (e["clip"], e["first_f"])):
        tr = cache.setdefault(e["clip"], traffic_tracks(e["clip"]))
        m = out[-1] if out else None
        if m and m["clip"] == e["clip"] and family(m["code"]) == family(e["code"]):
            pos = idx[e["clip"]]
            gap = (e["first_f"] - m["last_f"]) / pos.fps
            lb = m["boxes"][str(max(int(f) for f in m["boxes"]))]
            w, h = lb[2] - lb[0], lb[3] - lb[1]
            region = (lb[0] - w, lb[1] - h, lb[2] + w, lb[3] + 2 * h)
            hidden = any(m["last_f"] < row["f"] < e["first_f"] and
                         any(_box_overlap(region, t[3:7]) for t in row["t"] if t[1] in ("bus", "truck", "car"))
                         for row in tr)
            if 0 < gap <= max_gap_s and hidden:
                m["last_f"], m["last_t"] = e["last_f"], e["last_t"]
                m["pass_t"] = max(m["pass_t"], e["pass_t"])
                m["score"] = max(m["score"], e["score"])
                m["boxes"].update(e["boxes"])
                m["occluded_s"] = round(m.get("occluded_s", 0.0) + gap, 1)
                continue
        out.append(dict(e))
    for e in out:
        ids = {}
        for r in cache.get(e["clip"], []):
            if e["first_f"] <= r["f"] <= e["last_f"]:
                for t in r["t"]:
                    ids.setdefault(t[1], set()).add(t[0])
        e["traffic"] = {k: len(v) for k, v in ids.items()}
        e.setdefault("occluded_s", 0.0)
    out.sort(key=lambda e: (e["chain"], e["pass_t"]))
    for i, e in enumerate(out):
        e["id"] = f"S{i + 1}"
    return out


def plate_info(vid, events, weights, drafts):
    """P5 (+ P5b): plate type from the classifier on the pipeline close-up, and the OCR draft."""
    from ultralytics import YOLO
    m = YOLO(weights)
    info = {}
    v3 = "plates_v3" in weights            # v3: star092304 crop geometry, mean over the K closest frames (P5 v3)
    if v3:
        import perception_plates as PL
    for e in events:
        d = drafts.get(f"{e['clip']}|{e['first_f']}", {})
        if v3:
            crops = PL.plate_crops(vid, e)
            if not crops:
                continue
            cls, p = PL.predict_plate(m, crops)
        else:                              # v2 path, kept to reproduce the runs made with it
            parts = sign_images(vid, e)
            if not parts:
                continue
            r = m.predict(parts[0][1], imgsz=160, verbose=False)[0]
            cls, p = m.names[int(r.probs.top1)], float(r.probs.top1conf)
        info[e["id"]] = {"plate_type": cls, "plate_p": round(p, 2),
                         "ocr_draft": d.get("text", ""), "ocr_conf": d.get("conf", 0.0)}
    return info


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
    ap.add_argument("--max_num_seqs", type=int, default=32, help="lower for hybrid / large models (27B: 8)")
    ap.add_argument("--mm_kwargs", default=None, help="JSON for the image processor (e.g. Idefics3 without image splitting)")
    ap.add_argument("--thinking", action="store_true")
    ap.add_argument("--junction_thr", type=float, default=0.5, help="P(intersection) threshold (chosen on val)")
    ap.add_argument("--reuse_raw", action="store_true", help="re-assemble from the stored VLM answers (no VLM call)")
    # per-perception ablations (PLAN.md section 8)
    ap.add_argument("--code_source", choices=["p2", "detector"], default="p2")
    ap.add_argument("--pass_offset", type=int, default=None, help="frames after the last sighting (default: P3 fit)")
    ap.add_argument("--start_at_first", action="store_true", help="zone starts at the first sighting (no pass point)")
    ap.add_argument("--junction_source", choices=["seg", "uniform"], default="seg")
    ap.add_argument("--no_cues", action="store_true")
    ap.add_argument("--no_rules", action="store_true", help="ablation: system prompt without the ontology-generated rules")
    ap.add_argument("--no_images", action="store_true", help="ablation: no images, text-only perception packets")
    ap.add_argument("--plates", default=None, help="P5 plate classifier weights: add plate type + OCR draft")
    ap.add_argument("--traffic", action="store_true", help="P7: merge occluded fragments + traffic summary")
    ap.add_argument("--end_margin", type=float, default=1.0, help="s after the pass before an intersection may end the "
                    "zone (AUDIT B8; 1.0 = reported runs, 0.0 = post-hoc sensitivity)")
    a = ap.parse_args()
    global END_MARGIN_S
    END_MARGIN_S = a.end_margin
    global NO_CUES, NO_IMAGES
    NO_CUES = a.no_cues
    NO_IMAGES = a.no_images
    if a.pass_offset is not None:
        EV.PASS_OFFSET = a.pass_offset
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
    codes = json.load(open(a.codes)) if (a.codes and a.code_source == "p2") else {}
    for e in events:
        e["code"] = codes.get(f"{e['clip']}|{e['first_f']}", e["detector_code"])
        if a.start_at_first:
            e["pass_t"] = e["first_t"]
    if a.traffic:
        events = traffic_merge(events, idx)
    cost = {"sign_events": len(events)}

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
        frames_idx = json.load(open("results/verdict/frames_2fps/index.json"))
        if a.junction_source == "seg":
            junc = EV.junction_candidates(idx, clips, SJ.SEG, SJ.features, SJ.runs)
            cands = needed_candidates(events, junc)
        else:
            cands = uniform_candidates(events, idx, frames_idx)
        vid = Video(cfg)
        pinfo = plate_info(vid, events, a.plates, json.load(open("results/verdict/perception/ocr_drafts.json"))) \
            if a.plates else {}
        sys_prompt = W.TASK if a.no_rules else W.TASK + "\n\n" + W.ontology_rules(onto)   # --no_rules: ablation
        s_msgs, pks = [], []
        for e in events:
            pk = sign_packet(e)
            if e["id"] in pinfo:
                pk["plate"] = pinfo[e["id"]]
            if a.traffic:
                pk["traffic"] = {"road_users_seen_with_the_sign": e["traffic"], "sign_hidden_s": e["occluded_s"]}
            pks.append(pk)
            s_msgs.append(sign_messages(sys_prompt, pk, sign_images(vid, e)))
        j_msgs = [junction_messages(sys_prompt, j, junction_frames(j, frames_idx, "results/verdict/frames_2fps"))
                  for j in cands]
        json.dump({"signs": pks, "junction_candidates": cands,
                   "events": [{k: e[k] for k in ("id", "clip", "chain", "code", "detector_code", "score", "first_f",
                                                  "pass_t", "first_t", "last_t")} for e in events]},
                  open(os.path.join(out, "packets.json"), "w"), indent=0)
        llm = LLM(a.vlm, max_model_len=a.max_model_len, limit_mm_per_prompt={"image": 6},
                  gpu_memory_utilization=0.88, seed=0, max_num_seqs=a.max_num_seqs,
                  mm_processor_kwargs=json.loads(a.mm_kwargs) if a.mm_kwargs else None)
        kw = {"chat_template_kwargs": {"enable_thinking": a.thinking}}
        t = time.time()
        s_out = llm.chat(s_msgs, SamplingParams(temperature=0, max_tokens=512), **kw)
        j_out = llm.chat(j_msgs, SamplingParams(temperature=0, max_tokens=3, logprobs=20), **kw)
        vlm_s = time.time() - t
        print(f"{len(s_out)} sign forms, {len(j_out)} junction forms in {vlm_s:.0f}s", flush=True)
        cost.update({"vlm_calls": len(s_out) + len(j_out), "sign_calls": len(s_out), "junction_calls": len(j_out),
                     "prompt_tokens": sum(len(o.prompt_token_ids) for o in list(s_out) + list(j_out)),
                     "vlm_seconds": round(vlm_s, 1)})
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
    if not a.reuse_raw:
        json.dump(cost, open(os.path.join(out, "cost.json"), "w"), indent=1)
    preds = assemble(events, sign_forms, conf_events, out, applies_default="yes" if a.vlm == "none" else None)
    json.dump(preds, open(os.path.join(out, "preds.json"), "w"), indent=1)
    print("RUN_DONE", len(events), "sign events", len(conf_events), "confirmed events", len(preds), "predictions")


if __name__ == "__main__":
    main()
