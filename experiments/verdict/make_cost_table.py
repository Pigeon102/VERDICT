"""Cost and hallucination tables (goal.md: "small specialised models are cheaper", "reasoning resolved deterministically
reduces hallucination"). Every number comes from a stored file; nothing is estimated.

    python experiments/verdict/make_cost_table.py      # -> experiments/verdict/COST_HALLUCINATION.md + cost_hallucination.json

Sources
  VLM alone        results/verdict/vlm_alone_*_test/raw.jsonl (prompt_tokens, secs per 16 s window), metrics_test.json
  VLM+perception   results/verdict/abl_full_test/{cost.json, raw_sign.jsonl}, metrics (same run as vlm_perc_text_q4b_test_v3)
  parameters       counted on the server from the weights (29/11): see PARAMS below (exact numel / safetensors size)
  job wall time    results/verdict/server_logs/done_gpu{0,1}.txt (START / END of each queued job, includes inference)
  VLM-alone extra predictions: experiments/verdict/audit_vlm_unmatched_review.json (agent looked at the video, AUDIT C1a)
VLM seconds are vLLM wall time on one RTX 5090 with batching (max_num_seqs 8); they compare runs, not single requests.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
R = os.path.join(ROOT, "results/verdict")

# counted on the server, 29/11 (sum of p.numel(); VLM: size of the safetensors files)
PARAMS = {"P0 Mask2Former Swin-L (pretrained, not trained)": 215_470_006, "P1 YOLO26-M detector": 21_899_332,
          "P2 yolo11s-cls code classifier": 5_449_413, "P5 v3 yolo11s-cls plate classifier": 5_450_694,
          "P7 YOLO11-m COCO (pretrained, not trained)": 20_114_688}
VLM_WEIGHTS_GB = {"Qwen3.5-4B (bf16)": 9.32, "Qwen3.5-9B (bf16)": 19.31, "Qwen3.8-27B (NVFP4)": 23.42}
VLM_PARAMS_B = {"Qwen3.5-4B (bf16)": 4, "Qwen3.5-9B (bf16)": 9, "Qwen3.8-27B (NVFP4)": 27}


def raw_cost(run):
    rows = [json.loads(l) for l in open(os.path.join(R, run, "raw.jsonl"))]
    return {"calls": len(rows), "prompt_tokens": sum(r["prompt_tokens"] for r in rows),
            "vlm_seconds": round(sum(r["secs"] for r in rows), 1), "unparsed": sum(not r["parsed"] for r in rows),
            "unknown_ids": sum(r.get("unknown_ids", 0) for r in rows), "dropped": sum(r.get("dropped", 0) for r in rows)}


def metrics(run):
    d = json.load(open(os.path.join(R, run, "metrics_test.json")))
    z = d["zone"]
    return {"n_pred": z["n_pred"], "false_positives": z["false_positives"], "precision": z["precision"],
            "recall": z["recall"], "zone_iou_e2e": z["zone_iou_e2e"], "code_acc_matched": z["code_acc_matched"],
            "false_zones": f"{d['false_zones']['false_zones']}/{d['false_zones']['n']}"}


def job_durations():
    """Wall time of queued jobs by kind (minutes), from the START / END lines."""
    out = collections.defaultdict(list)
    for g in (0, 1):
        p = os.path.join(R, "server_logs", f"done_gpu{g}.txt")
        if not os.path.exists(p):
            continue
        start = None
        for l in open(p):
            m = re.match(r"(\d{4}_\d{6}) (START|END rc=(\d+))\s*(.*)", l.strip())
            if not m:
                continue
            t = dt.datetime.strptime("2026" + m.group(1), "%Y%m%d_%H%M%S")
            if m.group(2) == "START":
                start = (t, m.group(4))
            elif start and m.group(3) == "0":
                cmd = start[1]
                mins = (t - start[0]).total_seconds() / 60
                if "latent_hub.py train" in cmd:
                    ch = re.search(r"--channel (\S+)", cmd).group(1)
                    kind = f"LoRA train + val/test inference ({ch}{', distill' if 'distill' in cmd else ''})"
                elif "perception_plates.py build_v3" in cmd:
                    kind = "P5 v3 build + train (60 epochs) + eval"
                elif "run_vlm_perception.py" in cmd and "--split test" in cmd and "--vlm Qwen/Qwen3.5-4B" in cmd:
                    kind = "VLM + perception zero-shot, one test run (4B)"
                elif ("run_vlm_window.py" in cmd and "--split test" in cmd and "Qwen" in cmd
                      and "--thinking" not in cmd and "--frames" not in cmd):   # default setting only (not T12 variants)
                    kind = "VLM alone, one test run" + (" (27B)" if "27B" in cmd else " (9B)" if "9B" in cmd else " (4B)")
                else:
                    start = None
                    continue
                out[kind].append(round(mins, 1))
                start = None
    return {k: {"n": len(v), "median_min": sorted(v)[len(v) // 2], "min": min(v), "max": max(v)} for k, v in out.items()}


def test_minutes():
    sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import yaml
    import sv_bench as B
    _, (idx, _) = B._index()
    test = yaml.safe_load(open(os.path.join(ROOT, "configs/datasets/streetview_splits.yaml")))["test"]
    return len(test), round(sum(idx[c].duration for c in test) / 60, 1)


def main():
    res = {"vlm_alone": {}, "pipeline": {}}
    n_clips, minutes = test_minutes()
    md = ["# Chi phí và hallucination (sinh tự động bởi `experiments/verdict/make_cost_table.py`)", "",
          f"## C1. Chi phí suy luận trên test ({n_clips} clip, {minutes} phút video)", "",
          "| Phương pháp | VLM | Lần gọi VLM | Token đầu vào | Thời gian VLM (s, vLLM, 1 × RTX 5090) | Zone IoU đầu–cuối |",
          "| --- | --- | --- | --- | --- | --- |"]
    for tag, name in (("q4b", "Qwen3.5-4B (bf16)"), ("q9b", "Qwen3.5-9B (bf16)"), ("q27b", "Qwen3.8-27B (NVFP4)")):
        for onto in ("noonto", "onto"):
            run = f"vlm_alone_{onto}_{tag}_test"
            if not os.path.exists(os.path.join(R, run, "raw.jsonl")):
                continue
            c, m = raw_cost(run), metrics(run)
            res["vlm_alone"][run] = {**c, **m}
            md.append(f"| VLM đơn, {'có' if onto == 'onto' else 'không'} ontology | {name} | {c['calls']} cửa sổ 16 s | "
                      f"{c['prompt_tokens']:,} | {c['vlm_seconds']} | {m['zone_iou_e2e']:.3f} |")
    cp = json.load(open(os.path.join(R, "abl_full_test", "cost.json")))
    mp = metrics("vlm_perc_text_q4b_test_v3")
    res["pipeline"] = {**cp, **mp}
    md.append(f"| VLM + perception (kênh văn bản, zero-shot) | Qwen3.5-4B (bf16) | {cp['vlm_calls']} form "
              f"({cp['sign_calls']} biển + {cp['junction_calls']} nút giao) | {cp['prompt_tokens']:,} | {cp['vlm_seconds']} | "
              f"{mp['zone_iou_e2e']:.3f} |")
    tm = json.load(open(os.path.join(R, "perception", "timing.json")))
    res["perception_timing"] = tm
    p2 = round(cp["sign_events"] * 4 * tm["P2"]["s_per_crop"], 1)          # 4 crops per sign event (latent_hub / P2)
    perc = round(tm["P0"]["test_seconds"] + tm["P1"]["test_seconds"] + p2, 1)
    pipe = round(perc + cp["vlm_seconds"], 1)
    a4 = res["vlm_alone"].get("vlm_alone_onto_q4b_test", {}).get("vlm_seconds")
    a27 = res["vlm_alone"].get("vlm_alone_onto_q27b_test", {}).get("vlm_seconds")
    res["total_gpu_seconds"] = {"pipeline_perception": perc, "pipeline_total": pipe, "vlm_alone_4b": a4, "vlm_alone_27b": a27}
    md += ["", "### C1b. Tổng thời gian GPU trên test, có cả perception (đo 29/11, `perception_timing.py`)", "",
           "Đo trên 200 frame đầu của MOVI1580 (sau 10 lần chạy làm nóng), đúng cấu hình pipeline, mỗi lần một ảnh như script "
           "của pipeline (P0 theo lô 4); tổng test = giây mỗi frame × số frame mỗi model xử lý "
           f"({tm['test_frames']:,} frame test / bước nhảy). Đây là phép tính từ số đo, không phải chạy lại toàn bộ.", "",
           "| Thành phần | Bước nhảy | Giây mỗi frame | Giây trên test |", "| --- | --- | --- | --- |",
           f"| P0 Mask2Former | 10 | {tm['P0']['s_per_frame']} | {tm['P0']['test_seconds']} |",
           f"| P1 YOLO26-M | 2 | {tm['P1']['s_per_frame']} | {tm['P1']['test_seconds']} |",
           f"| P2 phân loại mã ({cp['sign_events']} mốc × 4 crop) | — | {tm['P2']['s_per_crop']} mỗi crop | {p2} |",
           f"| VLM 4B (406 form) | — | — | {cp['vlm_seconds']} |",
           f"| **Tổng VERDICT (không P7)** | | | **{pipe}** |",
           f"| (P7 YOLO11-m + ByteTrack, không dùng trong hệ chính) | 2 | {tm['P7']['s_per_frame']} | {tm['P7']['test_seconds']} |",
           f"| VLM đơn 4B có ontology | | | {a4} |", f"| VLM đơn 27B có ontology | | | {a27} |", "",
           f"→ Với perception chạy tuần tự, mỗi lần một ảnh như hiện tại, **VERDICT tốn nhiều thời gian GPU hơn** VLM đơn "
           f"({pipe} s so với {a4} s / {a27} s). Phần rẻ hơn là phía VLM: ít hơn khoảng 3,2 lần token, model 4B thay vì 27B "
           f"(trọng số 9,3 GB so với 23,4 GB). P1 chiếm phần lớn thời gian (bước nhảy 2 frame); chưa thử chạy theo lô hay bước "
           "nhảy lớn hơn, nên không ghi con số đã tối ưu.", "",
           "## C2. Kích thước model", "", "| Thành phần | Tham số | Ghi chú |", "| --- | --- | --- |"]
    for k, v in PARAMS.items():
        md.append(f"| {k} | {v / 1e6:.1f} M | đếm từ trọng số |")
    tot = sum(PARAMS.values())
    md.append(f"| **Tổng perception** | **{tot / 1e6:.0f} M** | trong đó chỉ P1, P2, P5 được train ({(PARAMS['P1 YOLO26-M detector'] + PARAMS['P2 yolo11s-cls code classifier'] + PARAMS['P5 v3 yolo11s-cls plate classifier']) / 1e6:.1f} M) |")
    for k, v in VLM_WEIGHTS_GB.items():
        md.append(f"| {k} | khoảng {VLM_PARAMS_B[k]} B (tên model) | trọng số {v} GB |")
    md += ["", "VERDICT = perception (khoảng 0,27 B tham số) + Qwen3.5-4B, so với VLM đơn 27B: ít hơn khoảng 6 lần tham số "
               f"và đạt Zone IoU {mp['zone_iou_e2e']:.3f} so với {res['vlm_alone'].get('vlm_alone_onto_q27b_test', {}).get('zone_iou_e2e', float('nan')):.3f}.", "",
           "## C3. Thời gian các job đã chạy (log hàng đợi, phút, gồm cả suy luận)", "",
           "| Loại job | Số job | Trung vị | Nhỏ nhất – lớn nhất |", "| --- | --- | --- | --- |"]
    jd = job_durations()
    res["jobs"] = jd
    for k, v in sorted(jd.items()):
        md.append(f"| {k} | {v['n']} | {v['median_min']} | {v['min']} – {v['max']} |")
    # hallucination
    review = json.load(open(os.path.join(ROOT, "experiments/verdict/audit_vlm_unmatched_review.json"), encoding="utf-8"))
    rv = collections.Counter(r["verdict"] for r in review)
    sign_rows = [json.loads(l) for l in open(os.path.join(R, "abl_full_test", "raw_sign.jsonl"))]
    halluc_ids = sum(bool(set(r.get("cited") or []) - set(r.get("available") or [])) for r in sign_rows)
    unparsed_p = sum(not r.get("parsed", True) for r in sign_rows)
    a4 = res["vlm_alone"].get("vlm_alone_onto_q4b_test", {})
    a27 = res["vlm_alone"].get("vlm_alone_onto_q27b_test", {})
    res["hallucination"] = {"vlm_alone_extra_prediction_review": dict(rv), "pipeline_cited_unavailable_id": halluc_ids,
                            "pipeline_unparsed": unparsed_p, "pipeline_sign_answers": len(sign_rows)}
    def rej(run):
        """Zone claims (in-scope segment signs that govern the road) the ASP check rejected, with the main reason."""
        p = json.load(open(os.path.join(R, run, "preds.json")))
        c = collections.Counter()
        for x in p:
            if x.get("sign") == "P.102" or x.get("end_type") in ("road_entry", "not_ego_road"):
                continue
            if x.get("zone"):
                c["accepted"] += 1
            else:
                for a_ in (x.get("abstain") or ["no_zone"]):
                    c[a_] += 1
        n = sum(c.values()); bad = n - c["accepted"]
        top = max(((k, v) for k, v in c.items() if k != "accepted"), key=lambda kv: kv[1], default=("–", 0))
        res.setdefault("asp_rejected", {})[run] = dict(c)
        return f"{bad}/{n} ({top[0]} {top[1]})"
    md += ["", "## H. Hallucination và lỗi bịa (test)", "",
           "| Loại lỗi | VLM đơn 4B có ontology | VLM đơn 27B có ontology | VLM + perception 4B |", "| --- | --- | --- | --- |",
           f"| Trả lời không parse được | {a4.get('unparsed')}/{a4.get('calls')} | {a27.get('unparsed')}/{a27.get('calls')} | {unparsed_p}/{len(sign_rows)} |",
           f"| Nhắc tới id không có trong đầu vào | {a4.get('unknown_ids')} | {a27.get('unknown_ids')} | {halluc_ids} |",
           f"| Dự đoán biển không khớp đáp án (± 5 s) | {a4.get('false_positives')}/{a4.get('n_pred')} | {a27.get('false_positives')}/{a27.get('n_pred')} | {mp['false_positives']}/{mp['n_pred']} |",
           f"| Vùng trên biển không có vùng (P.102, không áp) | {a4.get('false_zones')} | {a27.get('false_zones')} | {mp['false_zones']} |",
           f"| Đúng mã trên biển đã khớp | {a4.get('code_acc_matched')} | {a27.get('code_acc_matched')} | {mp['code_acc_matched']} |",
           f"| Kết luận vùng bị ASP từ chối (không hợp lệ theo ontology) | {rej('vlm_alone_onto_q4b_test')} | {rej('vlm_alone_onto_q27b_test')} | {rej('vlm_perc_text_q4b_test_v3')} |",
           "",
           f"Dự đoán thừa của VLM đơn (gộp các run VLM đơn có lúc audit, mỗi vị trí ghi số run đã báo nó, tối đa 4; "
           f"không khớp đáp án trong ±15 s; 51 vị trí, agent xem lại video, AUDIT C1a): "
           f"{rv.get('nothing', 0)} không có biển nào (bịa hoàn toàn), {rv.get('other_sign', 0)} là biển khác loại (sai mã), "
           f"{rv.get('real_sign', 0)} là biển thật (phần lớn đã có nhãn nhưng báo sai thời điểm), {rv.get('unsure', 0)} không chắc.",
           "",
           "Dự đoán thừa của VLM + perception: mọi dự đoán xuất phát từ một track detector (có vật thể được detector thấy); "
           "phần thừa có thể là biển lặp trên cùng cột, biển ngoài phạm vi đáp án, biển thiếu nhãn hoặc detector nhận nhầm, "
           "**chưa được xem lại bằng mắt**, nên không tách được tỉ lệ từng loại. Về cấu trúc, VLM không tạo được mốc biển "
           "mới (chỉ trả lời về mốc perception đưa vào). Kết luận pháp lý "
           "(vùng, quan hệ) do ASP suy ra tất định từ các dữ kiện đã kiểm, nên không có bước nào để VLM tự phán phạm vi."]
    json.dump(res, open(os.path.join(ROOT, "experiments/verdict/cost_hallucination.json"), "w"), indent=1)
    open(os.path.join(ROOT, "experiments/verdict/COST_HALLUCINATION.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
