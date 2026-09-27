# eval/ — metric

| File | Metric | Thí nghiệm |
| --- | --- | --- |
| `detection.py` | Gọi lại `traffic-sign-dath-backup/scripts/compute_metrics.py` (mAP50, mAP50:95, P/R/F1 tại ngưỡng F1 tốt nhất, recall biển nhỏ, latency) để số mới so được với E1/E2 | X1 |
| `zone_match.py` | Ghép dự đoán với gold (cùng clip, cùng mã, khoảng cách điểm bắt đầu ≤ ngưỡng, ghép tối ưu) và chấm: coverage, ZoneIoU (trên phần quyết định và đầu cuối), độ đúng loại kết thúc, precision/recall quy định, risk–coverage | X6 |
| `metrics.py` | `cer` (OCR) | X2 |
| | `rule_prf`: precision/recall/F1 quy định, khớp theo (sign, end type, condition) như cách đo của MapDR | X3 |
| | `event_recall`: sự kiện đúng kiểu trong cửa sổ ±`window_m` trên trục s | X5 |
| | `zone_iou`: IoU 1-D trên trục s, đầu mở kéo tới cuối clip | X6 |
| | `risk_coverage`, `aurc`: lỗi trên phần đã quyết định khi tăng ngưỡng tin cậy | X3, X6 |

Quy tắc: tập gold D9 chỉ được đọc qua module này (giao diện I4 giữa A và B); không tune tham số trên D9. Kết quả ghi vào `results/<exp>/<run>/metrics.json` kèm `config.yaml` và `commit.txt`.

**Import:** `utils`. **Dùng bởi:** `experiments/`. **Người:** B. **Test:** `tests/test_eval.py`.
