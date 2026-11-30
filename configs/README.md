# configs/

Mọi cấu hình của pipeline và thí nghiệm. **Không ghi cứng đường dẫn trong code**: code đọc đường dẫn từ `paths.yaml` (hoặc biến môi trường `VERDICT_ROOT`), đọc tham số từ các file YAML ở đây.

| File | Nội dung | Ai sửa |
| --- | --- | --- |
| `paths.yaml` | Thư mục gốc dữ liệu, kết quả, checkpoint, ontology build | Mỗi người sửa cho máy mình (không commit giá trị máy cá nhân, dùng `VERDICT_ROOT`) |
| `pipeline.yaml` | Tham số mặc định từng stage của pipeline M1 | B |
| `experiments/smoke_roadbuddy.yaml` | Chạy thử pipeline trên RoadBuddy: `imgsz 1920` (frame 2592×1944), `ego_s` hằng tốc, fps 0.6 | B |
| `annotation_type_map.yaml` | Loại quy định của Verdict Zone Annotator (`no_parking`, `speed_limit`…) → mã QCVN (tool gán nhãn cũ) | A |
| `env/requirements-train.txt` | Môi trường `verdict-train` (ultralytics, VietOCR, depth, temporal, clingo) | B |
| `env/requirements-mllm.txt` | Môi trường `verdict-mllm` (vLLM, transformers, peft); tách riêng vì vLLM ghim phiên bản torch | B |
| `env/requirements-dev.txt` | Chạy test và build ontology trên laptop, không cần GPU | Cả hai |

Quy ước:

- Mỗi run ghi lại bản config thực dùng vào `results/<exp>/<run>/config.yaml`.
- Đổi tham số thì sửa YAML, không sửa code.
- Sau khi cài môi trường trên server, xuất `requirements.lock` (`pip freeze`) và commit vào `configs/env/`.
