# X5 — sự kiện kết thúc zone

**Câu hỏi.** Có tìm đủ các sự kiện có thể kết thúc một quy định (giao lộ, biển hết cấm, biển cùng họ) trên trục s không? Chỉ giao lộ cần model; biển kết thúc lấy từ detector X1.

| Mục | Nội dung |
| --- | --- |
| Baseline | Bộ phân loại theo frame (đặc trưng DINOv2-small @ 5 fps) + chọn đỉnh (`events.intersection.from_scores`) |
| Model | TemporalMaxer hoặc ActionFormer trên chuỗi đặc trưng (`x5_events.yaml`) |
| Dữ liệu | D6 (~300 sự kiện, `data/02_temporal_seed/d6_events/`, mỗi clip `events.json`: `[{"type", "frame"}]`) |
| Metric | `event_recall` trong cửa sổ ±1 s (quy ra mét qua s(t)); precision báo cáo phụ; ưu tiên recall vì MLLM + ASP lọc sau |
| Xong khi | Recall giao lộ ≥ 0.85 ở ngưỡng mặc định 0.3 |
| Người | B; A gán D6 |

```bash
python experiments/x5_events/run.py --scores results/x5_events/<run>/scores/
```

Trạng thái: chọn đỉnh + metric xong; trích đặc trưng (`events.features`) và model thời gian là TODO tuần 5–7.
