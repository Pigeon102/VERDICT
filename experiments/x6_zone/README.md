# X6 — zone đầu cuối, baseline và ablation

**Câu hỏi.** Toàn bộ VERDICT cho zone đúng tới đâu trên tập gold D9, và mỗi thành phần (trục s, fact + ASP, validator) đóng góp bao nhiêu?

| Hệ | Mô tả |
| --- | --- |
| Z0 | Zone = khoảng các frame nhìn thấy biển |
| Z1 | Zone = từ biển đến giao lộ kế tiếp (luật cứng, không MLLM) |
| VERDICT | I4 + validator + ASP |
| A | Frame-anchored thay vì s-anchored |
| C | MLLM phán thẳng zone, không qua fact + ASP |
| G | Bỏ validator + ASP, tin lựa chọn của MLLM |
| E | Luôn quyết định (không abstain) |

| Mục | Nội dung |
| --- | --- |
| Dữ liệu | D9 gold zone (~120 quy định, `data/07_test/d9_gold_zone/`), đóng băng sau ontology v1.0; chỉ đọc qua `verdict.eval` |
| Metric | ZoneIoU (tách lõi chắc chắn và dải bất định), độ đúng sự kiện kết thúc, risk–coverage + AURC, tỉ lệ abstain theo lý do |
| Người | B chạy; A giữ D9 và xác nhận lý do kết thúc |

```bash
python experiments/x6_zone/run.py --predictions results/x3_mllm/<run>/zones.jsonl --system VERDICT
```

Gold sinh từ tool gán nhãn: `python scripts/import_annotations.py <export.json…> --name d9 --x6-gold`, rồi chép `gold.jsonl` vào `data/07_test/d9_gold_zone/`. Dự đoán lấy từ `results/work/*/zones.jsonl` (stage `reason` ghi một dòng cho mọi ứng viên, kể cả ứng viên abstain). Ghép và chỉ số: `verdict.eval.zone_match` — cùng clip, cùng mã biển, khoảng cách điểm bắt đầu ≤ `match_gate_m` (20 m), ghép tối ưu; chi tiết ở [docs/reports/05_x6_ghep_gold.md](../../docs/reports/05_x6_ghep_gold.md). Kết quả: `metrics.json` + `per_gold.jsonl` (một dòng mỗi gold / dự đoán thừa).

Chạy D9 **một lần** cho mỗi hệ, sau khi đã đóng băng mọi tham số trên D8 dev.
