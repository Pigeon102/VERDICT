"""Ablation "MapDR-style": the method family of MapDR (Chang et al., CVPR 2025, arXiv 2410.23780) applied to our task.

    python experiments/verdict/make_mapdr_baseline.py      # -> experiments/verdict/MAPDR_BASELINE.md + mapdr_baseline.json

MapDR solves (1) rule extraction from the sign images (RuleVLM: a VLM reads the visually prompted sign and outputs JSON)
and (2) rule-lane correspondence (which lanes the rule applies to). Neither of its baselines models where a rule STOPS
applying (no zone, no end event; their clips are a 100 m x 100 m window around the sign). The faithful transfer:
  rule extraction   = the VLM's own answer on our visually prompted sign form (code read by the VLM, stored answers of
                      the main system, abl_full_test = vlm_perc_text_q4b_test_v3; the VLM sees the close-up and the
                      frame with the sign boxed, like MapDR's VisualPrompt / RuleVLM input)
  correspondence    = "governs my road" yes / no (our analogue of rule-lane association; unsure -> no rule emitted)
  extent            = none; to score Zone IoU the rule is given a constant extent: [pass, pass + W], W = median zone
                      duration of the TRAIN gold zones (no val / test label used)
Scored with the metric hierarchy (make_tables.evaluate) and paired against the main system, plus MapDR-style rule
extraction precision / recall: a rule = (exact code, applies = yes), matched to the gold rules within the 5 s gate.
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
    ev = T.evaluate(preds)
    base = T.evaluate(T.load("vlm_perc_text_q4b_test_v3"))
    pi = T.paired_runs([(ev["_rows"], base["_rows"])], "iou")
    pe = T.paired_runs([(ev["_rows"], base["_rows"])], "early")
    # MapDR-style rule extraction P / R on the in-scope zone rules (exact code, applies = yes)
    zone_te, *_ = SC.golds_for("test")
    rules = [p for p in preds if p["zone"] is not None]
    res = vm.match_family(zone_te, rules, 5.0)
    exact = sum(1 for m in res.matches if m.pred is not None and m.pred["sign"] == m.gold["sign"])
    rp = round(exact / len(rules), 4) if rules else None
    rr = round(exact / len(zone_te), 4)
    out = {"W_seconds_train_median": round(Wd, 1), "n_train_zones": len(durs),
           "mapdr_style": {k: ev[k] for k in ("recall", "precision", "zone_iou_e2e", "correct_at_iou", "end_within_tol",
                                              "end_early", "code_acc_matched", "false_zones", "applies_ba")},
           "main": {k: base[k] for k in ("zone_iou_e2e", "end_early", "end_within_tol", "false_zones", "applies_ba")},
           "iou_mapdr_minus_main": pi, "early_mapdr_minus_main": pe,
           "rule_extraction": {"precision": rp, "recall": rr, "f1": round(2 * rp * rr / (rp + rr), 4) if rp and rr else None,
                               "n_rules": len(rules), "n_gold": len(zone_te)}}
    json.dump(out, open(os.path.join(ROOT, "experiments/verdict/mapdr_baseline.json"), "w"), indent=1, default=str)
    m, b = out["mapdr_style"], out["main"]
    md = ["# Ablation kiểu MapDR (sinh tự động bởi `experiments/verdict/make_mapdr_baseline.py`)", "",
          "MapDR (Chang et al., CVPR 2025) trích luật từ biển bằng VLM (RuleVLM) và gán luật cho làn; **không mô hình hoá "
          "luật hết hiệu lực ở đâu**. Chuyển sang bài của mình:",
          "",
          "- trích luật = câu trả lời của VLM trên ảnh có đánh dấu biển (như VisualPrompt / RuleVLM);",
          "- gán làn = \"áp cho đường mình\";",
          f"- phạm vi = hằng số W = {out['W_seconds_train_median']} s (trung vị độ dài {len(durs)} vùng vàng của **train**).",
          "",
          "Cùng câu trả lời VLM với hệ chính, chỉ khác phần phạm vi (không có ứng viên nút giao, không có ASP).", "",
          "| | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA |", "| --- | --- | --- | --- | --- | --- |",
          f"| Kiểu MapDR (phạm vi hằng số) | {m['zone_iou_e2e']:.3f} | {T.fmt(m['end_within_tol'])} | {T.fmt(m['end_early'])} | {m['false_zones']} | {T.fmt(m['applies_ba'])} |",
          f"| Hệ chính (VERDICT, kênh văn bản) | {b['zone_iou_e2e']:.3f} | {T.fmt(b['end_within_tol'])} | {T.fmt(b['end_early'])} | {b['false_zones']} | {T.fmt(b['applies_ba'])} |",
          "", f"Hiệu Zone IoU (MapDR − hệ chính): {T.fmt_pb(pi)}; hiệu kết thúc sớm: {T.fmt_pb(pe)}.", "",
          f"Trích luật kiểu MapDR (luật = mã đúng + áp = có, ghép trong ±5 s với {len(zone_te)} luật vàng có vùng): "
          f"precision {rp}, recall {rr}, F1 {out['rule_extraction']['f1']}."]
    open(os.path.join(ROOT, "experiments/verdict/MAPDR_BASELINE.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
