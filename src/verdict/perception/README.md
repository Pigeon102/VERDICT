# perception/ — nhận biết biển báo (X1, X2)

| File | Việc | Input → Output | Trạng thái |
| --- | --- | --- | --- |
| `detect_track.py` | YOLO26-M (E1) + ByteTrack qua `ultralytics.track`; gộp lớp theo track (top-k, conf trung bình) | `video.mp4` → `tracks.jsonl` | Có code, cần GPU, chưa test trên clip thật |
| `crop_select.py` | Chọn k crop tốt nhất mỗi track: diện tích × conf × độ nét (phương sai Laplacian, numpy) | track + frame → `crops/` | Xong, có test |
| `grouping.py` | Ghép biển phụ với biển chính phía trên: chồng ngang ≥ 0.5, khoảng hở dọc < 0.5 × chiều cao biển chính, đúng ở ≥ 50% frame chung | `tracks.jsonl` → `sign_groups.jsonl` | Xong, có test |
| `ocr.py` | Otsu + chiếu ngang để tách dòng (numpy); VietOCR nhận dạng từng dòng (lazy import); bỏ phiếu qua top-k crop | `crops/` → `ocr.jsonl` | Tách dòng có test; VietOCR cần môi trường train |
| `ocr_grammar.py` | Chuẩn hoá chữ biển phụ theo ngữ pháp từng loại: S.508 giờ, S.501/S.502 khoảng cách, tải trọng, chữ tự do; không khớp → `{"status": "unknown"}` | dòng chữ → giá trị có kiểu | Xong, có test |

## Quyết định thiết kế

- OCR chạy trên **crop biển phụ** đã detect, không chạy trên cả frame (đã thống nhất: VietOCR là đủ).
- Không đoán khi đọc không chắc: `unknown` được đưa nguyên vào gói bằng chứng để MLLM và ASP thấy sự bất định.
- Tham số nằm trong `configs/pipeline.yaml` (khối `detect_track`, `crop_select`, `grouping`, `ocr`).

**Import:** `schemas`, numpy (+ ultralytics, vietocr, PIL trong hàm). **Dùng bởi:** `scene`, `pipeline`. **Người:** B. **Test:** `tests/test_perception.py`.
