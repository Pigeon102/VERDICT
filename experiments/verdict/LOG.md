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
- **[M1]** Xong. `src/verdict/eval/verdict_metrics.py`, 6 test; METRICS.md. Ghép cặp theo nhóm biển (P.130 và P.131a chung nhóm), độ chính xác mã báo riêng. Bootstrap theo clip; paired bootstrap.
- **[D3]** Xong phần luật và nhãn tự sinh; còn chờ người kiểm.
  - Ontology: thêm `action_includes` (P.130 bao hàm P.131a) vào `ontology/schema.yaml`; compiler sinh thêm fact `norm_action/2`, `action_includes/2`.
  - `asp/relations.lp`: các quan hệ chồng lấp / bổ sung / bác bỏ; P.102 và biển "không áp" không có vùng; "không chắc" thì abstain. Tầng quan hệ giữ phân tầng (test kiểm chỉ có một answer set). 9 ca test mới; 59 test ASP pass. `zone.lp` thêm điều kiện `not blocked(R)`; 49 test cũ vẫn pass.
  - `scripts/verdict_gold_relations.py` → `experiments/verdict/gold_relations.json`: 59 quan hệ, gồm 45 chồng lấp và 14 bổ sung, **0 bác bỏ**. Theo tập: train 19 / 11, val 11 / 1, test 15 / 2. Metric quan hệ trên test mỏng (chỉ 2 ca bổ sung) và không có ca bác bỏ để đo; paper phải ghi rõ.
  - Mẫu 16 cặp cho người kiểm: `experiments/verdict/relations_check.csv` (chưa ai kiểm).
  - Phát hiện: cả 60 mục ontology đều `verified: false` (chưa đối chiếu văn bản QCVN). Cần Nhân kiểm ít nhất P.102, P.127, P.130, P.131a trước khi viết claim C2.
- **[S0]** Xong.
  - Env `verdict` trên server: vLLM 0.34.0, torch 2.14 + cu130, clingo, ultralytics.
  - Code đồng bộ bằng `sync_code.sh` (bundle); server đang ở commit a267880.
  - `pytest` trên server: 212 pass, 5 skip.
  - Smoke vLLM Qwen3.5-4B trên 1 frame MOVI1569 f2440: trả lời đúng 2 đĩa cấm đỗ và biển xanh phân làn; nạp model 286 s (lần đầu), sinh 0,7 s. Lưu ý: script vLLM phải có khối `if __name__ == "__main__"` (engine dùng spawn).
  - Đang chạy nền: tải Qwen3.5-9B và Qwen3.8-27B-NVFP4 (`dl_models.log`), dataset detector star092304 (`dl_d1.log`), upload video (40/191 file).
