"""Ablation "no extent reasoning": the VLM's rule reading is kept, the zone end is not reasoned at all.

    python experiments/verdict/make_extent_ablation.py      # -> experiments/verdict/EXTENT_ABLATION.md + extent_ablation.json

Same stored answers as the main system (abl_full_test = vlm_perc_text_q4b_test_v3): code read by the VLM on the visually
prompted sign form, "governs my road" (unsure -> no rule). The zone gets a constant extent [pass, pass + W],
W = median zone duration of the TRAIN gold zones (no val / test label used); no junction candidates, no ASP.
It isolates what the extent reasoning contributes. (An earlier version was labelled "MapDR-style"; dropped 29/11 because
it is not MapDR's released baseline, which needs HD-map centerlines: see LOG.)
Scored with the metric hierarchy and paired against the main system; also rule-reading precision / recall (exact code,
applies = yes, 5 s gate).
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

import make_tables as T  # noqa: E402
import score as SC  # noqa: E402
from verdict.eval import verdict_metrics as vm  # noqa: E402
from verdict.sv import vlm_window as W  # noqa: E402

R = os.path.join(ROOT, "results/verdict")
SEGMENT = ("P.130", "P.131a", "P.127")


def main():
    zone_tr, *_ = SC.golds_for("train")
    durs = [g["zone"][1] - g["zone"][0] for g in zone_tr if g["zone"][1] is not None]
    Wd = statistics.median(durs)
    d = os.path.join(R, "abl_full_test")
    pk = json.load(open(os.path.join(d, "packets.json")))
    forms = {}
    for l in open(os.path.join(d, "raw_sign.jsonl")):
        r = json.loads(l)
        forms[r["id"]] = W.parse_json(r["answer"]) or {}
    preds = []
    for e in pk["events"]:
        f = forms.get(e["id"], {})
        code = f.get("code") if f.get("code") in SEGMENT + ("P.102",) else e["code"]
        ap = f.get("governs_my_road")
        z = [e["pass_t"], e["pass_t"] + Wd] if (code in SEGMENT and ap == "yes") else None
        preds.append({"clip_id": e["chain"], "sign": code, "start_s": e["pass_t"], "zone": z,
                      "applies": ap if ap in ("yes", "no") else None, "end_type": "length" if z else None,
                      "confidence": e["score"], "rid": e["id"].lower()})
    od = os.path.join(R, "const_extent_test")                    # stored like any other run (export, T10)
    os.makedirs(od, exist_ok=True)
    json.dump(preds, open(os.path.join(od, "preds.json"), "w"), indent=1)
    json.dump({"method": "no extent reasoning (constant extent)", "W_s": Wd,
               "source_run": "abl_full_test"}, open(os.path.join(od, "config.json"), "w"), indent=1)
    ev = T.evaluate(preds)
    base = T.evaluate(T.load("vlm_perc_text_q4b_test_v3"))
    pi = T.paired_runs([(ev["_rows"], base["_rows"])], "iou")
    pe = T.paired_runs([(ev["_rows"], base["_rows"])], "early")
    # rule-reading precision / recall on the in-scope zone rules (exact code, applies = yes)
    zone_te, *_ = SC.golds_for("test")
    rules = [p for p in preds if p["zone"] is not None]
    res = vm.match_family(zone_te, rules, 5.0)
    exact = sum(1 for m in res.matches if m.pred is not None and m.pred["sign"] == m.gold["sign"])
    rp = round(exact / len(rules), 4) if rules else None
    rr = round(exact / len(zone_te), 4)
    out = {"W_seconds_train_median": round(Wd, 1), "n_train_zones": len(durs),
           "const_extent": {k: ev[k] for k in ("recall", "precision", "zone_iou_e2e", "correct_at_iou", "end_within_tol",
                                              "end_early", "code_acc_matched", "false_zones", "applies_ba")},
           "main": {k: base[k] for k in ("zone_iou_e2e", "end_early", "end_within_tol", "false_zones", "applies_ba")},
           "iou_const_minus_main": pi, "early_const_minus_main": pe,
           "rule_extraction": {"precision": rp, "recall": rr, "f1": round(2 * rp * rr / (rp + rr), 4) if rp and rr else None,
                               "n_rules": len(rules), "n_gold": len(zone_te)}}
    json.dump(out, open(os.path.join(ROOT, "experiments/verdict/extent_ablation.json"), "w"), indent=1, default=str)
    m, b = out["const_extent"], out["main"]
    md = ["# Ablation: không suy luận phạm vi (sinh tự động bởi `experiments/verdict/make_extent_ablation.py`)", "",
          f"Giữ nguyên câu trả lời VLM của hệ chính (mã, áp cho đường mình); bỏ phần suy luận phạm vi: mỗi luật có độ dài hằng "
          f"số W = {out['W_seconds_train_median']} s (trung vị {len(durs)} vùng vàng của **train**).", "",
          "| | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA |", "| --- | --- | --- | --- | --- | --- |",
          f"| Độ dài hằng số | {m['zone_iou_e2e']:.3f} | {T.fmt(m['end_within_tol'])} | {T.fmt(m['end_early'])} | {m['false_zones']} | {T.fmt(m['applies_ba'])} |",
          f"| Hệ chính | {b['zone_iou_e2e']:.3f} | {T.fmt(b['end_within_tol'])} | {T.fmt(b['end_early'])} | {b['false_zones']} | {T.fmt(b['applies_ba'])} |",
          "", f"Hiệu Zone IoU (hằng số − hệ chính): {T.fmt_pb(pi)}; hiệu kết thúc sớm: {T.fmt_pb(pe)}.", "",
          f"Đọc luật (mã đúng + áp = có, ghép trong ±5 s, {len(zone_te)} luật vàng có vùng): precision {rp}, recall {rr}, "
          f"F1 {out['rule_extraction']['f1']}."]
    open(os.path.join(ROOT, "experiments/verdict/EXTENT_ABLATION.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
