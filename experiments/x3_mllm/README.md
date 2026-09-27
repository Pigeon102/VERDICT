# X3 — gói bằng chứng → MLLM → Regulatory IR (bước cốt lõi)

**Câu hỏi.** Khi đưa bằng chứng đã có cấu trúc (crop, OCR, timeline trục s, subgraph QCVN) vào MLLM, việc rút quy định và chọn sự kiện kết thúc tốt hơn bao nhiêu so với đưa frame thô (I0) hoặc mức thông tin của MapDR (I2)?

| Mục | Nội dung |
| --- | --- |
| Biến thể | I0, I1, I2, I3, I4, I4-oracle (định nghĩa: [packet/README](../../src/verdict/packet/README.md)) |
| Model | Ứng viên trong `x3_mllm.yaml` (open-weight 2–8B, chạy vLLM trên 3090); chọn ở tuần 2 theo I4 trên 30 episode dev |
| Dữ liệu | D8 dev (`data/05_silver_zone/d8_episodes/dev/`), mỗi episode một `scene_graph.json` + nhãn `gold.json`; few-shot lấy từ D8 train |
| Luồng | `packet.builder` → `mllm.prompts` → `mllm.client` (guided JSON ở I4) → `mllm.parse` → `validator` → `reasoning` |
| Metric | `rule_prf` (cách khớp của MapDR), độ đúng sự kiện kết thúc, tỉ lệ IR hỏng / bị validator loại, ECE, risk–coverage (`mllm.confidence`) |
| Xong khi | I4 > I2 rõ rệt trên độ đúng sự kiện kết thúc; I4-oracle cho biết trần khi perception đúng |
| Người | B |

```bash
python experiments/x3_mllm/run.py --variant I4 --model Qwen2.5-VL-3B-Instruct --run-name i4_q3b
```

## Smoke test chọn model (tuần 2)

Trước khi có D8, kiểm model có đọc được gói bằng chứng và trả IR hợp lệ không:

```bash
make packets                                                  # gói I2/I4 từ RoadBuddy (env verdict-train)
scripts/mllm_smoke.sh Qwen/Qwen2.5-VL-3B-Instruct Qwen/Qwen2.5-VL-7B-Instruct   # env verdict-mllm
```

`smoke.py` ghi `results/x3_mllm/smoke_<model>/` (`predictions.jsonl`, `metrics.json`, `report.md` có ảnh crop cạnh câu trả lời); `compare_smoke.py` gộp mọi model vào `results/x3_mllm/smoke_comparison.md`. Metric: JSON hợp lệ, IR đúng schema, qua validator, sign trùng top-1 detector (proxy), latency, bộ nhớ weight. `--synthetic` dùng 3 cảnh dựng sẵn không ảnh để thử server khi chưa có dữ liệu.

Gợi ý khi phân tích: khoảng cách I4-oracle − I4 là lỗi do perception; I4 − I2 là đóng góp của biểu diễn theo trục s + ontology (novelty chính so với MapDR).
