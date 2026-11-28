# Nhật ký thực nghiệm VERDICT

Mỗi dòng ghi một việc đã làm thật: ngày, id việc trong [PLAN.md](PLAN.md), lệnh hoặc script đã chạy, kết quả và nơi lưu, việc tiếp theo. Không ghi dự định như thể đã làm.

## 28/11/2026

- **[plan]** Đọc goal.md và bản nháp paper; viết PLAN.md. Hiện trạng trước khi bắt đầu:
  - nhãn lượt 4 đã đủ 61 clip (commit f59a189): 130 vùng, 193 biển không có vùng, 103 biển cần người xem, 21 đề xuất sửa nhãn chưa áp;
  - perception đang có: detector E1 (`checkpoints/e1_yolo26m_best.pt`), track offline (`scripts/streetview_tracks_vs_labels.py`), sự kiện nút giao từ segmentation (`scripts/sv_junctions.py`; 58% trong ±3 s trên toàn bộ dữ liệu);
  - baseline không dùng VLM: `scripts/sv_bench.py` (Z0 / Z1 / B0, số trên bộ nhãn cũ).
- **[S0]** Kiểm tra server 59.153.246.115:234:
  - 2×RTX 5090 32 GB, đang rảnh; ổ còn 168 GB; RAM 62 GB; miniforge;
  - các env có sẵn của người khác (edr*, recsys) không được động vào; sẽ tạo env riêng `verdict`;
  - model trên HF đều có: Qwen/Qwen3.5-4B, Qwen/Qwen3.5-9B, Qwen/Qwen3.8-27B (FP8, unsloth NVFP4, bnb-4bit), tất cả là image-text-to-text.
  - Mật khẩu đọc từ `.env` (đã thêm `.env` vào `.gitignore`, trước đó file này chưa bị ignore).
