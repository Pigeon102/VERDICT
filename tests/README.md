# tests/

Unit test chạy trên laptop, không cần GPU, không cần dữ liệu thật: `make test` hoặc `python -m pytest -q`. Chạy `make check` (test + kiểm codegraph) trước mỗi commit.

| File | Kiểm |
| --- | --- |
| `conftest.py` | Fixture: ontology thật (`ontology/`), một clip tổng hợp (biển P.123a ở s=100 m + biển phụ S.508, giao lộ 180 m, DP.135 250 m, video_end 400 m) và Scene Observation Graph của nó |
| `test_schemas.py` | Dataclass, round-trip JSON, `termination.event` bắt buộc |
| `test_utils.py` | Gộp config, `VERDICT_ROOT`, khoá cache, JSONL/CSV, `start_run` |
| `test_ontology.py` | Nạp entry, build 4 artefact, subgraph; bắt lỗi entry sai (kiểu hiệu lực, `ends_at` trái Điều 26.3/26.9, biển hết cấm không khớp hai chiều, `verified` thiếu trích dẫn); mọi lớp detector có mục hoặc lý do |
| `test_perception.py` | Độ nét crop, ghép biển chính–phụ, tách dòng OCR, ngữ pháp biển phụ |
| `test_geometry_events.py` | s(t) hằng tốc, s của biển, sự kiện từ track + cùng họ, chọn đỉnh giao lộ |
| `test_scene_packet.py` | Node/cạnh của graph, nội dung từng biến thể I0–I4 |
| `test_mllm.py` | Prompt không lộ đường dẫn, parse chịu code fence, độ tin cậy theo mẫu |
| `test_validator.py` | Từng mã lỗi của validator |
| `test_reasoning.py` | Sinh fact ASP, `open`/`video_end`/`unknown`, đọc kết quả clingo |
| `test_asp_zone.py` | Tình huống `asp/tests/cases/` (rule `zone.lp` + `priority.lp`), `asp/tests/legal/` (cùng ontology thật) và một test end-to-end packet → IR → ASP; **skip nếu chưa cài clingo** |
| `test_ontology_report.py` | Script báo cáo ontology chạy được và có đủ các mục |
| `test_eval.py` | CER, event recall, rule F1, ZoneIoU, risk–coverage |
| `test_pipeline.py` | Mọi stage import được, input của stage đều có stage trước sinh ra, khối config tồn tại |
| `test_layering.py` | Không import ngược tầng; subpackage nào cũng có README |
| `test_codegraph.py` | `docs/codegraph.*` khớp code (nếu hỏng: `make codegraph`) |
| `test_perception_io.py` | Điểm "giống biển phụ", ứng viên biển phụ, nối track frame thưa, helper pre-label, tìm nguồn clip |
| `test_execute.py` | Chạy thật executor trên clip tổng hợp 7 frame: ứng viên biển phụ → crop → nhóm → pre-label → gói I4 → cache → validator → ASP; **skip nếu chưa có OpenCV** |
| `test_import_annotations.py` | Importer nhãn của Verdict Zone Annotator: đổi mã, tìm clip, frame, báo lỗi, gold X6 theo `ego_s.csv`, `facts.lp` parse được bằng clingo |
| `test_annotator.py` | Tool gán nhãn: file build khớp ontology; test JS `tests/annotator/core.test.mjs` (Node); file xuất bởi `VACore` import được vào pipeline (JS ↔ Python) |
| `test_annotator_ui.py` | Thao tác giao diện tool trong Chrome/Edge headless (khoá điểm kết thúc cho `road_entry`, danh sách lý do, không cho chọn biển mốc, form sai không được thêm); skip nếu không có trình duyệt |
| `test_mllm_server.py` | Client MLLM và `smoke.py --synthetic` với server OpenAI giả lập (không cần GPU) |

Code cần GPU hoặc model (detector, VietOCR, vLLM) không có unit test; nó được kiểm bằng chạy thật trong `experiments/`.
