# experiments/

Mỗi thí nghiệm X1–X6 của M1 có một thư mục gồm `README.md` (câu hỏi, dữ liệu, metric, điều kiện xong, trạng thái) và `run.py` (script chạy). Script chỉ **điều phối**: đọc config trong `configs/experiments/`, gọi code trong `src/verdict/`, ghi kết quả. Logic không nằm trong script, để test được và dùng lại được trong pipeline.

| Thư mục | Câu hỏi | Config | Dữ liệu | Tuần | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [x1_detector/](x1_detector/README.md) | Detector biển chính (mã QCVN) và biển phụ có đủ tốt trên dashcam VN không? | `x1_detector.yaml` | D1, D2 | 3–5 | Script train có; chờ D2 |
| [x2_ocr/](x2_ocr/README.md) | Đọc biển phụ (crop → tách dòng → VietOCR → ngữ pháp) sai bao nhiêu ký tự? | `x2_ocr.yaml` | D3 | 4–5 | Chờ D3 |
| [x3_mllm/](x3_mllm/README.md) | **Cốt lõi**: gói bằng chứng nào giúp MLLM rút quy định và chọn sự kiện kết thúc đúng? Ablation I0–I4 + oracle | `x3_mllm.yaml` | D8 | 5–8 | Code dựng gói xong; chờ chọn model + D8 |
| [x4_ego_s/](x4_ego_s/README.md) | Ước lượng s(t) từ RGB có đủ để đặt đúng thứ tự biển/sự kiện không? | `x4_ego_s.yaml` | D7 + đo bản đồ | 5–6 | Baseline hằng tốc |
| [x5_events/](x5_events/README.md) | Có tìm đủ giao lộ và biển kết thúc trên trục s không? | `x5_events.yaml` | D6 | 5–7 | Chọn đỉnh xong; chờ D6 |
| [x6_zone/](x6_zone/README.md) | Zone cuối cùng đúng tới đâu, so với baseline và ablation A/C/G/E? | `x6_zone.yaml` | D9 (gold) | 9–10 | Rule ASP + metric xong |

## Chạy

```bash
python experiments/x3_mllm/run.py --config configs/experiments/x3_mllm.yaml --run-name i4_qwen3b
```

Mỗi run tạo `results/<exp>/<run>/` gồm `config.yaml` (config thực dùng), `commit.txt` (hash git) và `metrics.json` (`verdict.utils.rundir.start_run`). Run dài trên server GPU chạy qua `scripts/run_resumable.sh` để tự chạy tiếp khi bị ngắt.

## Quy tắc

- Không tune trên D9. D9 chỉ đọc trong X6, qua `verdict.eval`, sau khi đóng băng tham số.
- Kết quả đưa vào báo cáo phải có run tương ứng trong `results/` (đồng bộ lên kho lưu trữ bằng `scripts/sync_results.sh`) và dòng ghi trong [docs/02_nhat_ky_thi_nghiem.md](../docs/02_nhat_ky_thi_nghiem.md).
- Thí nghiệm E1, E2 (trước M1) nằm ở `traffic-sign-dath-backup/results/`; X1 khởi tạo từ checkpoint E1.
