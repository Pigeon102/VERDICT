"""Sensitivity of the results to the junction threshold (why the label-free prior-matched threshold is safe).

    python experiments/verdict/threshold_sensitivity.py      # -> experiments/verdict/THRESHOLD_SENSITIVITY.md + .json

Re-assembles each run's stored answers (no model call) at other thresholds and scores Zone IoU on test:
  prior rate r in {0.15, 0.18, 0.22 (protocol), 0.26, 0.30}   threshold = quantile of the run's own P(intersection)
  val-chosen       threshold maximising junction balanced accuracy on the run's VAL twin (grid of select_thr), if any
  fixed 0.5        one threshold for every model
Reports, per run, Zone IoU at each setting, and whether the conclusions (ranking of methods, VERDICT vs VLM alone) hold.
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
import select_thr as ST  # noqa: E402

R = os.path.join(ROOT, "results/verdict")
RATES = [0.15, 0.18, 0.22, 0.26, 0.30]
RUNS = [("VERDICT (Qwen 4B zero-shot)", "vlm_perc_text_q4b_test_v3", "vlm_perc_text_q4b_val_v3"),
        ("Qwen 9B + perception", "vlm_perc_text_q9b_test", None),
        ("Qwen 27B + perception", "vlm_perc_text_q27b_test", None),
        ("Gemma-4-E4B + perception", "vlm_perc_text_gemma4e4b_test", None),
        ("LoRA văn bản", "hub_text_rb2_test", "hub_text_rb2_val"),
        ("LoRA văn bản cùng thông tin", "hub_serial2_rb2_test", "hub_serial2_rb2_val"),
        ("Latent v2 MLP", "hub_mlp_rb2_test", "hub_mlp_rb2_val"),
        ("Latent v2 encoder", "hub_enc_rb2_test", "hub_enc_rb2_val"),
        ("Latent v3b", "hub_v3b_rb2_test", "hub_v3b_rb2_val")]


def p_int(d):
    return {json.loads(l)["id"]: json.loads(l)["p"] for l in open(os.path.join(d, "raw_junction.jsonl"))}


def assemble_at(run, thr):
    import run_vlm_perception as RV
    from verdict.sv import vlm_window as W
    d = os.path.join(R, run)
    pk = json.load(open(os.path.join(d, "packets.json")))
    if "events" not in pk:
        pk = json.load(open(os.path.join(R, "hub", "test", "packets.json")))
    forms = {}
    for l in open(os.path.join(d, "raw_sign.jsonl")):
        r = json.loads(l)
        forms[r["id"]] = W.parse_json(r["answer"]) or {}
    tmp = os.path.join(R, "_thr_tmp")
    os.makedirs(tmp, exist_ok=True)
    return RV.assemble([dict(e) for e in pk["events"]], forms, RV.junction_events(pk["junction_candidates"], p_int(d), thr), tmp)


def val_chosen(val_run):
    """select_thr --mode val logic: grid threshold with the best junction balanced accuracy on val (ties -> higher)."""
    from junction_check import labels_for
    d = os.path.join(R, val_run)
    pk = json.load(open(os.path.join(d, "packets.json")))
    if "junction_candidates" not in pk:
        pk = json.load(open(os.path.join(R, "hub", "val", "packets.json")))
    zone, *_ = ST.golds_for("val")
    lab = labels_for(pk["junction_candidates"], zone)
    p = {k: v.get("intersection", 0.0) for k, v in p_int(d).items()}
    pos = [k for k, v in lab.items() if v == "intersection"]; neg = [k for k, v in lab.items() if v == "not"]
    grid = {t: (sum(p.get(k, 0) >= t for k in pos) / len(pos) + sum(p.get(k, 0) < t for k in neg) / len(neg)) / 2
            for t in ST.GRID}
    return max(ST.GRID, key=lambda t: (grid[t], t))


def main():
    res, md = {}, ["# Độ nhạy theo ngưỡng P(nút giao) (sinh tự động bởi `experiments/verdict/threshold_sensitivity.py`)", "",
                   "Lắp ráp lại câu trả lời đã lưu (không gọi model) ở các ngưỡng khác nhau; Zone IoU đầu–cuối trên test.",
                   "Giao thức chính: tỉ lệ nền 0,22 của train. Chọn trên val: ngưỡng có balanced accuracy nút giao tốt nhất trên val (35 ứng viên).", "",
                   "| Phương pháp | " + " | ".join(f"tỉ lệ {r:.2f}" for r in RATES) + " | chọn trên val | cố định 0,5 |",
                   "| --- | " + " | ".join("---" for _ in RATES) + " | --- | --- |"]
    for name, run, val in RUNS:
        if T.load(run) is None:
            continue
        ps = sorted((v.get("intersection", 0.0) for v in p_int(os.path.join(R, run)).values()), reverse=True)
        row = {}
        for r in RATES:
            thr = ps[max(1, int(round(r * len(ps)))) - 1]
            row[f"rate_{r}"] = {"thr": round(thr, 4), "iou": T.evaluate(assemble_at(run, thr))["zone_iou_e2e"]}
        if val and os.path.exists(os.path.join(R, val, "raw_junction.jsonl")):
            t = val_chosen(val)
            row["val_chosen"] = {"thr": t, "iou": T.evaluate(assemble_at(run, t))["zone_iou_e2e"]}
        row["fixed_0.5"] = {"thr": 0.5, "iou": T.evaluate(assemble_at(run, 0.5))["zone_iou_e2e"]}
        res[run] = row
        cells = [f"{row[f'rate_{r}']['iou']:.3f}" + (" **" if r == 0.22 else "") for r in RATES]
        vc = row.get("val_chosen")
        md.append(f"| {name} | " + " | ".join(cells) + f" | {vc['iou']:.3f} (ngưỡng {vc['thr']})" if vc else
                  f"| {name} | " + " | ".join(cells) + " | –")
        md[-1] += f" | {row['fixed_0.5']['iou']:.3f} |"
    alone27 = T.evaluate(T.load("vlm_alone_onto_q27b_test"))["zone_iou_e2e"]
    # the rate-matched thresholds and the val-chosen one; a fixed 0.5 is reported separately (it is known not to transfer
    # across models: zero-shot probabilities rarely exceed 0.5)
    worst = min(min(v["iou"] for k, v in row.items() if k != "fixed_0.5") for row in res.values())
    worst_fixed = min(row["fixed_0.5"]["iou"] for row in res.values())
    md += ["", f"** = giao thức chính. VLM đơn tốt nhất (27B có ontology): {alone27:.3f}. Giá trị thấp nhất của mọi phương pháp "
               f"có perception ở các tỉ lệ 0,15–0,30 và ngưỡng chọn trên val: {worst:.3f}"
               + (f" > {alone27:.3f}, nên kết luận \"perception + VLM nhỏ hơn hẳn VLM đơn\" không phụ thuộc ngưỡng theo tỉ lệ."
                  if worst > alone27 else f" ≤ {alone27:.3f}: kết luận phụ thuộc ngưỡng.")
               + f" Ngưỡng cố định 0,5 không dùng chung được giữa các model (thấp nhất {worst_fixed:.3f})."]
    json.dump({"runs": res, "vlm_alone_27b": alone27}, open(os.path.join(ROOT, "experiments/verdict/threshold_sensitivity.json"), "w"), indent=1)
    open(os.path.join(ROOT, "experiments/verdict/THRESHOLD_SENSITIVITY.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
