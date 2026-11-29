"""Per-perception ablation (PLAN §8): what each perception module adds, what it costs, and whether it is a real benefit.

    python experiments/verdict/make_ablation_perception.py      # -> experiments/verdict/ABLATION_PERCEPTION.md (+ .json)

Runs: results/verdict/abl_<variant>_{val,test} from run_vlm_perception.py (zero-shot Qwen3.5-4B, text channel), each
re-assembled at the label-free prior-matched threshold (select_thr.py --mode prior; uniform candidates: train rate
0.1318). The full system is abl_full_* (test: identical to vlm_perc_text_q4b_test_v3, a determinism check).

Effect of a module = (system WITH the module) - (system WITHOUT it): full - variant for a removal, variant - full for an
addition. Accuracy: paired clip bootstrap (2000) over gold zones of Zone IoU, early end, exact code; cost: VLM calls,
prompt tokens, VLM seconds (cost.json); reliability: from the stored sign answers. Verdict (fixed rule, PLAN §8):
  real benefit  accuracy up (some CI excludes 0, none worse) at no extra cost, or accuracy not down at lower cost
  trade-off     accuracy up at higher cost, accuracy down at lower cost, or one metric up and another down
  harmful       accuracy down (CI excludes 0) without a cost saving        (extension of the PLAN rule)
  cost only     no measurable accuracy change, higher cost                  (extension of the PLAN rule)
  not measurable  no CI excludes 0, cost unchanged (|change| <= 5 %)
Cost = prompt tokens (the VLM workload; calls and seconds move with it). Perception compute (e.g. Mask2Former time)
is not in cost.json and is reported in the notes, not in the rule.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import make_tables as T  # noqa: E402
from verdict.sv import vlm_window as W  # noqa: E402

R = "results/verdict"
# (module, removal | addition, run tag, what the variant does)
VARIANTS = [
    ("P2 phân loại mã biển", "bớt", "detcodes", "mã lấy từ detector thay vì bộ phân loại"),
    ("P3 điểm đi ngang: độ lệch 36 frame", "bớt", "off0", "điểm đi ngang = frame cuối còn thấy biển"),
    ("P3 điểm đi ngang: cả mốc bắt đầu", "bớt", "first", "vùng bắt đầu từ lúc thấy biển"),
    ("P4 ứng viên nút giao (segmentation)", "bớt", "uniform", "ứng viên đều mỗi 2 s, VLM tự phán"),
    ("Gợi ý segmentation trong prompt", "bớt", "nocues", "bỏ dòng gợi ý (vạch qua đường, mở ngang)"),
    ("P5 v2 biển phụ + OCR nháp", "thêm", "plates", "thêm loại biển phụ (P5 v2) và bản nháp OCR vào gói biển"),
    ("P5 v3 biển phụ + OCR nháp", "thêm", "plates3", "như trên với P5 v3 (crop cùng hình dạng, 5 frame)"),
    ("P7 giao thông hỗn hợp", "thêm", "traffic", "nối mảnh track bị xe che + tóm tắt giao thông"),
]
METRICS = [("iou", "Zone IoU", +1), ("early", "kết thúc sớm", -1), ("code", "đúng mã", +1)]


def reliability(run):
    d = os.path.join(R, run, "raw_sign.jsonl")
    pk = json.load(open(os.path.join(R, run, "packets.json")))
    code = {e["id"]: e["code"] for e in pk.get("events", [])}
    rows = [json.loads(l) for l in open(d)]
    n = len(rows)
    forms = [W.parse_json(r["answer"]) or {} for r in rows]
    halluc = sum(bool(set(r.get("cited") or []) - set(r.get("available") or [])) for r in rows)
    unparsed = sum(not r.get("parsed", bool(f)) for r, f in zip(rows, forms))
    abstain = sum(f.get("governs_my_road") not in ("yes", "no") for f in forms)
    override = sum(bool(f.get("code")) and r["id"] in code and f["code"] != code[r["id"]] for r, f in zip(rows, forms))
    return {"n": n, "hallucinated": round(halluc / n, 3), "unparsed": round(unparsed / n, 3),
            "abstain": round(abstain / n, 3), "vlm_changes_code": round(override / n, 3)}


def cost(run):
    p = os.path.join(R, run, "cost.json")
    return json.load(open(p)) if os.path.exists(p) else None


def verdict(effects, dtok):
    up = [k for k, pb, sgn in effects if pb.get("lo") is not None and (pb["lo"] > 0 if sgn > 0 else pb["hi"] < 0)]
    down = [k for k, pb, sgn in effects if pb.get("lo") is not None and (pb["hi"] < 0 if sgn > 0 else pb["lo"] > 0)]
    c_up, c_down = dtok > 0.05, dtok < -0.05
    if up and down:
        return "đánh đổi (giữa các metric)", up, down
    if up:
        return ("đánh đổi" if c_up else "lợi thật"), up, down
    if down:
        return ("đánh đổi" if c_down else "có hại"), up, down
    if c_down:
        return "lợi thật (chỉ giảm chi phí)", up, down
    return ("chỉ tốn thêm chi phí" if c_up else "không đo được"), up, down


def main():
    full_val = "abl_full_val" if os.path.exists(os.path.join(R, "abl_full_val", "preds.json")) else "vlm_perc_text_q4b_val_v3"
    full_t = T.evaluate(T.load("abl_full_test"))
    fv = T.evaluate(T.load(full_val), split="val")
    cf, rf = cost("abl_full_test"), reliability("abl_full_test")
    jf = T.junction_items("abl_full_test")
    out = {"full": {"test": {k: v for k, v in full_t.items() if not k.startswith("_")}, "cost": cf, "reliability": rf,
                    "val_run": full_val}}
    md = ["# Ablation theo từng perception (sinh tự động bởi `experiments/verdict/make_ablation_perception.py`)", "",
          "Hệ nền: kênh văn bản zero-shot, Qwen3.5-4B, ngưỡng P(nút giao) khớp tỉ lệ nền của train (không dùng nhãn). "
          "Hiệu ứng = hệ **có** bộ đó − hệ **không có** bộ đó; paired clip bootstrap 2000 lần trên test (55 vùng vàng, "
          "19 clip). Val (23 vùng) chỉ để đọc xu hướng.", "",
          f"Hệ đầy đủ (test, `abl_full_test`): Zone IoU {T.fmt(full_t['zone_iou_e2e'])}, kết thúc sớm "
          f"{T.fmt(full_t['end_early'])}, đúng mã {T.fmt(full_t['code_acc_matched'])}, recall {T.fmt(full_t['recall'])}, "
          f"áp cho đường mình BA {T.fmt(full_t['applies_ba'])}, AUROC nút giao {T.fmt(T.auroc(jf))}; "
          f"{cf['vlm_calls']} lần gọi VLM, {cf['prompt_tokens']:,} token đầu vào, {cf['sign_events']} mốc biển.", "",
          "## Độ chính xác (test)", "",
          "| Bộ | Biến thể | Δ Zone IoU [CI95] | Δ kết thúc sớm [CI95] | Δ đúng mã [CI95] | Recall có / không | AUROC nút giao có / không | Val: Zone IoU có / không |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    md_cost = ["", "## Chi phí và độ tin cậy (test)", "",
               "| Bộ | Lần gọi VLM có / không | Token đầu vào có / không (Δ %) | Mốc biển có / không | Bịa id | Không parse được | Abstain | VLM đổi mã của perception |",
               "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    md_v = ["", "## Kết luận theo quy tắc cố định (PLAN §8)", "", "| Bộ | Kết luận | Tăng (CI không chứa 0) | Giảm | Δ token |",
            "| --- | --- | --- | --- | --- |"]
    for mod, kind, tag, what in VARIANTS:
        rt, rv = f"abl_{tag}_test", f"abl_{tag}_val"
        if T.load(rt) is None:
            md.append(f"| {mod} | missing `{rt}` | | | | | | |"); continue
        ev = T.evaluate(T.load(rt))
        cv = cost(rt)
        with_, without = ((full_t, ev) if kind == "bớt" else (ev, full_t))
        c_with, c_without = ((cf, cv) if kind == "bớt" else (cv, cf))
        effects = [(name, T.paired_runs([(with_["_rows"], without["_rows"])], k), sgn) for k, name, sgn in METRICS]
        dtok = c_with["prompt_tokens"] / c_without["prompt_tokens"] - 1
        v, up, down = verdict(effects, dtok)
        jv = T.junction_items(rt)
        same_cands = tag != "uniform"
        a_with, a_without = (T.auroc(jf), T.auroc(jv)) if kind == "bớt" else (T.auroc(jv), T.auroc(jf))
        auc = f"{T.fmt(a_with)} / {T.fmt(a_without)}" + ("" if same_cands else " (tập ứng viên khác, không so trực tiếp)")
        vals = "–"
        if T.load(rv) is not None:
            vv = T.evaluate(T.load(rv), split="val")
            vw, vo = (fv, vv) if kind == "bớt" else (vv, fv)
            vals = f"{T.fmt(vw['zone_iou_e2e'])} / {T.fmt(vo['zone_iou_e2e'])}"
        rel = reliability(rt) if kind == "thêm" else rf
        md.append(f"| {mod} | {kind}: {what} | {T.fmt_pb(effects[0][1])} | {T.fmt_pb(effects[1][1])} | "
                  f"{T.fmt_pb(effects[2][1])} | {T.fmt(with_['recall'])} / {T.fmt(without['recall'])} | {auc} | {vals} |")
        md_cost.append(f"| {mod} | {c_with['vlm_calls']} / {c_without['vlm_calls']} | {c_with['prompt_tokens']:,} / "
                       f"{c_without['prompt_tokens']:,} ({dtok:+.1%}) | {c_with['sign_events']} / {c_without['sign_events']} | "
                       f"{rel['hallucinated']} | {rel['unparsed']} | {rel['abstain']} | {rel['vlm_changes_code']} |")
        md_v.append(f"| {mod} | **{v}** | {', '.join(up) or '–'} | {', '.join(down) or '–'} | {dtok:+.1%} |")
        out[tag] = {"module": mod, "kind": kind, "verdict": v, "up": up, "down": down, "d_tokens": round(dtok, 4),
                    "effects": {n: pb for n, pb, _ in effects}, "test": {k: x for k, x in ev.items() if not k.startswith("_")},
                    "cost": cv, "reliability": reliability(rt), "auroc_with_without": [a_with, a_without]}
    md_cost.append("")
    md_cost.append("Độ tin cậy ở cột \"bớt\" là của hệ đầy đủ (bộ đó có mặt); ở cột \"thêm\" là của hệ đã thêm bộ đó.")
    md += md_cost + md_v
    json.dump(out, open("experiments/verdict/ablation_perception.json", "w"), indent=1, default=str)
    open("experiments/verdict/ABLATION_PERCEPTION.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
