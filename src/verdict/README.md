# src/verdict/

Package Python của pipeline M1 (`pip install -e .` → `import verdict`). Mỗi subpackage ứng với một khối trong [kiến trúc M1](../../docs/VERDICT_architecture_M1.md) và có README riêng. Bản đồ phụ thuộc giữa các module: [docs/CODEGRAPH.md](../../docs/CODEGRAPH.md) (viết tay, giải thích) và [docs/codegraph.generated.md](../../docs/codegraph.generated.md) (sinh tự động bằng `make codegraph`).

## Luồng dữ liệu

```text
video.mp4
  └─ perception.detect_track ─ tracks.jsonl ─┬─ perception.crop_select ─ crops/
                                             ├─ perception.grouping ──── sign_groups.jsonl ─ perception.ocr ─ ocr.jsonl
  └─ geometry.ego_s ─────────── ego_s.csv ───┤
                                             └─ events.collect ──────── events.jsonl
scene.graph (tracks + groups + ocr + events + ego_s) ─ scene_graph.json
packet.builder (+ ontology/build) ──────────────────── packets/<variant>.jsonl
mllm (prompts → client → parse) ────────────────────── ir_raw.jsonl
validator.validate ─────────────────────────────────── ir.jsonl, validation.jsonl
reasoning (facts → clingo asp/zone.lp) ─────────────── zones.jsonl
eval.metrics ───────────────────────────────────────── results/<exp>/<run>/metrics.json
```

Danh sách stage chính thức (input, output, owner, thí nghiệm, trạng thái) nằm ở [`pipeline/stages.py`](pipeline/stages.py). Đó là nguồn duy nhất; README và codegraph đều đọc từ đó.

## Các tầng (layering)

Import chỉ được đi **xuống** hoặc sang subpackage cùng tầng (không tạo vòng), không bao giờ đi lên:

| Tầng | Subpackage | Được import |
| --- | --- | --- |
| 0 — hợp đồng dữ liệu | `schemas` | chỉ thư viện chuẩn |
| 1 — tiện ích | `utils`, `ontology` | tầng 0 |
| 2 — xử lý video | `perception`, `geometry`, `events` | tầng 0–1 |
| 3 — biểu diễn | `scene`, `packet` | tầng 0–2 |
| 4 — suy luận | `mllm`, `validator`, `reasoning` | tầng 0–3 |
| 5 — điều phối, đo | `pipeline`, `eval` | mọi tầng |

`tests/test_layering.py` kiểm quy tắc này bằng cách đọc import của từng file.

## Subpackage

| Thư mục | Việc | Thí nghiệm | Người |
| --- | --- | --- | --- |
| [schemas/](schemas/README.md) | Dataclass cho mọi file trung gian, gói bằng chứng, Regulatory IR | tất cả | A+B |
| [utils/](utils/README.md) | Đọc config, đường dẫn, cache theo stage, JSONL | tất cả | B |
| [ontology/](ontology/README.md) | Nạp + kiểm + biên dịch ontology QCVN ra `ontology/build/` | X3, X6 | A |
| [perception/](perception/README.md) | Detect + track, chọn crop, ghép biển chính–phụ, OCR | X1, X2 | B |
| [geometry/](geometry/README.md) | Vị trí dọc s(t) ± σ của xe từ RGB, vị trí biển trên s | X4 | B |
| [events/](events/README.md) | Sự kiện có thể kết thúc zone (giao lộ, biển hết cấm, video_end) | X5 | B |
| [scene/](scene/README.md) | Scene Observation Graph | X3 | B |
| [packet/](packet/README.md) | Gói bằng chứng I0–I4 / I4-oracle cho MLLM | X3 | B |
| [mllm/](mllm/README.md) | Prompt, gọi vLLM, parse IR, độ tin cậy | X3 | B |
| [validator/](validator/README.md) | Kiểm IR theo ontology và gói bằng chứng | X3 | A+B |
| [reasoning/](reasoning/README.md) | IR → fact ASP → clingo → zone / abstain | X6 | A+B |
| [eval/](eval/README.md) | Metric X1–X6 | tất cả | B |
| [pipeline/](pipeline/README.md) | Registry stage + CLI chạy pipeline | tất cả | B |

## Quy ước code

- Python ≥ 3.9 (laptop dev dùng 3.9.13): dùng `from __future__ import annotations`, `typing.List/Dict/Optional`.
- Thư viện nặng (ultralytics, vietocr, clingo, torch) **import trong hàm**, để test chạy trên laptop không GPU.
- Không ghi cứng đường dẫn; lấy từ `verdict.utils.config.project_paths()`.
- Mỗi stage đọc/ghi file theo `schemas/`; đổi định dạng output thì tăng `version` của stage trong `pipeline/stages.py`.
- Hàm mới có logic tất định (không cần model) phải có test trong `tests/`.
