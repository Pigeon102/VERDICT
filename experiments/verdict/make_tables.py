"""Final tables of the paper from stored run outputs only (no number is produced anywhere else).

    python experiments/verdict/make_tables.py            # -> experiments/verdict/RESULTS_TABLES.md + results.json

Every row names its run directories; a missing run is printed as "missing", never estimated.
Tables
  T1  VLM alone (test): 3 models x {no ontology, ontology}
  T2  main comparison (test): Perception + rules | VLM + perception zero-shot | LoRA text | LoRA text-serialised |
      latent MLP | latent encoder; LoRA rows = mean +- sd over seeds, CI from the clip bootstrap of seed 0, and a paired
      bootstrap (latent encoder - text) pooled over seeds
  T3  ablations of the frozen VERDICT run (computed offline from its stored answers): no ASP, start at first sighting
      (no pass point), no abstention. "No relation rules" cannot change any zone on this data: there is no override
      case (gold relations: 45 overlap, 14 supplement, 0 override), and overlap / supplement leave zones unchanged by
      definition; the table states this instead of printing a number.
  T4  matching-gate sensitivity (15 s) for T1 / T2
"""
from __future__ import annotations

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
KEYS = ["recall", "precision", "zone_iou_e2e", "correct_at_iou", "end_within_tol", "end_early", "code_acc_matched"]


def evaluate(preds, split="test", gate=5.0):
    SC.GATE_S = gate
    zone, nozone, ignore, applies, (lo, hi) = SC.golds_for(split)
    preds = [p for p in preds if p.get("start_s") is not None and lo - gate <= p["start_s"] <= hi + gate
             and p.get("sign") in SC.SCOPE]
    preds = SC.drop_ignored(preds, ignore)
    zp = [p for p in preds if p.get("sign") != "P.102"]
    zs = vm.zone_scores(zone, zp, gate_s=gate)
    fz = vm.false_zone_rate(nozone, preds, gate_s=gate)
    ap = SC.applies_pairs(applies, preds)
    bs = vm.binary_scores([x["gold"] for x in ap], [x["pred"] for x in ap])
    res = vm.match_family(zone, zp, gate)
    rows = []
    for m in res.matches:
        iou = 0.0
        if m.status == "decided":
            z = m.pred["zone"]
            iou = zone_iou((z[0], z[1]), (m.gold["zone"][0], m.gold["zone"][1]), m.gold["clip_end"])
        rows.append({"key": m.gold["key"], "iou": iou})
    out = {k: zs.get(k) for k in KEYS}
    out.update({"false_zones": f"{fz['false_zones']}/{fz['n']}", "applies_ba": bs["balanced_acc"],
                "applies_mcc": bs["mcc"], "applies_cov": bs["coverage"], "_rows": rows})
    return out


def load(run):
    p = os.path.join(R, run, "preds.json")
    return json.load(open(p)) if os.path.exists(p) else None


def fmt(v, nd=3):
    return "–" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def ci(rows, n=2000):
    c = vm.bootstrap_ci(rows, lambda xs: sum(x["iou"] for x in xs) / len(xs), vm.clip_of, n)
    return f"[{c['lo']:.3f}, {c['hi']:.3f}]" if c["lo"] is not None else "–"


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


def main():
    out, md = {}, ["# Kết quả (sinh tự động bởi `experiments/verdict/make_tables.py`)", ""]
    # T1
    md += ["## T1. VLM đơn (test)", "", "| Model | Ontology | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Áp cho đường mình BA (coverage) | Run |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for m, tag in (("Qwen3.5-4B", "q4b"), ("Qwen3.5-9B", "q9b"), ("Qwen3.8-27B (NVFP4)", "q27b")):
        for onto in ("noonto", "onto"):
            run = f"vlm_alone_{onto}_{tag}_test"
            p = load(run)
            if p is None:
                md.append(f"| {m} | {onto} | missing | | | | {run} |"); continue
            e = evaluate(p)
            out[run] = {k: v for k, v in e.items() if k != "_rows"}
            md.append(f"| {m} | {'có' if onto == 'onto' else 'không'} | {fmt(e['recall'])} | {fmt(e['zone_iou_e2e'])} "
                      f"{ci(e['_rows'])} | {fmt(e['correct_at_iou'])} | {fmt(e['applies_ba'])} ({fmt(e['applies_cov'], 2)}) | {run} |")
    # T2
    md += ["", "## T2. So sánh chính (test)", "",
           "| Phương pháp | Recall | Zone IoU đầu–cuối (mean ± sd; CI seed 0) | Đúng @IoU0,5 | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA | Run |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    rows_by = {}
    for name, runs in (("Perception + luật (không VLM)", ["perc_rules_cls_test"]),
                       ("VLM + perception, zero-shot (văn bản)", ["vlm_perc_text_q4b_test_v3"]),
                       ("LoRA, kênh văn bản", ["hub_text_rb2_test", "hub_text_rb2_s1_test", "hub_text_rb2_s2_test"]),
                       ("LoRA, perception viết thành chữ", ["hub_serial_rb2_test", "hub_serial_rb2_s1_test", "hub_serial_rb2_s2_test"]),
                       ("Latent hub MLP", ["hub_mlp_rb2_test", "hub_mlp_rb2_s1_test", "hub_mlp_rb2_s2_test"]),
                       ("Latent hub encoder (VERDICT)", ["hub_enc_rb2_test", "hub_enc_rb2_s1_test", "hub_enc_rb2_s2_test"])):
        es = [(r, evaluate(load(r))) for r in runs if load(r) is not None]
        if not es:
            md.append(f"| {name} | missing | | | | | | | {', '.join(runs)} |"); continue
        rows_by[name] = [e["_rows"] for _, e in es]
        mean = lambda k: statistics.mean([e[k] for _, e in es if e[k] is not None]) if any(e[k] is not None for _, e in es) else None
        sd = statistics.pstdev([e["zone_iou_e2e"] for _, e in es]) if len(es) > 1 else 0.0
        out[name] = {"runs": [r for r, _ in es], "per_run": {r: {k: v for k, v in e.items() if k != "_rows"} for r, e in es}}
        md.append(f"| {name} | {fmt(mean('recall'))} | {fmt(mean('zone_iou_e2e'))} ± {sd:.3f}; {ci(es[0][1]['_rows'])} | "
                  f"{fmt(mean('correct_at_iou'))} | {fmt(mean('end_within_tol'))} | {fmt(mean('end_early'))} | "
                  f"{es[0][1]['false_zones']} | {fmt(mean('applies_ba'))} | {len(es)} run |")
    if "Latent hub encoder (VERDICT)" in rows_by and "LoRA, kênh văn bản" in rows_by:
        a = [x for rs in rows_by["Latent hub encoder (VERDICT)"] for x in rs]
        b = [x for rs in rows_by["LoRA, kênh văn bản"] for x in rs]
        if len(a) == len(b):
            items = [{"key": x["key"], "a": x["iou"], "b": y["iou"]} for x, y in zip(a, b)]
            pb = vm.paired_bootstrap(items, lambda xs: sum(x["a"] for x in xs) / len(xs),
                                     lambda xs: sum(x["b"] for x in xs) / len(xs), vm.clip_of)
            out["paired_latent_enc_minus_text"] = pb
            md += ["", f"Paired bootstrap (latent encoder − text, gộp seed): hiệu {pb['diff']}, CI95 [{pb['lo']}, {pb['hi']}], p = {pb['p']}"]
    # T3
    frozen = os.environ.get("VERDICT_FROZEN", "hub_enc_rb2_test")
    fd = os.path.join(R, frozen)
    md += ["", f"## T3. Ablation (test, từ câu trả lời đã lưu của `{frozen}`)", "",
           "| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |", "| --- | --- | --- | --- | --- | --- |"]
    if os.path.exists(os.path.join(fd, "thr.json")):
        full = evaluate(load(frozen))
        md.append(f"| Đầy đủ | {fmt(full['recall'])} | {fmt(full['zone_iou_e2e'])} | {fmt(full['correct_at_iou'])} | {full['false_zones']} | {fmt(full['applies_ba'])} |")
        for kind, label in (("no_asp", "Không ASP / ontology"), ("no_pass_point", "Bắt đầu từ lúc thấy biển"),
                            ("no_abstain", "Không abstain")):
            e = evaluate(ablate(fd, kind))
            out[f"ablation_{kind}"] = {k: v for k, v in e.items() if k != "_rows"}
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
    main()
