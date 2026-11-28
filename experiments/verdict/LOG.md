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
- **[S0]** Server không có `git` toàn cục; repo private nên không clone từ GitHub được.
  - Chuyển code bằng `git bundle` qua SFTP. SFTP của server chỉ nhận đường dẫn tương đối với home; helper `srv.py` (scratchpad) tự đổi.
  - Đang chạy: tạo env `verdict` (`~/projects/verdict_x/setup_env.sh`, log `setup_env.log`), upload dữ liệu vào `~/projects/verdict_x/payload/` (191 file, khoảng 3,5 GB, khoảng 2 MB/s).
- **[D2]** Split cố định ở `configs/datasets/streetview_splits.yaml` (chia theo đoạn liên tiếp). Thống kê: `python scripts/verdict_data_stats.py` → `experiments/verdict/data_stats.json`.
  - train: 34 clip, 99,9 phút, 109 quy định trong phạm vi, 52 vùng, 44 P.102;
  - val: 8 clip, 24,1 phút, 41 quy định, 23 vùng, 15 P.102;
  - test: 19 clip, 57,2 phút, 87 quy định, 55 vùng, 23 P.102.
  - Lưu ý: P.127 có 7 vùng ở train, 0 ở val, 1 ở test, nên không chấm riêng P.127 được.
  - Còn lại của D2: kiểm trùng phố giữa các tập (chưa làm).
- **[D1]** Xong. `scripts/streetview_apply_corrections.py`: 9 áp, 5 giữ nhãn người, 1 bác bỏ, 6 không đổi. Quyết định ở `inventory/corrections_decisions.json`; 3 câu hỏi cho Nhân ở `inventory/questions_for_human.md`. Script chạy lại vẫn cho cùng kết quả.
