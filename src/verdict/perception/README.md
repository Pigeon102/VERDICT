# perception/ — nhận biết biển báo (X1, X2)

| File | Việc | Input → Output | Trạng thái |
| --- | --- | --- | --- |
| `frames.py` | Đọc frame của clip dù là video (`video.mp4`, D7) hay thư mục ảnh (`frames/`, RoadBuddy 7 frame/clip); đọc kiểu stream, chỉ lấy frame cần | clip → `(frame, ảnh)` | Xong, có test |
| `detect_track.py` | YOLO26-M (E1) + ByteTrack, gọi từng frame với `persist=True`; gộp lớp theo track (top-k, conf trung bình); `relink` nối các track cùng lớp bị tracker tách (bắt buộc với frame thưa của RoadBuddy) | clip → `tracks.jsonl`, `source.json` | Đã chạy thật trên CPU với 4 clip RoadBuddy; `relink` có test |
| `supp_candidates.py` | Khi detector chưa có lớp biển phụ (trước X1b): đề xuất vùng ngay dưới mỗi biển chính, giữ nếu trông như biển phụ (tấm sáng, ít màu, có nét chữ tối; ngưỡng sáng tương đối để chạy được ban đêm) | `tracks.jsonl` → `supp_candidates.jsonl` | Xong, có test; đã bắt được 2 biển phụ thật ban đêm |
| `prelabel.py` | Xuất pre-label dạng YOLO (`images/`, `labels/`, `classes.txt`, `summary.csv`) cho Người A sửa trong CVAT / Label Studio / Roboflow (giao diện I3) | track + ứng viên → `results/prelabel/<tên>/` | Xong, có test |
| `crop_select.py` | Chọn k crop tốt nhất mỗi track: diện tích × conf × độ nét (phương sai Laplacian, numpy); `collect_crops` đọc frame kiểu stream và ghi JPEG | track + frame → `crops/`, `crops.jsonl` | Xong, có test |
| `grouping.py` | Ghép biển phụ với biển chính phía trên: chồng ngang ≥ 0.5, khoảng hở dọc < 0.5 × chiều cao biển chính, đúng ở ≥ 50% frame chung | `tracks.jsonl` → `sign_groups.jsonl` | Xong, có test |
| `ocr.py` | Otsu + chiếu ngang để tách dòng (numpy); VietOCR nhận dạng từng dòng (lazy import); bỏ phiếu qua top-k crop | `crops/` → `ocr.jsonl` | Tách dòng có test; VietOCR cần môi trường train |
| `ocr_grammar.py` | Chuẩn hoá chữ biển phụ theo ngữ pháp từng loại: S.508 giờ, S.501/S.502 khoảng cách, tải trọng, chữ tự do; không khớp → `{"status": "unknown"}` | dòng chữ → giá trị có kiểu | Xong, có test |

## Quyết định thiết kế

- OCR chạy trên **crop biển phụ** đã detect, không chạy trên cả frame (đã thống nhất: VietOCR là đủ).
- Không đoán khi đọc không chắc: `unknown` được đưa nguyên vào gói bằng chứng để MLLM và ASP thấy sự bất định.
- Tham số nằm trong `configs/pipeline.yaml` (khối `detect_track`, `supp_candidates`, `crop_select`, `grouping`, `prelabel`, `ocr`).
- Frame RoadBuddy là 2592×1944: ở `imgsz=640` biển bị thu quá nhỏ (3 box so với 11 box ở 1920 trên 16 frame thử). Config smoke RoadBuddy dùng `imgsz: 1920`; X1 cần kiểm lại cho D7.

**Import:** `schemas`, numpy (+ ultralytics, vietocr, PIL trong hàm). **Dùng bởi:** `scene`, `pipeline`. **Người:** B. **Test:** `tests/test_perception.py`.
