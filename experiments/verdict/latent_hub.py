"""Experiment "VERDICT, latent channel" and its controls (PLAN.md §6 #3, LATENT_HUB_RESEARCH.md).

All variants fine-tune Qwen3.5-4B with LoRA on the SAME train forms (gold-derived, verdict.sv.forms), same prompts, same
images, same hyper-parameters. Channels:
  text          JSON packet with ids + images (the zero-shot text channel of run_vlm_perception, now with LoRA)
  text_serial   text + the experts' outputs written as rounded text (verdict.sv.hub.serialise)   <- key control
  latent        text + hub soft tokens (verdict.sv.hub, encoder or mlp kind)
Training: stage 1 (latent only): hub alone, LLM + LoRA frozen, on auto-generated feature-caption QA (text only, so
the answer can only come from the tokens); stage 2: LoRA + hub on the task forms, early stopping on val loss.
Inference feature modes (latent): normal | null (expert tokens replaced by the learned null) | shuffle (features
permuted across items) -> controls 5 and 6 of the research note.

    python experiments/verdict/latent_hub.py build --split train|val|test
    python experiments/verdict/latent_hub.py train --channel latent --hub encoder --run hub_enc_s0 [--seed 0]
    python experiments/verdict/latent_hub.py infer --run hub_enc_s0 --split val [--feat normal|null|shuffle]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import yaml  # noqa: E402

import sv_bench as B  # noqa: E402
import sv_junctions as SJ  # noqa: E402
from streetview_tracks_vs_labels import build_tracks  # noqa: E402
from verdict.eval import streetview as sv  # noqa: E402
from verdict.eval.streetview import load_config  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.sv import evidence as EV  # noqa: E402
from verdict.sv import forms as FM  # noqa: E402
from verdict.sv import hub as H  # noqa: E402
from verdict.sv import vlm_window as W  # noqa: E402

MODEL = os.environ.get("VERDICT_HUB_MODEL", "Qwen/Qwen3.5-4B")   # 30/11: other VLMs (Gemma-4-E4B); Qwen path unchanged
PLACEHOLDERS_SET = False
# Gemma-4 E-series adds a per-layer embedding (PLE) looked up by token id. For its own image / audio soft tokens Gemma uses
# the PLE of the pad token at those positions; with VERDICT_PLE_PAD=1 the latent placeholders are treated the same way
# (otherwise they carry the PLE row of a never-trained <unusedN> token into every layer). 30/11.
PLE_PAD = os.environ.get("VERDICT_PLE_PAD", "0") == "1"


def is_qwen():
    return "qwen" in MODEL.lower()


def use_reserved_placeholders():
    """Models with per-layer embedding tables over the vocabulary (Gemma-4 E-series) must not grow the vocabulary;
    their reserved <unusedN> tokens serve as placeholders instead."""
    global PLACEHOLDERS_SET
    if not is_qwen() and not PLACEHOLDERS_SET:
        H.PLACEHOLDER = {"sign": "<unused0>", "junction": "<unused1>", "traffic": "<unused2>"}
        PLACEHOLDERS_SET = True
HUBDIR = "results/verdict/hub"
CLS_W = "runs/classify/results/verdict/perception/cls/weights/best.pt"
CLASS_NAMES = ("P.102", "P.127", "P.130", "P.131a", "other")
SIGN_FORM = ('Fill this form for the sign. Reply with JSON only: {"code": "<P.130|P.131a|P.127|P.102|other>", '
             '"governs_my_road": "<yes|no|unsure>", "evidence": ["<ids>"]}. governs_my_road: does this sign regulate '
             'the carriageway the car is driving on (yes), or a side road, the other direction, a lane the car is not in, '
             'or the head of a median (no)?')


# ----------------------------------------------------------------------------------------------------- build
def build(split):
    """split: train | val | test (streetview) or rb (the 24 RoadBuddy clips, train only; detector codes, no P2)."""
    import cv2
    import perception_junction as PJ
    import run_vlm_perception as RV
    from ultralytics import YOLO
    from verdict.sv.data import DATASETS, index_for
    onto = load_ontology("ontology")
    ds = DATASETS["rb" if split == "rb" else "streetview"]
    cfg, idx, _ = index_for("rb" if split == "rb" else "streetview")
    clips = list(idx) if split == "rb" else yaml.safe_load(open("configs/datasets/streetview_splits.yaml"))[split]
    events = EV.sign_events(idx, clips, ds["dets"], onto.class_map(), build_tracks)
    codes = json.load(open("results/verdict/perception/event_codes.json")) if split != "rb" else {}
    for e in events:
        e["code"] = codes.get(f"{e['clip']}|{e['first_f']}", e["detector_code"])
        if split == "rb":
            e["id"] = "R" + e["id"][1:]            # keep ids distinct from streetview ids
    junc = EV.junction_candidates(idx, clips, ds["seg"], SJ.features, SJ.runs)
    if split == "rb":
        for j in junc:
            j["id"] = "Q" + j["id"][1:]
    cands = RV.needed_candidates(events, junc)
    labels = [r for r in sv.load_labels(ds["labels"], idx, {c: onto.extent_kind(c) for c in onto.main_codes()},
                                        pattern=ds["pattern"])
              if r["clip"] in set(clips) and r["decision"] == "keep" and r["sign"] in EV.SCOPE]
    if split == "rb":
        # RoadBuddy v2 labels carry no applies_to_ego_road; they list the regulations of the ego road (lane_scope ALL),
        # so segment signs are taken as applies = yes. P.102 stays unknown (no target): no guessing (LOG 29/11).
        for r in labels:
            if r["applies"] is None and r["zone_kind"] == "segment":
                r["applies"] = "yes"
    d = os.path.join(HUBDIR, split)
    os.makedirs(os.path.join(d, "img"), exist_ok=True)
    vid = RV.Video(cfg)
    frames_idx = json.load(open(os.path.join(ds["frames"], "index.json")))
    cls = YOLO(CLS_W)
    emb = {}
    cls.model.model[-1].linear.register_forward_hook(lambda m, i, o: emb.__setitem__("x", i[0].detach().cpu().numpy()))
    samples, feats = [], {}
    for e in events:
        paths = []
        for k, (cap, img) in enumerate(RV.sign_images(vid, e)):
            p = os.path.join(d, "img", f"{e['id']}_{k}.jpg")
            cv2.imwrite(p, img)
            paths.append((cap, p))
        probs, embs = [], []
        for f in EV.best_frames(e["boxes"], 4):
            im = vid.frame(e["clip"], f)
            if im is None:
                continue
            x1, y1, x2, y2 = e["boxes"][str(f)]
            r = cls.predict(im[int(y1):int(y2), int(x1):int(x2)], imgsz=128, verbose=False)[0]
            probs.append(r.probs.data.cpu().numpy()); embs.append(emb["x"][0])
        fs = sorted(int(f) for f in e["boxes"])
        im0 = vid.frame(e["clip"], fs[-1])
        FH, FW = (im0.shape[:2] if im0 is not None else (720, 1280))     # normalise by the real frame size
        geo = []
        for f in (fs[0], EV.best_frames(e["boxes"], 1)[0], fs[-1]):
            x1, y1, x2, y2 = e["boxes"][str(f)]
            geo += [(x1 + x2) / 2 / FW, (y1 + y2) / 2 / FH, (x2 - x1) / FW, (y2 - y1) / FH]
        geo += [(e["last_t"] - e["first_t"]) / 10, len(fs) / 50, e["score"]]
        feats[f"s|{e['id']}|crops"] = np.array(embs if embs else [np.zeros(1280)], dtype=np.float32)
        feats[f"s|{e['id']}|probs"] = np.mean(probs, 0).astype(np.float32) if probs else np.zeros(5, np.float32)
        feats[f"s|{e['id']}|geo"] = np.array(geo, dtype=np.float32)
        g = FM.match_event(e, labels)
        target = None
        if g is not None and g["applies"] in ("yes", "no"):
            target = json.dumps({"code": g["sign"], "governs_my_road": g["applies"], "evidence": [e["id"]]})
        samples.append({"kind": "sign", "id": e["id"], "chain": e["chain"], "packet": RV.sign_packet(e),
                        "images": paths, "target": target, "gold_key": g["key"] if g else None})
    zone = [r for r in labels if r["zone_kind"] == "segment" and r["applies"] == "yes" and r["end_t"] is not None]
    seg = {}
    for j in cands:
        if j["clip"] not in seg:
            z = np.load(os.path.join(ds["seg"], j["clip"] + ".npz"))
            seg[j["clip"]] = (z["frames"], PJ.frame_features(z["sem"]))
        fr, F = seg[j["clip"]]
        i = int(np.argmin(np.abs(fr - j["frame"])))
        feats[f"j|{j['id']}|seq"] = F[np.clip(np.arange(i - 4, i + 5), 0, len(F) - 1)].astype(np.float32)
        feats[f"j|{j['id']}|flags"] = np.array([float("crosswalk" in j["cues"]), float("side_opening" in j["cues"])],
                                               np.float32)
        paths = []
        for k, (lab, img) in enumerate(RV.junction_frames(j, frames_idx, ds["frames"])):
            p = os.path.join(d, "img", f"{j['id']}_{k}.jpg")
            cv2.imwrite(p, img)
            paths.append((lab, p))
        lab = None
        for g in zone:
            if g["chain"] != j["chain"]:
                continue
            if abs(j["t"] - g["end_t"]) <= FM.TOL_S:
                lab = "intersection"
            elif g["pass_t"] + 1.0 < j["t"] < g["end_t"] - FM.TOL_S and lab != "intersection":
                lab = "none"
        samples.append({"kind": "junction", "id": j["id"], "chain": j["chain"], "t": j["t"], "cues": j["cues"],
                        "images": paths, "target": lab})
    with open(os.path.join(d, "samples.jsonl"), "w") as fh:
        for s in samples:
            fh.write(json.dumps(s) + "\n")
    np.savez(os.path.join(d, "feats.npz"), **feats)
    json.dump({"events": [{k: e[k] for k in ("id", "clip", "chain", "code", "detector_code", "score", "first_f",
                                              "pass_t", "first_t", "last_t")} for e in events],
               "junction_candidates": cands}, open(os.path.join(d, "packets.json"), "w"))
    n_t = Counter_targets(samples)
    print(f"{split}: {len(samples)} samples, targets {n_t}")


def Counter_targets(samples):
    from collections import Counter
    return dict(Counter((s["kind"], (json.loads(s["target"])["governs_my_road"] if s["kind"] == "sign" else s["target"]))
                        for s in samples if s["target"] is not None))


def load_feats(split):
    z = np.load(os.path.join(HUBDIR, split, "feats.npz"))
    out = {}
    for k in z.files:
        kind, sid, name = k.split("|")
        out.setdefault((kind, sid), {})[name] = z[k]
    return out


def item_feat(feats, s):
    if s["kind"] == "sign":
        return "sign", feats[("s", s["id"])]
    return "junction", feats[("j", s["id"])]


# ----------------------------------------------------------------------------------------------- prompts
def messages(s, rules, channel, feat, drop_images=False):
    from PIL import Image
    import run_vlm_perception as RV
    expert, f = feat
    extra = []
    if channel == "latent3":       # v3: matched text for every expert + latent tokens only for the junction pattern
        extra.append({"type": "text", "text": f"Perception ({expert} expert) for {s['id']}: " + H.serialise(expert, f)})
        if expert == "junction":
            extra.append({"type": "text", "text": f"Perception latent (junction pattern) for {s['id']}: "
                                                  + H.PLACEHOLDER["junction"] * H.JunctionAdapterV3.K_V3})
    elif channel == "latent":
        extra.append({"type": "text", "text": f"Perception latent ({expert} expert) for {s['id']}: "
                                              + H.PLACEHOLDER[expert] * H.n_tokens(expert)})
    elif channel == "text_serial":
        extra.append({"type": "text", "text": f"Perception ({expert} expert) for {s['id']}: " + H.serialise(expert, f)})
    content = []
    if s["kind"] == "sign":
        content.append({"type": "text", "text": "Evidence packet:\n" + json.dumps(s["packet"])})
        content += extra
        for cap, p in s["images"]:
            content += [{"type": "text", "text": f"{s['id']}: {cap}"}, {"type": "image", "image": Image.open(p)}]
        content.append({"type": "text", "text": SIGN_FORM})
    else:
        for lab, p in ([] if drop_images else s["images"]):
            content += [{"type": "text", "text": lab}, {"type": "image", "image": Image.open(p)}]
        content += extra
        cues = "; ".join(RV.CUE_TEXT.get(c, c) for c in s["cues"]) or "none"
        content.append({"type": "text", "text": RV.JUNCTION_FORM.format(jid=s["id"], t=s["t"], cues=cues)})
    return [{"role": "system", "content": [{"type": "text", "text": rules}]}, {"role": "user", "content": content}]


def caption_qa(expert, f):
    """Stage-1 feature captions (answers computed from the features themselves)."""
    qs = []
    if expert == "sign":
        p, g = f["probs"], f["geo"]
        qs.append(("Which sign class does the sign expert see? Answer with the code.", CLASS_NAMES[int(np.argmax(p))]))
        qs.append(("At its last sighting, is the sign on the left or the right half of the image?",
                   "left" if g[8] < 0.5 else "right"))
        qs.append(("At its last sighting, is the sign in the upper or the lower half of the image?",
                   "upper" if g[9] < 0.5 else "lower"))
        qs.append(("For how many whole seconds was the sign visible?", str(int(round(g[12] * 10)))))
    else:
        mid = f["seq"][4]
        qs.append(("Does the segmentation see a crosswalk ahead at this moment? yes or no", "yes" if mid[0] > 0.02 else "no"))
        qs.append(("Does the road surface reach the right image edge at this moment? yes or no",
                   "yes" if max(mid[3], mid[8], mid[13]) > 0.5 else "no"))
        qs.append(("Does the road surface reach the left image edge at this moment? yes or no",
                   "yes" if max(mid[1], mid[6], mid[11]) > 0.5 else "no"))
    return qs


# ------------------------------------------------------------------------------------------------- model
def load(channel, hub_kind, emb_dtype=None):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    use_reserved_placeholders()
    proc = AutoProcessor.from_pretrained(MODEL)
    model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda:0")
    hub = inj = None
    if channel == "latent3":
        proc.tokenizer.add_special_tokens({"additional_special_tokens": [H.PLACEHOLDER["junction"]]})
        model.resize_token_embeddings(len(proc.tokenizer))
        emb = model.get_input_embeddings().weight
        emb_norm = float(emb[:-1].float().norm(dim=1).mean())
        layers = tuple(int(x) for x in os.environ.get("VERDICT_V3_LAYERS", "11,15,19").split(",") if x)
        hub = H.JunctionAdapterV3(model.config.text_config.hidden_size, emb_norm, layers=layers).to("cuda:0")
        inj = H.LayerInjector(model, proc.tokenizer, hub, H.PLACEHOLDER["junction"])
        return model, proc, hub, inj
    if channel == "latent" and not is_qwen():
        # reserved tokens, no resize; the norm is measured on the embedding OUTPUT (Gemma scales embeddings in forward).
        # The reserved tokens exist in the vocabulary but are split as plain text unless declared special (30/11).
        n = len(proc.tokenizer)
        proc.tokenizer.add_special_tokens({"additional_special_tokens": list(H.PLACEHOLDER.values())})
        assert len(proc.tokenizer) == n, "placeholders must be existing tokens (no vocabulary growth)"
        with torch.no_grad():
            ids = torch.arange(1000, 3000, device="cuda:0")[None]
            emb_norm = float(model.get_input_embeddings()(ids)[0].float().norm(dim=1).mean())
        hub = H.Hub(model.config.text_config.hidden_size, emb_norm, ["sign", "junction"], kind=hub_kind).to("cuda:0")
        inj = H.Injector(model, proc.tokenizer)
        if PLE_PAD:
            ple = next(m for n, m in model.named_modules() if n.endswith("language_model.embed_tokens_per_layer"))
            pad = model.config.text_config.pad_token_id
            ph = torch.tensor([proc.tokenizer.convert_tokens_to_ids(t) for t in H.PLACEHOLDER.values()], device="cuda:0")

            def ple_hook(module, inputs, output):
                mask = torch.isin(inputs[0], ph)
                if not mask.any():
                    return output
                out = output.clone()
                out[mask] = module(torch.tensor([[pad]], device=out.device))[0, 0].to(out.dtype)
                return out
            ple.register_forward_hook(ple_hook)
        return model, proc, hub, inj
    if channel == "latent":
        proc.tokenizer.add_special_tokens({"additional_special_tokens": list(H.PLACEHOLDER.values())})
        model.resize_token_embeddings(len(proc.tokenizer))
        emb = model.get_input_embeddings().weight
        emb_norm = float(emb[:-len(H.PLACEHOLDER)].float().norm(dim=1).mean())
        hub = H.Hub(model.config.text_config.hidden_size, emb_norm, ["sign", "junction"], kind=hub_kind).to("cuda:0")
        inj = H.Injector(model, proc.tokenizer)
    return model, proc, hub, inj


def encode(proc, msgs, target=None):
    prompt = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False, enable_thinking=False)
    imgs = [c["image"] for m in msgs for c in m["content"] if c.get("type") == "image"] or None
    if target is None:
        return proc(text=[prompt], images=imgs, return_tensors="pt"), None
    if is_qwen():
        full = prompt + target + "<|im_end|>"
    else:                                   # end-of-turn marker from the model's own chat template
        full = proc.apply_chat_template(msgs + [{"role": "assistant", "content": [{"type": "text", "text": target}]}],
                                        tokenize=False, enable_thinking=False)
        assert full.startswith(prompt), "chat template does not extend the generation prompt"
    enc = proc(text=[full], images=imgs, return_tensors="pt")
    n = proc(text=[prompt], images=imgs, return_tensors="pt")["input_ids"].shape[1]
    labels = enc["input_ids"].clone()
    labels[:, :n] = -100
    return enc, labels


def step_loss(model, proc, hub, inj, s, rules, channel, feat, target, mode, opts=None, return_out=False):
    import torch
    opts = opts or {}
    drop_img = channel == "latent3" and mode == "train" and s["kind"] == "junction" and \
        random.random() < opts.get("img_drop", 0.0)
    enc, labels = encode(proc, messages(s, rules, channel, feat, drop_images=drop_img), target)
    enc, labels = enc.to("cuda:0"), labels.to("cuda:0")
    if channel == "latent3":
        inj.tokens = hub.tokens(feat[1], "cuda:0", torch.bfloat16, mode, opts.get("feat_drop", 0.0)) \
            if feat[0] == "junction" else None
    elif hub is not None:
        inj.pending = {feat[0]: hub.tokens(feat[0], feat[1], "cuda:0", torch.bfloat16, mode)}
    if return_out:                         # distillation: logits only on the answer span (full L x V logits OOM'd with
        out = target_logits(model, enc, labels)                                        # the teacher on GPU, 29/11 02:26)
    else:
        out = model(**enc, labels=labels)
    # latent3: keep inj.tokens set until the next call. With gradient checkpointing the decoder layers are recomputed
    # during backward, and the layer hooks must inject the same tokens again (clearing them here made the recompute
    # differ: CheckpointError, run of 28/11 22:20). Every call sets inj.tokens explicitly (None for sign samples).
    if channel != "latent3" and inj is not None:
        inj.pending = None
    return out if return_out else out.loss


def target_logits(model, enc, labels):
    """(CE loss, logits [T, V]) where row t predicts answer token t (causal shift applied). Same mean CE as HF's
    labels= loss, but only the last K positions are projected to the vocabulary (logits_to_keep)."""
    import torch
    n = int((labels[0] != -100).nonzero()[0])              # first answer token
    tgt = labels[0, n:]
    logits = model(**enc, logits_to_keep=labels.shape[1] - n + 1).logits[0, :-1]   # positions n-1 .. L-2
    loss = torch.nn.functional.cross_entropy(logits.float(), tgt)
    return loss, logits


# ------------------------------------------------------------------------------------------------- train
def train(a):
    import torch
    from peft import LoraConfig, get_peft_model
    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
    out = os.path.join("results/verdict", a.run)
    os.makedirs(out, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    json.dump({**vars(a), "commit": commit, "model": MODEL, "ple_pad": PLE_PAD}, open(os.path.join(out, "config.json"), "w"), indent=1)
    rules = W.TASK + "\n\n" + W.ontology_rules(load_ontology("ontology"))
    tr = [json.loads(l) for l in open(os.path.join(HUBDIR, "train", "samples.jsonl"))]
    va = [json.loads(l) for l in open(os.path.join(HUBDIR, "val", "samples.jsonl"))]
    ftr, fva = load_feats("train"), load_feats("val")
    if a.with_rb:                                   # + the 24 RoadBuddy clips (train only)
        tr += [json.loads(l) for l in open(os.path.join(HUBDIR, "rb", "samples.jsonl"))]
        ftr.update(load_feats("rb"))
    tr_t = [s for s in tr if s["target"] is not None]
    va_t = [s for s in va if s["target"] is not None]
    model, proc, hub, inj = load(a.channel, a.hub)
    log = open(os.path.join(out, "train_log.jsonl"), "w")

    # stage 1: hub only, LLM frozen, text-only caption QA (v1/v2 hub only)
    if hub is not None and a.channel == "latent" and a.stage1_epochs > 0:
        for p in model.parameters():
            p.requires_grad_(False)
        opt = torch.optim.AdamW(hub.parameters(), lr=3e-4, weight_decay=0.01)
        qa = []
        for s in tr:
            ex, f = item_feat(ftr, s)
            qa += [(s, ex, f, q, ans) for q, ans in caption_qa(ex, f)]
        for ep in range(a.stage1_epochs):
            random.shuffle(qa)
            tot = 0.0
            for i, (s, ex, f, q, ans) in enumerate(qa):
                msgs = [{"role": "user", "content": [{"type": "text", "text": f"Perception latent ({ex} expert): "
                                                      + H.PLACEHOLDER[ex] * H.n_tokens(ex) + "\n" + q}]}]
                enc, labels = encode(proc, msgs, ans)
                inj.pending = {ex: hub.tokens(ex, f, "cuda:0", torch.bfloat16, "normal")}
                loss = model(**enc.to("cuda:0"), labels=labels.to("cuda:0")).loss
                inj.pending = None
                (loss / 8).backward()
                tot += loss.item()
                if (i + 1) % 8 == 0:
                    opt.step(); opt.zero_grad()
            log.write(json.dumps({"stage": 1, "epoch": ep, "loss": tot / len(qa)}) + "\n"); log.flush()
            print(f"stage1 epoch {ep}: {tot / len(qa):.4f} ({len(qa)} QA)", flush=True)

    # stage 2: LoRA (+ hub) on the task forms, early stopping on val loss
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    lcfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                      target_modules=r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)")
    model = get_peft_model(model, lcfg)
    groups = [{"params": [p for p in model.parameters() if p.requires_grad], "lr": 1e-4}]
    if hub is not None and a.channel == "latent3":
        # v3b (29/11): v3 with one lr of 2e-4 left the zero-initialised layer gates at ~0.002 after training (the
        # latent path was effectively unused). Scalar gates get their own high lr (LLaMA-Adapter-style), the adapter 1e-3.
        gates = [p for n, p in hub.named_parameters() if "gate" in n]
        rest = [p for n, p in hub.named_parameters() if "gate" not in n]
        groups += [{"params": gates, "lr": a.gate_lr}, {"params": rest, "lr": a.adapter_lr}]
    elif hub is not None:
        groups.append({"params": list(hub.parameters()), "lr": 2e-4})
    opt = torch.optim.AdamW(groups, weight_decay=0.0)
    teacher = None
    if a.distill_from:                     # KL self-distillation from the text_serial teacher (LATENT_V3_RESEARCH.md)
        from peft import PeftModel
        tm, _, _, _ = load("text_serial", "encoder")
        teacher = PeftModel.from_pretrained(tm, os.path.join("results/verdict", a.distill_from, "lora")).eval()
        for p_ in teacher.parameters():
            p_.requires_grad_(False)
    opts = {"feat_drop": a.feat_drop, "img_drop": a.img_drop}
    best, bad = 1e9, 0
    for ep in range(a.epochs):
        model.train()
        if hub is not None:
            hub.train()
        random.shuffle(tr_t)
        tot = 0.0
        lam = a.distill_w * max(0.2, 1.0 - ep / max(1, a.epochs - 1))      # annealed distillation weight
        for i, s in enumerate(tr_t):
            if teacher is None:
                loss = step_loss(model, proc, hub, inj, s, rules, a.channel, item_feat(ftr, s), s["target"], "train",
                                 opts)
            else:
                ce, slog = step_loss(model, proc, hub, inj, s, rules, a.channel, item_feat(ftr, s), s["target"],
                                     "train", opts, return_out=True)
                with torch.no_grad():
                    tenc, tlab = encode(proc, messages(s, rules, "text_serial", item_feat(ftr, s)), s["target"])
                    _, tlog = target_logits(teacher, tenc.to("cuda:0"), tlab.to("cuda:0"))
                # the student vocabulary is larger (added placeholder token, resized embeddings); those rows never occur
                # in targets, so compare on the teacher's vocabulary (run of 29/11 02:22 failed on 248320 vs 248078)
                V = min(tlog.shape[-1], slog.shape[-1])
                tlog, slog = tlog[..., :V], slog[..., :V]
                n = min(len(tlog), len(slog))
                kl = torch.nn.functional.kl_div(torch.log_softmax(slog[:n].float(), -1),
                                                torch.log_softmax(tlog[:n].float(), -1), log_target=True,
                                                reduction="batchmean")
                loss = ce + lam * kl
            (loss / a.accum).backward()
            tot += loss.item()
            if (i + 1) % a.accum == 0:
                opt.step(); opt.zero_grad()
        model.eval()
        if hub is not None:
            hub.eval()
        with torch.no_grad():
            vl = sum(step_loss(model, proc, hub, inj, s, rules, a.channel, item_feat(fva, s), s["target"],
                               "normal").item() for s in va_t) / len(va_t)
        log.write(json.dumps({"stage": 2, "epoch": ep, "train_loss": tot / len(tr_t), "val_loss": vl}) + "\n")
        log.flush()
        print(f"stage2 epoch {ep}: train {tot / len(tr_t):.4f} val {vl:.4f}", flush=True)
        if vl < best - 1e-4:
            best, bad = vl, 0
            model.save_pretrained(os.path.join(out, "lora"))
            if hub is not None:
                torch.save(hub.state_dict(), os.path.join(out, "hub.pt"))
        else:
            bad += 1
            if bad >= 2:
                break
    print("TRAIN_DONE", len(tr_t), "train forms; best val loss", round(best, 4))


# ------------------------------------------------------------------------------------------------- infer
def infer(a):
    import torch
    from peft import PeftModel
    import run_vlm_perception as RV
    cfg = json.load(open(os.path.join("results/verdict", a.run, "config.json")))
    global MODEL, PLE_PAD
    MODEL = cfg.get("model", MODEL)                 # infer with the model the run was trained with
    PLE_PAD = cfg.get("ple_pad", False)
    model, proc, hub, inj = load(cfg["channel"], cfg["hub"])
    model = PeftModel.from_pretrained(model, os.path.join("results/verdict", a.run, "lora")).eval()
    if hub is not None:
        hub.load_state_dict(torch.load(os.path.join("results/verdict", a.run, "hub.pt")))
        hub.eval()
    rules = W.TASK + "\n\n" + W.ontology_rules(load_ontology("ontology"))
    samples = [json.loads(l) for l in open(os.path.join(HUBDIR, a.split, "samples.jsonl"))]
    feats = load_feats(a.split)
    if a.feat == "shuffle":                          # permute features across items of the same kind
        rng = random.Random(0)
        for kind in ("s", "j"):
            keys = [k for k in feats if k[0] == kind]
            vals = [feats[k] for k in keys]
            rng.shuffle(vals)
            feats.update(dict(zip(keys, vals)))
    out = os.path.join("results/verdict", f"{a.run}_{a.split}" + ("" if a.feat == "normal" else f"_{a.feat}"))
    os.makedirs(out, exist_ok=True)
    word_ids = {w: proc.tokenizer.encode(w, add_special_tokens=False)[0] for w in ("intersection", "alley", "none")}
    sign_forms, pint = {}, {}
    fs, fj = open(os.path.join(out, "raw_sign.jsonl"), "w"), open(os.path.join(out, "raw_junction.jsonl"), "w")
    t0 = time.time()
    mode = "null" if a.feat == "null" else "normal"
    for s in samples:
        feat = item_feat(feats, s)
        enc, _ = encode(proc, messages(s, rules, cfg["channel"], feat))
        enc = enc.to("cuda:0")
        with torch.no_grad():
            if cfg["channel"] == "latent3":
                inj.tokens = hub.tokens(feat[1], "cuda:0", torch.bfloat16, mode) if feat[0] == "junction" else None
            elif hub is not None:
                inj.pending = {feat[0]: hub.tokens(feat[0], feat[1], "cuda:0", torch.bfloat16, mode)}
            if s["kind"] == "sign":
                g = model.generate(**enc, max_new_tokens=96, do_sample=False)
                txt = proc.tokenizer.decode(g[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)
                fm = W.parse_json(txt)
                sign_forms[s["id"]] = fm or {}
                fs.write(json.dumps({"id": s["id"], "parsed": fm is not None, "answer": txt,
                                     "cited": (fm or {}).get("evidence") or [], "available": [s["id"]]}) + "\n")
            else:
                logits = model(**enc).logits[0, -1].float()
                pr = torch.softmax(logits[list(word_ids.values())], 0).cpu().numpy()
                p = {w: round(float(v), 4) for w, v in zip(word_ids, pr)}
                pint[s["id"]] = p
                fj.write(json.dumps({"id": s["id"], "p": p}) + "\n")
            if cfg["channel"] == "latent3":
                inj.tokens = None
            elif inj is not None:
                inj.pending = None
    fs.close(); fj.close()
    pk = json.load(open(os.path.join(HUBDIR, a.split, "packets.json")))
    json.dump({"signs": [], "junction_candidates": pk["junction_candidates"]}, open(os.path.join(out, "packets.json"), "w"))
    conf = RV.junction_events(pk["junction_candidates"], pint, a.thr)
    preds = RV.assemble(pk["events"], sign_forms, conf, out)
    json.dump(preds, open(os.path.join(out, "preds.json"), "w"), indent=1)
    json.dump({**cfg, "infer_split": a.split, "thr": a.thr, "feat": a.feat}, open(os.path.join(out, "config.json"), "w"),
              indent=1)
    print(f"INFER_DONE {len(samples)} samples in {time.time() - t0:.0f}s -> {out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--split", required=True)
    t = sub.add_parser("train")
    t.add_argument("--channel", choices=["text", "text_serial", "latent", "latent3"], required=True)
    t.add_argument("--hub", choices=["encoder", "mlp"], default="encoder")
    t.add_argument("--run", required=True); t.add_argument("--seed", type=int, default=0)
    t.add_argument("--epochs", type=int, default=6); t.add_argument("--stage1_epochs", type=int, default=3)
    t.add_argument("--accum", type=int, default=8)
    t.add_argument("--with_rb", action="store_true", help="add the 24 RoadBuddy clips to training")
    t.add_argument("--distill_from", default=None, help="text_serial run used as KL teacher (latent3)")
    t.add_argument("--distill_w", type=float, default=1.0)
    t.add_argument("--feat_drop", type=float, default=0.3, help="latent3: replace junction tokens by null")
    t.add_argument("--img_drop", type=float, default=0.3, help="latent3: drop junction images")
    t.add_argument("--gate_lr", type=float, default=1e-2, help="latent3: lr of the scalar gates")
    t.add_argument("--adapter_lr", type=float, default=1e-3, help="latent3: lr of the junction adapter")
    i = sub.add_parser("infer"); i.add_argument("--run", required=True); i.add_argument("--split", required=True)
    i.add_argument("--thr", type=float, default=0.15)
    i.add_argument("--feat", choices=["normal", "null", "shuffle"], default="normal")
    a = ap.parse_args()
    {"build": lambda: build(a.split), "train": lambda: train(a), "infer": lambda: infer(a)}[a.cmd]()


if __name__ == "__main__":
    main()
