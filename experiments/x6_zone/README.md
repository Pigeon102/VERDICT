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

Gold sinh từ Verdict Zone Annotator: `python scripts/import_annotations.py <export.json…> --name d9 --x6-gold`, rồi chép `gold.jsonl` vào `data/07_test/d9_gold_zone/`. TODO trước tuần 9: `run.py` đang ghép dự đoán với gold theo id; cần ghép theo clip + mã biển + frame bắt đầu gần nhất.

Chạy D9 **một lần** cho mỗi hệ, sau khi đã đóng băng mọi tham số trên D8 dev.
