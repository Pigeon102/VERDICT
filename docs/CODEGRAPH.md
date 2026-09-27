# Code graph — bản đồ code của VERDICT

Tài liệu này có hai phần bổ sung nhau:

- **File này (viết tay)**: *vì sao* code được chia như vậy, các khối kiến trúc nằm ở đâu, muốn đổi một việc thì sửa file nào, A và B chạm nhau ở đâu.
- **[codegraph.generated.md](codegraph.generated.md) (sinh tự động)**: *cái gì import cái gì* và *file nào chảy vào stage nào*, lấy thẳng từ code bằng `make codegraph`. Bản máy đọc: [codegraph.json](codegraph.json). `tests/test_codegraph.py` bắt lỗi khi bản sinh ra bị cũ, nên đồ thị luôn khớp code.

## 1. Từ kiến trúc tới code

Kiến trúc M1 đã chốt ([VERDICT_architecture_M1.md](VERDICT_architecture_M1.md)) ánh xạ 1–1 sang các subpackage:

```mermaid
flowchart LR
  subgraph A["Người A (dữ liệu + ontology)"]
    ONT["ontology/entries/*.yaml<br/>schema.yaml"]
    ASP["asp/zone.lp<br/>asp/tests/cases"]
    DATA["data/ D1–D9"]
  end
  subgraph P["src/verdict (Người B)"]
    PER["perception<br/>detect_track · crop_select<br/>grouping · ocr · ocr_grammar"]
    GEO["geometry<br/>ego_s · sign_position"]
    EVT["events<br/>collect · intersection"]
    SCN["scene.graph"]
    PKT["packet.builder<br/>I0–I4 / oracle"]
    LLM["mllm<br/>prompts · client · parse"]
    VAL["validator"]
    RSN["reasoning<br/>facts · asp_runner"]
    OC["ontology (package)<br/>loader · compiler · query"]
    EV["eval.metrics"]
  end
  VIDEO[/"video RGB"/] --> PER & GEO
  PER --> EVT
  GEO --> EVT
  PER --> SCN
  EVT --> SCN
  SCN --> PKT --> LLM --> VAL --> RSN --> ZONE[/"Regulatory Zone + trace / abstain"/]
  ONT --> OC
  OC -- "class_map.csv" --> EVT
  OC -- "subgraph QCVN" --> PKT
  OC -- "output_schema.json" --> LLM
  OC -- "ends_at, supp_allowed" --> VAL
  OC -- "facts.lp" --> RSN
  ASP --> RSN
  DATA --> EV
  ZONE --> EV
```

| Khối kiến trúc | Code | Thí nghiệm | Output |
| --- | --- | --- | --- |
| Regulatory perception | `perception/` | X1, X2 | `tracks.jsonl`, `crops/`, `sign_groups.jsonl`, `ocr.jsonl` |
| Ego road state s ± σ | `geometry/` | X4 | `ego_s.csv` |
| Termination events | `events/` | X5 | `events.jsonl` |
| Scene Observation Graph | `scene/` | X3 | `scene_graph.json` |
| Evidence packet | `packet/` | X3 | `packets/<variant>.jsonl` |
| MLLM parser → Regulatory IR | `mllm/` | X3 | `ir_raw.jsonl` |
| Ontology validator | `validator/` | X3 | `ir.jsonl`, `validation.jsonl` |
| ASP zone reasoning | `reasoning/` + `asp/` | X6 | `zones.jsonl` |
| QCVN ontology | `ontology/` (dữ liệu) + `src/verdict/ontology/` (compiler) | X3, X6 | `ontology/build/*` |

## 2. Các tầng

```text
5  pipeline, eval                      điều phối, đo
4  mllm, validator, reasoning          suy luận
3  scene, packet                       biểu diễn bằng chứng
2  perception, geometry, events        xử lý video
1  utils, ontology                     tiện ích, tri thức
0  schemas                             hợp đồng dữ liệu (chỉ stdlib)
```

Import chỉ đi xuống hoặc sang cùng tầng, không tạo vòng (`tests/test_layering.py` kiểm). Nhờ vậy:

- `schemas/` là điểm hẹn duy nhất: hai stage không import nhau mà chỉ cùng đọc/ghi record trong `schemas/`. Đổi detector không đụng tới MLLM.
- Tầng 4 không biết video: MLLM, validator và ASP chạy được trên graph dựng từ nhãn đúng, và đó chính là biến thể **I4-oracle**.
- Thư viện nặng (ultralytics, vietocr, vllm, clingo) chỉ import trong hàm, nên cả package import được và test được trên laptop không GPU.

## 3. Muốn đổi việc X thì sửa ở đâu

| Việc | Sửa | Kiểm lại |
| --- | --- | --- |
| Thêm một biển vào ontology | `ontology/entries/<code>.yaml` (A) → `make onto-build` | `tests/test_ontology.py` |
| Đổi khi nào một zone kết thúc | `ends_at` trong entry (A); rule trong `asp/zone.lp` (A) + thêm case vào `asp/tests/cases/` | `tests/test_asp_zone.py` |
| Đổi ngữ pháp đọc biển phụ | `perception/ocr_grammar.py` + `value.grammar` của entry | `tests/test_perception.py` |
| Đổi luật ghép biển chính–phụ | `perception/grouping.py`, tham số ở `configs/pipeline.yaml → grouping` | `tests/test_perception.py` |
| Thêm khối thông tin vào gói MLLM | `packet/builder.py` (thêm mức hoặc field), `schemas/packet.py`, `mllm/prompts.py`, schema gói trong `ontology/compiler.py` | `tests/test_scene_packet.py`, `tests/test_mllm.py` |
| Đổi prompt | `mllm/prompts.py` (cache: chỉ stage `mllm` trở đi chạy lại) | `tests/test_mllm.py` |
| Thêm field vào Regulatory IR | `schemas/ir.py`, `ontology/compiler.py → output_schema`, `validator/validate.py`, `reasoning/facts.py` nếu ASP cần | `tests/test_schemas.py`, `tests/test_validator.py`, `tests/test_reasoning.py` |
| Thêm lý do abstain | `asp/zone.lp` + case test; ghi nghĩa vào `reasoning/README.md` | `tests/test_asp_zone.py` |
| Thêm stage mới | Code trong subpackage, dòng mới trong `pipeline/stages.py`, khối config trong `configs/pipeline.yaml` → `make codegraph` | `tests/test_pipeline.py`, `tests/test_codegraph.py` |
| Thêm metric | `eval/metrics.py`, gọi trong `experiments/<x>/run.py` | `tests/test_eval.py` |

## 4. Chỗ A và B chạm nhau

Bốn giao diện trong [kế hoạch M1](VERDICT_ke_hoach_M1.md) nằm ở các file cụ thể sau:

| Giao diện | Chiều | File | Quy tắc |
| --- | --- | --- | --- |
| I1 — Ontology build | A → B | `ontology/build/{class_map.csv, output_schema.json, evidence_packet.schema.json, facts.lp}` (sinh bởi `src/verdict/ontology/compiler.py`) | B không sửa tay file build; gắn tag `onto-v0.x` |
| I2 — Dataset manifest | A → B | `data/**/manifest.json` theo `data/manifest.template.json` | B không sửa nhãn |
| I3 — Pre-label | B → A | Output của `perception` / `events` / `packet` cho clip train/dev | Chỉ train/dev, người sửa trước khi thành nhãn |
| I4 — Gold test | A → B | `data/07_test/d9_gold_zone/`, chỉ đọc trong `experiments/x6_zone/run.py` qua `verdict.eval` | Không tune trên D9 |

Ngoài ra `asp/zone.lp` do A viết rule, B gọi qua `reasoning/asp_runner.py`; `validator/validate.py` do B viết code nhưng luật kiểm lấy từ ontology của A.

## 5. Trạng thái stage (27/09/2026)

Cột `status` trong `pipeline/stages.py` (hiển thị trong đồ thị luồng dữ liệu của bản sinh tự động):

- **ready**: chạy được và có unit test (`supp_candidates`, `crop_select`, `grouping`, `prelabel`, `scene_graph`, `packet`, `validate`, `reason`).
- **ready-gpu**: chạy được nhưng cần GPU, model hoặc server; kiểm bằng chạy thật (`detect_track` đã chạy với checkpoint E1 trên 4 clip RoadBuddy; `ocr` cần VietOCR; `mllm` cần vLLM).
- **partial**: chỉ có baseline (`ego_s` hằng tốc; `events` có biển kết thúc + `video_end`, chưa có model giao lộ).

Cập nhật `status` khi một stage chạy thật được trên clip, rồi `make codegraph`. Việc có thể làm ngay với các stage này: [06_viec_lam_ngay.md](06_viec_lam_ngay.md).
