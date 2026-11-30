"""Final tables of the paper from stored run outputs only (no number is produced anywhere else).

    python experiments/verdict/make_tables.py            # -> experiments/verdict/RESULTS_TABLES.md + results.json

Every row names its run directories; a missing run is printed as "missing", never estimated.
Tables
  T1  VLM alone (test): 3 models x {no ontology, ontology}
  T2  main comparison (test): Perception + rules | VLM + perception zero-shot | LoRA text | LoRA text-serialised (v2,
      information-matched) | latent v2 MLP | latent v2 encoder | latent v3b | latent v3b + distillation; LoRA rows =
      mean +- sd over seeds, CI from the clip bootstrap of seed 0, junction AUROC mean +- sd (threshold-free, primary
      metric for channels). T2b: paired clip bootstrap of each latent variant against the information-matched text
      control and plain text, paired by seed and gold key / candidate id (Zone IoU and junction AUROC)
  T5  latent-path controls: the same model with perception tokens replaced at inference (null / shuffled)
  Thresholds: every run is re-assembled first with select_thr.py --mode prior (label-free, LOG 29/11).
  T3  ablations of the frozen VERDICT run (computed offline from its stored answers): no ASP, start at first sighting
      (no pass point), no abstention. "No relation rules" cannot change any zone on this data: there is no override
      case (gold relations: 45 overlap, 14 supplement, 0 override), and overlap / supplement leave zones unchanged by
      definition; the table states this instead of printing a number.
  T4  matching-gate sensitivity (15 s) for T1 / T2
"""
from __future__ import annotations

import csv
import json
import os
import statistics
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import score as SC  # noqa: E402
from verdict.eval import verdict_metrics as vm  # noqa: E402
from verdict.eval.metrics import zone_iou  # noqa: E402

R = "results/verdict"
KEYS = ["recall", "precision", "zone_iou_e2e", "correct_at_iou", "end_within_tol", "end_early", "code_acc_matched", "aurc"]


def evaluate(preds, split="test", gate=5.0):
    SC.GATE_S = gate
    zone, nozone, ignore, applies, (lo, hi) = SC.golds_for(split)
    preds = [p for p in preds if p.get("start_s") is not None and lo - gate <= p["start_s"] <= hi + gate
             and p.get("sign") in SC.SCOPE]
    preds = SC.drop_ignored(preds, ignore, keep=zone + nozone)
    zp = [p for p in preds if p.get("sign") != "P.102"]
    zs = vm.zone_scores(zone, zp, gate_s=gate)
    fz = vm.false_zone_rate(nozone, preds, gate_s=gate)
    ap = SC.applies_pairs(applies, preds)
    bs = vm.binary_scores([x["gold"] for x in ap], [x["pred"] for x in ap])
    res = vm.match_family(zone, zp, gate)
    rows = []
    for m in res.matches:
        iou, early = 0.0, None
        if m.status == "decided":
            z = m.pred["zone"]
            iou = zone_iou((z[0], z[1]), (m.gold["zone"][0], m.gold["zone"][1]), m.gold["clip_end"])
            if m.gold["zone"][1] is not None:          # same definition as vm.zone_scores (tol 3 s)
                early = int(z[1] is not None and z[1] - m.gold["zone"][1] < -3.0)
        code = int(m.pred["code"] == m.gold["code"]) if m.pred is not None else None
        rows.append({"key": m.gold["key"], "iou": iou, "early": early, "code": code,
                     "rid": m.pred.get("rid") if m.pred is not None else None})
    out = {k: zs.get(k) for k in KEYS}
    out.update({"false_zones": f"{fz['false_zones']}/{fz['n']}", "applies_ba": bs["balanced_acc"],
                "applies_mcc": bs["mcc"], "applies_cov": bs["coverage"], "_rows": rows, "_ap": ap})
    return out


def load(run):
    p = os.path.join(R, run, "preds.json")
    return json.load(open(p)) if os.path.exists(p) else None


def fmt(v, nd=3):
    return "–" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def ci(rows, n=2000):
    c = vm.bootstrap_ci(rows, lambda xs: sum(x["iou"] for x in xs) / len(xs), vm.clip_of, n)
    return f"[{c['lo']:.3f}, {c['hi']:.3f}]" if c["lo"] is not None else "–"


_ZONE = {}


def junction_items(run, split="test"):
    """Labelled junction candidates of a run (junction_check labelling): [{key 'clip|id', y, p}]. None if missing."""
    from junction_check import labels_for
    d = os.path.join(R, run)
    if not os.path.exists(os.path.join(d, "raw_junction.jsonl")):
        return None
    if split not in _ZONE:
        _ZONE[split] = SC.golds_for(split)[0]
    cands = json.load(open(os.path.join(d, "packets.json")))["junction_candidates"]
    p = {}
    for l in open(os.path.join(d, "raw_junction.jsonl")):
        r = json.loads(l)
        p[r["id"]] = (r.get("p") or {}).get("intersection", 1.0 if r.get("verdict") == "intersection" else 0.0)
    clip = {c["id"]: c["clip"] for c in cands}
    return [{"key": f"{clip[k]}|{k}", "y": int(v == "intersection"), "p": p.get(k, 0.0)}
            for k, v in sorted(labels_for(cands, _ZONE[split]).items())]


def auroc(xs):
    pos = [x["p"] for x in xs if x["y"]]
    neg = [x["p"] for x in xs if not x["y"]]
    if not pos or not neg:
        return None
    return sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg))


def paired_runs(pairs, field, n=2000):
    """Paired clip bootstrap of A - B. pairs = [(rows_a, rows_b)], one per seed (rows keyed by 'key' = 'clip|...');
    rows are aligned by key, the statistic is the mean over seeds of the per-seed value (field 'auroc' = AUROC of the
    junction items, otherwise the mean of the non-missing field)."""
    items = []
    for i, (ra, rb) in enumerate(pairs):
        bb = {r["key"]: r for r in rb}
        items += [{"seed": i, "clip": r["key"].split("|")[0], "a": r, "b": bb[r["key"]]} for r in ra if r["key"] in bb]

    def stat(side):
        def f(xs):
            per = []
            for i in range(len(pairs)):
                sub = [x[side] for x in xs if x["seed"] == i]
                if field == "auroc":
                    v = auroc(sub)
                else:
                    vals = [s[field] for s in sub if s.get(field) is not None]
                    v = sum(vals) / len(vals) if vals else None
                if v is not None:
                    per.append(v)
            return sum(per) / len(per) if per else None
        return f
    return vm.paired_bootstrap(items, stat("a"), stat("b"), lambda x: x["clip"], n)


def fmt_pb(pb):
    return f"{pb['diff']:+.3f} [{pb['lo']:+.3f}, {pb['hi']:+.3f}] p={pb['p']}" if pb.get("lo") is not None else "–"


# ---------------------------------------------------------------- ablations (offline, from stored answers)
def ablate(run_dir, kind):
    """Re-assemble the frozen run's stored answers with one component removed."""
    import run_vlm_perception as RV
    from verdict.sv import vlm_window as W
    pk = json.load(open(os.path.join(R, "hub", "test", "packets.json")))
    events, cands = [dict(e) for e in pk["events"]], pk["junction_candidates"]
    thr = json.load(open(os.path.join(run_dir, "thr.json")))["thr"]
    forms = {}
    for l in open(os.path.join(run_dir, "raw_sign.jsonl")):
        r = json.loads(l)
        forms[r["id"]] = W.parse_json(r["answer"]) or {}
    pint = {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(run_dir, "raw_junction.jsonl"))}
    conf = RV.junction_events(cands, pint, thr)
    if kind == "no_pass_point":                       # zone starts at first sighting
        for e in events:
            e["pass_t"] = e["first_t"]
    if kind == "no_abstain":                          # unsure / unparsed applies -> yes
        forms = {k: {**v, "governs_my_road": "yes" if v.get("governs_my_road") not in ("yes", "no")
                     else v["governs_my_road"]} for k, v in forms.items()}
    if kind == "no_asp":                              # no ontology rules: every sign (P.102 too) gets
        preds = []                                    # [pass, first confirmed intersection] unless the VLM said "no"
        inter = sorted((t, c) for _, t, ty, c in conf if ty == "intersection")
        for e in events:
            g = (forms.get(e["id"]) or {}).get("governs_my_road", "yes")
            nxt = [t for t, c in inter if c == e["chain"] and t > e["pass_t"] + 1.0]
            z = None if g == "no" else [e["pass_t"], nxt[0] if nxt else None]
            preds.append({"clip_id": e["chain"], "sign": e["code"], "start_s": e["pass_t"], "zone": z, "applies": g,
                          "end_type": "intersection" if z and z[1] else "open", "confidence": e["score"]})
        return preds
    tmp = os.path.join(R, "_ablation_tmp")
    os.makedirs(tmp, exist_ok=True)
    return RV.assemble(events, forms, conf, tmp)


def count_skipped(d):
    import glob
    return sum(open(f).read().count("earlier_valid_event_skipped") for f in glob.glob(os.path.join(d, "asp_model_*.txt")))


def reassemble_margin(run, margin):
    """Re-assemble a stored VLM + perception run with another end margin (run_vlm_perception.END_MARGIN_S), same
    threshold; returns (preds, number of earlier_valid_event_skipped abstentions)."""
    import shutil
    import run_vlm_perception as RV
    from verdict.sv import vlm_window as W
    d = os.path.join(R, run)
    pk = json.load(open(os.path.join(d, "packets.json")))
    if "events" not in pk:
        pk = json.load(open(os.path.join(R, "hub", "test", "packets.json")))
    thr = json.load(open(os.path.join(d, "thr.json")))["thr"]
    forms = {}
    for l in open(os.path.join(d, "raw_sign.jsonl")):
        r = json.loads(l)
        forms[r["id"]] = W.parse_json(r["answer"]) or {}
    pint = {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(d, "raw_junction.jsonl"))}
    tmp = os.path.join(R, "_margin_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    old = RV.END_MARGIN_S
    RV.END_MARGIN_S = margin
    try:
        preds = RV.assemble([dict(e) for e in pk["events"]], forms, RV.junction_events(pk["junction_candidates"], pint, thr), tmp)
    finally:
        RV.END_MARGIN_S = old
    return preds, count_skipped(tmp)


def main():
    out, md = {},["# Kết quả (sinh tự động bởi `experiments/verdict/make_tables.py`)", ""]
    # T1
    md += ["## T1. VLM đơn (test)", "", "| Model | Ontology | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Áp cho đường mình BA (coverage) | Run |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    MODELS = (("Qwen3.5-4B", "q4b"), ("Qwen3.5-9B", "q9b"), ("Qwen3.8-27B (NVFP4)", "q27b"), ("Gemma-4-E4B", "gemma4e4b"),
              ("Idefics3-8B", "idefics3"), ("LLaVA-OneVision-7B", "llavaov7b"), ("InternVL3.5-8B", "internvl35_8b"))
    for m, tag in MODELS:
        for onto in ("noonto", "onto"):
            run = f"vlm_alone_{onto}_{tag}_test"
            p = load(run)
            if p is None:
                md.append(f"| {m} | {onto} | missing | | | | {run} |"); continue
            e = evaluate(p)
            out[run] = {k: v for k, v in e.items() if not k.startswith("_")}
            md.append(f"| {m} | {'có' if onto == 'onto' else 'không'} | {fmt(e['recall'])} | {fmt(e['zone_iou_e2e'])} "
                      f"{ci(e['_rows'])} | {fmt(e['correct_at_iou'])} | {fmt(e['applies_ba'])} ({fmt(e['applies_cov'], 2)}) | {run} |")
    # T2
    md += ["", "## T2. So sánh chính (test; ngưỡng P(nút giao) khớp tỉ lệ nền của train, không dùng nhãn)", "",
           "| Phương pháp | Recall | Zone IoU đầu–cuối (mean ± sd; CI seed 0) | Đúng @IoU0,5 | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA | AUROC nút giao (mean ± sd) | Run |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    seeds = lambda base: [f"{base}_test", f"{base}_s1_test", f"{base}_s2_test"]
    rows_by, junc_by = {}, {}
    for name, runs in (("Perception + luật (không VLM)", ["perc_rules_cls_test"]),
                       ("VLM + perception, zero-shot (văn bản)", ["vlm_perc_text_q4b_test_v3"]),
                       ("LoRA, kênh văn bản", seeds("hub_text_rb2")),
                       ("LoRA, perception viết thành chữ (khớp thông tin)", seeds("hub_serial2_rb2")),
                       ("Latent v2, MLP", seeds("hub_mlp_rb2")),
                       ("Latent v2, encoder", seeds("hub_enc_rb2")),
                       ("Latent v3b, adapter nút giao + chèn giữa tầng", seeds("hub_v3b_rb2")),
                       ("Latent v3b + chưng cất từ text", ["hub_v3bd_rb2_test"])):
        es = [(r, evaluate(load(r))) for r in runs if load(r) is not None]
        if not es:
            md.append(f"| {name} | missing | | | | | | | | {', '.join(runs)} |"); continue
        rows_by[name] = [e["_rows"] for _, e in es]
        js = [junction_items(r) for r, _ in es]
        junc_by[name] = js if all(j is not None for j in js) else None
        aucs = [auroc(j) for j in js if j is not None]
        mean = lambda k: statistics.mean([e[k] for _, e in es if e[k] is not None]) if any(e[k] is not None for _, e in es) else None
        sd = statistics.pstdev([e["zone_iou_e2e"] for _, e in es]) if len(es) > 1 else 0.0
        auc_s = f"{statistics.mean(aucs):.3f} ± {statistics.pstdev(aucs):.3f}" if aucs else "–"
        out[name] = {"runs": [r for r, _ in es], "auroc": aucs,
                     "per_run": {r: {k: v for k, v in e.items() if not k.startswith("_")} for r, e in es}}
        md.append(f"| {name} | {fmt(mean('recall'))} | {fmt(mean('zone_iou_e2e'))} ± {sd:.3f}; {ci(es[0][1]['_rows'])} | "
                  f"{fmt(mean('correct_at_iou'))} | {fmt(mean('end_within_tol'))} | {fmt(mean('end_early'))} | "
                  f"{es[0][1]['false_zones']} | {fmt(mean('applies_ba'))} | {auc_s} | {len(es)} run |")
    # channel comparison: each latent variant against the information-matched text control (primary) and plain text;
    # paired by seed and gold key / candidate id, clip bootstrap
    md += ["", "### T2b. Latent so với văn bản (paired clip bootstrap, ghép theo seed; hiệu A − B [CI95] p)", "",
           "| A | B | Δ Zone IoU | Δ AUROC nút giao |", "| --- | --- | --- | --- |"]
    out["paired"] = {}
    for a_name in ("Latent v2, MLP", "Latent v2, encoder", "Latent v3b, adapter nút giao + chèn giữa tầng",
                   "Latent v3b + chưng cất từ text"):
        for b_name in ("LoRA, perception viết thành chữ (khớp thông tin)", "LoRA, kênh văn bản"):
            if a_name not in rows_by or b_name not in rows_by:
                continue
            k = min(len(rows_by[a_name]), len(rows_by[b_name]))
            pi = paired_runs(list(zip(rows_by[a_name][:k], rows_by[b_name][:k])), "iou")
            pa = (paired_runs(list(zip(junc_by[a_name][:k], junc_by[b_name][:k])), "auroc")
                  if junc_by.get(a_name) and junc_by.get(b_name) else {})
            out["paired"][f"{a_name} - {b_name}"] = {"iou": pi, "auroc": pa, "seeds": k}
            md.append(f"| {a_name} | {b_name} | {fmt_pb(pi)} | {fmt_pb(pa) if pa else '–'} |")
    # T5: does the latent path carry information? same trained model, perception tokens replaced at inference
    md += ["", "## T5. Kiểm tra kênh latent có được dùng không (test; cùng model, thay token lúc suy luận)", "",
           "| Model | Zone IoU bình thường / rỗng / xáo | AUROC bình thường / rỗng / xáo | Δ AUROC bình thường − rỗng | Δ Zone IoU bình thường − rỗng |",
           "| --- | --- | --- | --- | --- |"]
    for base in ("hub_mlp_rb2", "hub_mlp_rb2_s1", "hub_mlp_rb2_s2", "hub_enc_rb2", "hub_enc_rb2_s1", "hub_enc_rb2_s2", "hub_v3b_rb2"):
        if load(f"{base}_test_null") is None:      # control not run (yet) for this model
            continue
        runs = [f"{base}_test", f"{base}_test_null", f"{base}_test_shuffle"]
        ious = [fmt(evaluate(load(r))["zone_iou_e2e"]) if load(r) is not None else "missing" for r in runs]
        js = [junction_items(r) for r in runs]
        aucs = [fmt(auroc(j)) if j else "missing" for j in js]
        pb = paired_runs([(js[0], js[1])], "auroc") if js[0] and js[1] else {}
        pz = paired_runs([(evaluate(load(runs[0]))["_rows"], evaluate(load(runs[1]))["_rows"])], "iou")
        out[f"control_{base}"] = {"iou": ious, "auroc": aucs, "normal_minus_null": pb, "normal_minus_null_iou": pz}
        md.append(f"| {base} | {' / '.join(ious)} | {' / '.join(aucs)} | {fmt_pb(pb) if pb else '–'} | {fmt_pb(pz)} |")
    # T6: the paired tests behind the claims (RESULTS.md); A - B on the same gold zones, clip bootstrap
    md += ["", "## T6. Kiểm định cho các claim (test, paired clip bootstrap, hiệu A − B [CI95] p)", "",
           "| Claim | A | B | Δ Zone IoU | Δ kết thúc sớm (thấp hơn là tốt) | Δ tỉ lệ biển vàng trả lời đúng \"áp cho đường mình\" |",
           "| --- | --- | --- | --- | --- | --- |"]
    out["claims"] = {}
    tests = [("ontology giúp VLM đơn (4B)", "vlm_alone_onto_q4b_test", "vlm_alone_noonto_q4b_test"),
             ("ontology giúp VLM đơn (9B)", "vlm_alone_onto_q9b_test", "vlm_alone_noonto_q9b_test"),
             ("ontology giúp VLM đơn (27B)", "vlm_alone_onto_q27b_test", "vlm_alone_noonto_q27b_test"),
             ("perception giúp VLM 4B (thí nghiệm 2)", "vlm_perc_text_q4b_test_v3", "vlm_alone_onto_q4b_test"),
             ("4B + perception hơn VLM đơn 27B", "vlm_perc_text_q4b_test_v3", "vlm_alone_onto_q27b_test"),
             ("VLM thêm gì so với perception + luật", "vlm_perc_text_q4b_test_v3", "perc_rules_cls_test")]
    for name, ra, rb in tests:
        pa, pb_ = load(ra), load(rb)
        if pa is None or pb_ is None:
            md.append(f"| {name} | {ra} | {rb} | missing | | |"); continue
        ea, eb = evaluate(pa), evaluate(pb_)
        pi = paired_runs([(ea["_rows"], eb["_rows"])], "iou")
        pe = paired_runs([(ea["_rows"], eb["_rows"])], "early")
        ap_a = {x["key"]: x for x in ea["_ap"]}
        ap_b = {x["key"]: x for x in eb["_ap"]}
        rows_a = [{"key": k, "ok": (int(v["pred"] == v["gold"]) if v["pred"] else 0)} for k, v in ap_a.items()]
        rows_b = [{"key": k, "ok": (int(v["pred"] == v["gold"]) if v["pred"] else 0)} for k, v in ap_b.items()]
        pap = paired_runs([(rows_a, rows_b)], "ok")
        out["claims"][name] = {"A": ra, "B": rb, "iou": pi, "early": pe, "applies_correct": pap}
        md.append(f"| {name} | {ra} | {rb} | {fmt_pb(pi)} | {fmt_pb(pe)} | {fmt_pb(pap)} |")
    md += ["", "\"Áp cho đường mình\" ở T6: tỉ lệ biển vàng (có nhãn yes / no) được trả lời đúng; không trả lời = sai "
               "(khác BA ở T1 / T2, vốn chỉ tính trên biển đã trả lời)."]
    # T9: experiment 2 per model (with / without perception), same text channel, zero-shot
    md += ["", "## T9. Thí nghiệm 2 theo model: VLM đơn (có ontology) so với VLM + perception (test, zero-shot)", "",
           "| Model | VLM đơn: Zone IoU | VLM + perception: Zone IoU [CI] | Δ [CI95] p | Kết thúc sớm | Áp cho đường mình BA | AUROC nút giao | Run |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out["exp2_per_model"] = {}
    for m, tag in MODELS:
        ra, rb = f"vlm_alone_onto_{tag}_test", ("vlm_perc_text_q4b_test_v3" if tag == "q4b" else f"vlm_perc_text_{tag}_test")
        pa, pb_ = load(ra), load(rb)
        if pb_ is None:
            md.append(f"| {m} | {fmt(evaluate(pa)['zone_iou_e2e']) if pa else 'missing'} | missing | | | | | {rb} |"); continue
        eb = evaluate(pb_)
        ea = evaluate(pa) if pa else None
        pi = paired_runs([(eb["_rows"], ea["_rows"])], "iou") if ea else {}
        j = junction_items(rb)
        out["exp2_per_model"][tag] = {"alone": ea["zone_iou_e2e"] if ea else None, "perception": eb["zone_iou_e2e"], "diff": pi}
        md.append(f"| {m} | {fmt(ea['zone_iou_e2e']) if ea else 'missing'} | {fmt(eb['zone_iou_e2e'])} {ci(eb['_rows'])} | "
                  f"{fmt_pb(pi) if pi else '–'} | {fmt(eb['end_early'])} | {fmt(eb['applies_ba'])} | {fmt(auroc(j)) if j else '–'} | {rb} |")
    # T10: how the zone END is decided (ablation of our own system; same perception and same stored VLM answers).
    # User 29/11: compare with other papers only by running THEIR released baselines; MapDR's RuleVLM needs HD-map
    # centerlines (not available on dashcam video) and DriveReg has no released code, so no other-paper row is reported.
    md += ["", "## T10. Ablation: điểm kết thúc được quyết định thế nào (test; cùng perception, cùng câu trả lời VLM)", "",
           "| Cách quyết điểm kết thúc | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp BA | Δ IoU so với VERDICT | Run |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out["end_decision_ablation"] = {}
    base_e = evaluate(load("vlm_perc_text_q4b_test_v3"))
    try:
        W_s = json.load(open(os.path.join(R, "const_extent_test", "config.json")))["W_s"]
    except (OSError, KeyError):
        W_s = float("nan")
    for name, run in ((f"Không suy luận phạm vi: độ dài hằng số W = trung vị train ({W_s:.1f} s)".replace(".", ","), "const_extent_test"),
                      ("VLM tự quyết điểm kết thúc theo luật truy xuất từ ontology (không ASP)", "llm_end_q4b_test"),
                      ("Không ASP: nút giao xác nhận đầu tiên, không kiểm nhất quán (T3)", None),
                      ("VERDICT: ASP chọn sự kiện kết thúc hợp lệ sớm nhất, có kiểm và abstain", "vlm_perc_text_q4b_test_v3")):
        if run is None:
            e = evaluate(ablate(os.path.join(R, "vlm_perc_text_q4b_test_v3"), "no_asp")); run_s = "(T3, no_asp)"
        else:
            p = load(run)
            if p is None:
                md.append(f"| {name} | missing | | | | | | {run} |"); continue
            e = evaluate(p); run_s = run
        pb = paired_runs([(e["_rows"], base_e["_rows"])], "iou") if run != "vlm_perc_text_q4b_test_v3" else {}
        out["end_decision_ablation"][run_s] = {k: e[k] for k in ("zone_iou_e2e", "end_within_tol", "end_early", "false_zones", "applies_ba")}
        md.append(f"| {name} | {fmt(e['zone_iou_e2e'])} {ci(e['_rows'])} | {fmt(e['end_within_tol'])} | {fmt(e['end_early'])} | "
                  f"{e['false_zones']} | {fmt(e['applies_ba'])} | {fmt_pb(pb) if pb else '–'} | {run_s} |")
    # T11: what the VLM uses in the main system (same perception, one input removed)
    md += ["", "## T11. Ablation đầu vào của VLM trong hệ chính (test, Qwen3.5-4B, cùng perception)", "",
           "| Biến thể | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Áp BA | AUROC nút giao | Δ IoU so với bản đầy đủ cùng model | Run |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out["input_ablation"] = {}
    for name, run in (("Qwen 4B: bỏ luật sinh từ ontology khỏi prompt (ASP vẫn dùng ontology)", "abl_norules_test"),
                      ("Qwen 4B: bỏ ảnh, VLM chỉ đọc gói perception dạng văn bản", "abl_noimages_test"),
                      ("VERDICT (Qwen 4B, đầy đủ)", "vlm_perc_text_q4b_test_v3"),
                      ("Gemma-4-E4B: bỏ luật ontology khỏi prompt", "abl_norules_gemma4e4b_test"),
                      ("Gemma-4-E4B: bỏ ảnh", "abl_noimages_gemma4e4b_test"),
                      ("Gemma-4-E4B + perception (đầy đủ)", "vlm_perc_text_gemma4e4b_test"),
                      ("Idefics3-8B + perception, ảnh 728 px (kiểm cấu hình 364 px)", "vlm_perc_text_idefics3_hr_test")):
        p = load(run)
        if p is None:
            md.append(f"| {name} | missing | | | | | | {run} |"); continue
        e = evaluate(p)
        j = junction_items(run)
        ref = "vlm_perc_text_gemma4e4b_test" if "gemma" in run and run != "vlm_perc_text_gemma4e4b_test" else "vlm_perc_text_q4b_test_v3"
        ref_e = base_e if ref == "vlm_perc_text_q4b_test_v3" else evaluate(load(ref))
        pb = paired_runs([(e["_rows"], ref_e["_rows"])], "iou") if run not in ("vlm_perc_text_q4b_test_v3", "vlm_perc_text_gemma4e4b_test") else {}
        out["input_ablation"][run] = {k: e[k] for k in ("zone_iou_e2e", "end_within_tol", "end_early", "applies_ba", "code_acc_matched")}
        md.append(f"| {name} | {fmt(e['zone_iou_e2e'])} {ci(e['_rows'])} | {fmt(e['end_within_tol'])} | {fmt(e['end_early'])} | "
                  f"{fmt(e['applies_ba'])} | {fmt(auroc(j)) if j else '–'} | {fmt_pb(pb) if pb else '–'} | {run} |")
    # T12: VLM alone, is it the input resolution or the lack of reasoning?
    md += ["", "## T12. VLM đơn: độ phân giải và chế độ suy luận (test, Qwen3.5-4B, có ontology)", "",
           "| Biến thể | Khung hình | Zone IoU đầu–cuối [CI] | Recall | Trả lời đọc được | Δ IoU so với mặc định | Run |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    out["vlm_alone_variants"] = {}
    ref_a = evaluate(load("vlm_alone_onto_q4b_test"))
    for name, frames, run in (("Mặc định", "32 frame 640 × 360 (2 fps)", "vlm_alone_onto_q4b_test"),
                              ("Ảnh lớn", "16 frame 1280 × 720 (1 fps)", "vlm_alone_onto_q4b_hires_test"),
                              ("Bật thinking (tối đa 6.144 token trả lời)", "32 frame 640 × 360", "vlm_alone_onto_q4b_think_test")):
        p = load(run)
        if p is None:
            md.append(f"| {name} | {frames} | missing | | | | {run} |"); continue
        e = evaluate(p)
        rawf = os.path.join(R, run, "raw.jsonl")
        rows_ = [json.loads(l) for l in open(rawf, encoding="utf-8")] if os.path.exists(rawf) else []
        from verdict.sv import vlm_window as W
        ok = sum(W.parse_json(x["answer"]) is not None for x in rows_)
        pb = paired_runs([(e["_rows"], ref_a["_rows"])], "iou") if run != "vlm_alone_onto_q4b_test" else {}
        out["vlm_alone_variants"][run] = {"zone_iou_e2e": e["zone_iou_e2e"], "recall": e["recall"], "parsed": f"{ok}/{len(rows_)}"}
        md.append(f"| {name} | {frames} | {fmt(e['zone_iou_e2e'])} {ci(e['_rows'])} | {fmt(e['recall'])} | {ok}/{len(rows_)} | "
                  f"{fmt_pb(pb) if pb else '–'} | {run} |")
    # T2c: latent vs text channels for the other VLMs (paper Table V); seeds 0..2 where present, paired by seed
    md += ["", "### T2c. Kênh latent so với văn bản ở model khác (test, LoRA; mean ± sd theo seed; hiệu ghép theo seed)", "",
           "| Model | Kênh | Seed | Zone IoU | AUROC nút giao | Δ IoU so với gói văn bản | Δ IoU so với văn bản khớp thông tin |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    out["latent_other_models"] = {}

    def seeds_of(base):
        return [r for r in (f"{base}_test", f"{base}_s1_test", f"{base}_s2_test") if load(r) is not None]
    for mname, tag, mlp_tag in (("Gemma-4-E4B", "gemma4e4b", "gemma4e4b"),
                                ("Gemma-4-E4B, latent với PLE của token pad", "gemma4e4b", "gemma4e4b_ple"),
                                ("Qwen3.5-9B", "q9b", "q9b")):
        chans = {"Gói văn bản VERDICT": seeds_of(f"hub_text_rb2_{tag}"),
                 "Văn bản khớp thông tin": seeds_of(f"hub_serial2_rb2_{tag}"),
                 "MLP latent": seeds_of(f"hub_mlp_rb2_{mlp_tag}")}
        if not chans["MLP latent"]:
            continue
        ev = {c: [evaluate(load(r)) for r in rs] for c, rs in chans.items()}
        for c, rs in chans.items():
            if not rs:
                continue
            ious = [e["zone_iou_e2e"] for e in ev[c]]
            aucs = [auroc(junction_items(r)) for r in rs]
            sd = statistics.stdev(ious) if len(ious) > 1 else 0.0
            diffs = []
            if c == "MLP latent":
                for ref in ("Gói văn bản VERDICT", "Văn bản khớp thông tin"):
                    k = min(len(rs), len(chans[ref]))
                    pb = paired_runs([(ev[c][i]["_rows"], ev[ref][i]["_rows"]) for i in range(k)], "iou") if k else {}
                    diffs.append(fmt_pb(pb) if pb else "–")
                    out["latent_other_models"][f"{mlp_tag} mlp - {ref}"] = pb
            else:
                diffs = ["–", "–"]
            md.append(f"| {mname} | {c} | {len(rs)} | {fmt(statistics.mean(ious))} ± {sd:.3f} | "
                      f"{fmt(statistics.mean(aucs))} | {diffs[0]} | {diffs[1]} |")
    # T12b: thinking for every model with a thinking mode, with and without the ontology (paper Table VI)
    md += ["", "### T12b. Thinking cho mọi model có chế độ thinking (test, tối đa 6.144 token trả lời)", "",
           "| Model | Ontology | Trả lời thẳng: Zone IoU | Thinking: Zone IoU [CI] | Thinking: recall | Trả lời đọc được | Δ thinking − thẳng [CI95] p | Run |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out["thinking"] = {}
    from verdict.sv import vlm_window as W
    for mname, tag in (("Qwen3.5-4B", "q4b"), ("Qwen3.5-9B", "q9b"), ("Qwen3.8-27B (NVFP4)", "q27b"), ("Gemma-4-E4B", "gemma4e4b")):
        for onto, label in (("noonto", "không"), ("onto", "có")):
            d, t = load(f"vlm_alone_{onto}_{tag}_test"), load(f"vlm_alone_{onto}_{tag}_think_test")
            run = f"vlm_alone_{onto}_{tag}_think_test"
            if d is None or t is None:
                md.append(f"| {mname} | {label} | | missing | | | | {run} |"); continue
            ed, et = evaluate(d), evaluate(t)
            rawf = os.path.join(R, run, "raw.jsonl")
            rows_ = [json.loads(l) for l in open(rawf, encoding="utf-8")] if os.path.exists(rawf) else []
            ok = sum(W.parse_json(x["answer"]) is not None for x in rows_)
            pb = paired_runs([(et["_rows"], ed["_rows"])], "iou")
            out["thinking"][run] = {"direct": ed["zone_iou_e2e"], "thinking": et["zone_iou_e2e"], "recall": et["recall"],
                                    "parsed": f"{ok}/{len(rows_)}", "diff": pb}
            md.append(f"| {mname} | {label} | {fmt(ed['zone_iou_e2e'])} | {fmt(et['zone_iou_e2e'])} {ci(et['_rows'])} | "
                      f"{fmt(et['recall'])} | {ok}/{len(rows_)} | {fmt_pb(pb)} | {run} |")
    # T8: the stage metrics of METRICS.md not reported before: relations, plate type end to end, AURC
    md += ["", "## T8. Metric từng bước còn lại của METRICS.md (test)", "",
           "| Phương pháp | Quan hệ đúng (cặp vàng có cả hai biển được ghép) | Quan hệ đúng khi cả hai mã đúng | Phủ quan hệ | Loại biển phụ đúng, đầu–cuối (biển phụ đã duyệt, biển chính được ghép) | AURC (thấp hơn là tốt) | Run |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    gold_rel = [r for r in json.load(open("experiments/verdict/gold_relations.json", encoding="utf-8")) if r["split"] == "test"]
    plates = {r["item"]: r["human_type"] for r in csv.DictReader(open("labels/streetview_v3/plates_review.csv", encoding="utf-8-sig"))
              if r["status"] == "ok" and r["human_type"]}
    PL = {"S.508": "time", "S.505a": "vehicle", "S.509": "text", "other": "text", "S.501": "other", "S.503": "other", "none": "none"}
    out["stage_metrics"] = {}
    for name, run in (("Perception + luật", "perc_rules_cls_test"), ("VLM + perception zero-shot", "vlm_perc_text_q4b_test_v3"),
                      ("VLM + perception zero-shot + P5 v3", "abl_plates3_test"), ("LoRA văn bản", "hub_text_rb2_test"),
                      ("LoRA serial2", "hub_serial2_rb2_test"), ("Latent v2 MLP", "hub_mlp_rb2_test"),
                      ("Latent v2 encoder", "hub_enc_rb2_test"), ("Latent v3b", "hub_v3b_rb2_test"),
                      ("VLM đơn 27B có ontology", "vlm_alone_onto_q27b_test")):
        p = load(run)
        if p is None:
            continue
        e = evaluate(p)
        rid = {x["key"]: x["rid"] for x in e["_rows"] if x["rid"]}
        rel_pred = {}
        import glob as _g
        for f in _g.glob(os.path.join(R, run, "asp_model_*.txt")):
            for a in open(f).read().split():
                if a.startswith("relation("):
                    x, y, z = a[len("relation("):-1].split(",")
                    rel_pred[(x, y)] = z
        both = [g for g in gold_rel if g["first"] in rid and g["second"] in rid]
        rel_ok = sum(rel_pred.get((rid[g["first"]], rid[g["second"]])) == g["relation"] for g in both)
        pcode = {q.get("rid"): q.get("sign") for q in p}
        both_ok = [g for g in both if pcode.get(rid[g["first"]]) == g["first_sign"] and pcode.get(rid[g["second"]]) == g["second_sign"]]
        rel_ok_c = sum(rel_pred.get((rid[g["first"]], rid[g["second"]])) == g["relation"] for g in both_ok)
        has_rel = bool(_g.glob(os.path.join(R, run, "asp_model_*.txt")))
        forms = {}
        if os.path.exists(os.path.join(R, run, "raw_sign.jsonl")):
            from verdict.sv import vlm_window as W
            for l in open(os.path.join(R, run, "raw_sign.jsonl")):
                r_ = json.loads(l)
                forms[r_["id"].lower()] = (W.parse_json(r_["answer"]) or {}).get("plate")
        if forms and all(v is None for v in forms.values()):
            forms = {}                                      # forms without a plate field: not asked, not "wrong"
        pl = [(PL.get(plates[k]), forms.get(rid[k])) for k in rid if k in plates]
        pl_ok = sum(a == b for a, b in pl)
        st = {"relation_acc": round(rel_ok / len(both), 3) if both and has_rel else None, "relation_pairs": len(both),
              "relation_gold": len(gold_rel), "relation_acc_codes_right": round(rel_ok_c / len(both_ok), 3) if both_ok and has_rel else None,
              "relation_pairs_codes_right": len(both_ok), "plate_acc": round(pl_ok / len(pl), 3) if pl and forms else None,
              "plate_n": len(pl), "aurc": e.get("aurc")}
        out["stage_metrics"][run] = st
        rel_s = f"{rel_ok}/{len(both)} = {st['relation_acc']}" if st["relation_acc"] is not None else "– (không có ASP quan hệ)"
        pl_s = f"{pl_ok}/{len(pl)} = {st['plate_acc']}" if st["plate_acc"] is not None else "– (không hỏi biển phụ)"
        relc_s = f"{rel_ok_c}/{len(both_ok)}" if st["relation_acc_codes_right"] is not None else "–"
        md.append(f"| {name} | {rel_s} | {relc_s} | {len(both)}/{len(gold_rel)} | {pl_s} | {fmt(st['aurc'])} | {run} |")
    md += ["", "Lỗi quan hệ đến từ đầu vào của ASP, không từ ASP: nhầm mã P.130 ↔ P.131a (chồng lấp thành bổ sung), "
               "thứ tự điểm đi ngang bị đảo, hoặc hai biển có cùng điểm đi ngang. Cột \"khi cả hai mã đúng\" tách phần này ra.",
           "", "Quan hệ vàng của test chỉ có chồng lấp và bổ sung (0 bác bỏ). Biển phụ: nhãn đã duyệt ánh xạ về từ vựng "
               "của form (S.508 → time, S.505a → vehicle, S.509 / khác → text, S.501 / S.503 → other)."]
    # T7: post-hoc sensitivity to the 1 s end margin (AUDIT B8, decided AFTER seeing test; not used for any choice)
    md += ["", "## T7. Độ nhạy theo biên 1 s giữa điểm đi ngang và điểm kết thúc (test; **làm sau khi đã thấy test**, AUDIT B8)", "",
           "Biên 1 s là giá trị của mọi run đã báo; 0 s làm bộ chọn điểm kết thúc khớp với `zone.lp` (mọi sự kiện sau điểm "
           "bắt đầu đều hợp lệ). Lắp ráp lại từ câu trả lời đã lưu, cùng ngưỡng; Perception + luật chạy lại với `--end_margin 0`.", "",
           "| Run | Zone IoU biên 1 s (đã báo) | Zone IoU biên 0 s | Abstain \"bỏ qua sự kiện sớm hơn\" 1 s → 0 s |",
           "| --- | --- | --- | --- |"]
    out["margin_sensitivity"] = {}
    runs7 = ["vlm_perc_text_q4b_test_v3"] + [r for b in ("hub_text_rb2", "hub_serial2_rb2", "hub_mlp_rb2", "hub_enc_rb2", "hub_v3b_rb2")
                                             for r in seeds(b)]
    for run in runs7 + ["perc_rules_cls_test"]:
        if load(run) is None:
            continue
        if run == "perc_rules_cls_test":
            m0 = load("perc_rules_cls_test_m0")
            if m0 is None:
                md.append(f"| {run} | {fmt(evaluate(load(run))['zone_iou_e2e'])} | missing (`perc_rules_cls_test_m0`) | |"); continue
            i1, i0 = evaluate(load(run))["zone_iou_e2e"], evaluate(m0)["zone_iou_e2e"]
            ab1 = count_skipped(os.path.join(R, run)); ab0 = count_skipped(os.path.join(R, "perc_rules_cls_test_m0"))
        else:
            i1 = evaluate(load(run))["zone_iou_e2e"]
            p0, ab0 = reassemble_margin(run, 0.0)
            i0 = evaluate(p0)["zone_iou_e2e"]
            ab1 = count_skipped(os.path.join(R, run))
        out["margin_sensitivity"][run] = {"iou_1s": i1, "iou_0s": i0, "skipped_1s": ab1, "skipped_0s": ab0}
        md.append(f"| {run} | {fmt(i1)} | {fmt(i0)} | {ab1} → {ab0} |")
    # T3
    frozen = os.environ.get("VERDICT_FROZEN", "vlm_perc_text_q4b_test_v3")   # main system (C4: latent not kept)
    fd = os.path.join(R, frozen)
    md += ["", f"## T3. Ablation (test, từ câu trả lời đã lưu của `{frozen}`)", "",
           "| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |", "| --- | --- | --- | --- | --- | --- |"]
    if os.path.exists(os.path.join(fd, "thr.json")):
        full = evaluate(load(frozen))
        md.append(f"| Đầy đủ | {fmt(full['recall'])} | {fmt(full['zone_iou_e2e'])} | {fmt(full['correct_at_iou'])} | {full['false_zones']} | {fmt(full['applies_ba'])} |")
        for kind, label in (("no_asp", "Không ASP / ontology"), ("no_pass_point", "Bắt đầu từ lúc thấy biển"),
                            ("no_abstain", "Không abstain")):
            e = evaluate(ablate(fd, kind))
            out[f"ablation_{kind}"] = {k: v for k, v in e.items() if not k.startswith("_")}
            md.append(f"| {label} | {fmt(e['recall'])} | {fmt(e['zone_iou_e2e'])} | {fmt(e['correct_at_iou'])} | {e['false_zones']} | {fmt(e['applies_ba'])} |")
        md.append("| Không quy tắc quan hệ | không đổi vùng trên dữ liệu này (0 ca bác bỏ) | | | | |")
    else:
        md.append(f"| missing (`{frozen}/thr.json`) | | | | | |")
    # T4
    md += ["", "## T4. Độ nhạy theo cổng ghép (test, Zone IoU đầu–cuối)", "", "| Run | cổng 5 s | cổng 15 s |", "| --- | --- | --- |"]
    for run in ["vlm_alone_onto_q4b_test", "vlm_alone_onto_q27b_test", "perc_rules_cls_test", "hub_enc_rb2_test", "hub_text_rb2_test"]:
        p = load(run)
        if p is not None:
            md.append(f"| {run} | {fmt(evaluate(p)['zone_iou_e2e'])} | {fmt(evaluate(p, gate=15.0)['zone_iou_e2e'])} |")
    json.dump(out, open("experiments/verdict/results.json", "w"), indent=1, default=str)
    open("experiments/verdict/RESULTS_TABLES.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
