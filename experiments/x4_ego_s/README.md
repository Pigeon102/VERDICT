# X4 — toạ độ dọc đường s(t) từ RGB

**Câu hỏi.** Không có GPS, ước lượng s(t) từ video đơn mắt có đủ tốt để (1) đặt đúng thứ tự biển và sự kiện, (2) sai số khoảng cách tương đối nhỏ so với độ dài zone?

| Mục | Nội dung |
| --- | --- |
| Phương pháp | `constant_speed` (baseline), `vo_depth` (VO đơn mắt + depth metric, scale theo chiều cao camera), `ground_plane` |
| Dữ liệu | Đoạn D7 mà A đo khoảng cách giữa các mốc trên bản đồ (`data/04_geometry/map_segments.json`) |
| Metric | Độ đúng thứ tự cặp mốc; sai số tương đối \|Δŝ − Δs\| / Δs; σ có phủ sai số thật không (calibration) |
| Xong khi | Thứ tự đúng ≥ 95% cặp; sai số tương đối trung vị ≤ 15% |
| Người | B; A đo mốc trên bản đồ |

Không đầu tư sâu (đã thống nhất): zone chỉ cần thứ tự + khoảng cách thô; sai số s ảnh hưởng như nhau lên gold và dự đoán vì cả hai dùng cùng bộ ước lượng.

```bash
python experiments/x4_ego_s/run.py --method constant_speed
```
