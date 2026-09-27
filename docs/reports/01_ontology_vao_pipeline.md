# Báo cáo việc 1 — Đưa ontology mới vào gói bằng chứng, prompt và validator

Ngày 27/09/2026. Trạng thái: **xong, 106/106 test pass** (môi trường có clingo + OpenCV); trên laptop không có hai thư viện này: 86 pass, 3 skip.

## 1. Mục tiêu

Ontology v0.2 có thêm kiểu hiệu lực (`extent.kind`), tham số theo lớp detector, và các sự kiện mới (`minor_access`, `designated_stop_area`). Trước việc này, pipeline chưa dùng tới chúng: gói bằng chứng I4 chỉ có `norm`, `ends_at` và danh sách biển phụ; prompt không nói gì về luật; validator không bắt được các lỗi theo Điều 26. Cần xong trước khi Người B chạy smoke test MLLM (tuần 2), để kết quả phản ánh đúng thiết kế.

## 2. Lập luận thiết kế

1. **Không phá ablation X3.** Các biến thể chỉ khác nhau đúng một khối thông tin. Vì vậy:
   - Phần luật QCVN trong prompt (`ONTOLOGY_RULES`) **chỉ thêm khi gói có ontology** (I4, I4-oracle). I0–I3 giữ nguyên system prompt cũ. Có test kiểm điều này.
   - Tham số đọc từ lớp detector (ví dụ `speed_kmh: 50`) là **thông tin perception**, nên xuất hiện từ I2 (cùng lúc với `codes`), không phải từ I4.
2. **Một nguồn mô tả duy nhất.** Mô tả tiếng Việt của từng `extent.kind` và từng loại sự kiện nằm trong `ontology/schema.yaml` (schema lên v0.3). Prompt I4 và báo cáo ontology cùng đọc từ đó, nên không thể lệch nhau.
3. **Lỗi hay cảnh báo.** Lỗi (`error`, IR bị loại) chỉ dành cho IR mà ASP không thể dùng đúng. Cảnh báo (`warning`) dành cho dấu hiệu MLLM bịa thông tin, hoặc bất đồng với perception mà có thể do perception sai. Ví dụ: IR có điều kiện giờ nhưng không thấy biển S.508. Có thể MLLM bịa, nhưng cũng có thể detector bỏ sót biển phụ, nên không đủ căn cứ để loại.
4. **Không phán xét cái không biết.** Kiểm tra dựa trên biển phụ chỉ chạy khi gói có thông tin định kiểu (I2+) *và* mọi biển phụ đều có mã đã biết. Nếu có biển phụ chưa đọc được mã (`supplement_candidate`), chính nó có thể là S.508 hoặc S.502 đang thiếu, nên bỏ qua kiểm tra.
5. **Top-k detector quyết định phần ontology đưa vào I4.** Đây là giới hạn đã biết của thiết kế: nếu mã đúng không nằm trong top-k, timeline I4 có thể đã bị lọc mất sự kiện kết thúc đúng. Validator cảnh báo `sign_not_in_candidates` khi MLLM chọn mã ngoài top-k, để đo được tần suất của trường hợp này.

## 3. Lỗi tìm được khi đọc lại code (đã sửa)

| Lỗi | Hậu quả | Sửa |
| --- | --- | --- |
| Biển phụ chưa đọc được mã (`supplement_candidate`, từ heuristic) bị coi là "không được phép" | IR trích dẫn đúng biển phụ đó bị loại oan (`supplement_not_allowed`) | Chỉ kiểm biển phụ có mã S.5xx đã biết |
| Hai lớp detector cùng một mã (ví dụ "Speed limit 50" và "Speed limit 60" đều là P.127) | Top-k bị lặp mã, xác suất bị chia nhỏ | `scene.graph.merge_codes` cộng điểm theo mã |
| Tham số tốc độ mất ở bước dựng graph (graph chỉ giữ mã, bỏ tên lớp) | MLLM không biết giới hạn tốc độ bao nhiêu | Node biển lưu `detector_class` và `params` |

## 4. Thay đổi

| File | Thay đổi |
| --- | --- |
| `ontology/schema.yaml` | v0.3: `description` cho mỗi `extent_kinds` và `event_types` |
| `src/verdict/ontology/loader.py` | `extent_rule(code)`, `event_description(type)` |
| `src/verdict/ontology/query.py` | `sign_view`: `extent {kind, rule, ends_at, ends_at_other}`, `family`, kiểu giá trị của biển phụ; `event_glossary` |
| `src/verdict/scene/graph.py` | `merge_codes`; node biển có `detector_class`, `params` (tham số `class_params` mới, tuỳ chọn) |
| `src/verdict/packet/builder.py` | I2+: `main.params`; I4: `ontology = {signs, event_types}` |
| `src/verdict/mllm/prompts.py` | `ONTOLOGY_RULES` + `system_prompt(p)` (chỉ I4) |
| `src/verdict/ontology/compiler.py` | `output_schema`: `semantic.param` |
| `src/verdict/validator/validate.py` | Viết lại: 7 mã lỗi, 6 mã cảnh báo (bảng dưới) |
| `src/verdict/pipeline/execute.py`, `stages.py` | Truyền `params` vào graph; tăng version `scene_graph`, `packet` lên 0.2 để cache cũ bị bỏ |
| `scripts/ontology_report.py` | Đọc mô tả kiểu hiệu lực từ schema thay vì bảng riêng |

Validator sau khi sửa:

| Mã | Mức | Khi nào | Căn cứ |
| --- | --- | --- | --- |
| `unknown_sign` | lỗi | Mã không có trong ontology | — |
| `sign_has_no_zone` | lỗi | IR lấy biển kết thúc / mốc (DP.13x, R.421) làm quy định | B.33–B.35, D.18 |
| `supplement_not_allowed` | lỗi | Trích biển phụ có mã đã biết mà biển chính không cho phép | Điều 41, Phụ lục F |
| `unknown_event` | lỗi | `termination.event` không có trong timeline | — |
| `event_type_mismatch` | lỗi | `termination.type` khác loại của sự kiện đã chọn | — |
| `end_type_not_allowed` | lỗi | Loại sự kiện không thuộc `ends_at`; thông báo ghi rõ Điều 26.3 (biển `road_entry`) hoặc 26.9 (`minor_access`) | Điều 26 |
| `length_not_allowed` | lỗi | Chọn kết thúc theo độ dài S.501 cho biển không nhận S.501 | Điều 26.5, F.1 (dùng ở việc 3) |
| `unknown_evidence` | cảnh báo | Id bằng chứng không có trong gói | — |
| `sign_not_in_candidates` | cảnh báo | Mã IR ngoài top-k của detector | — |
| `param_mismatch` | cảnh báo | `semantic.param` khác tham số của lớp detector | — |
| `condition_without_s508` | cảnh báo | Có điều kiện giờ nhưng không có S.508 | Điều 23 |
| `offset_without_s502` | cảnh báo | `start.offset_m > 0` nhưng không có S.502 | Điều 26.1 |
| `length_without_s501` | cảnh báo | Kết thúc theo độ dài nhưng không thấy S.501 | F.1 |

## 5. Kiểm chứng

- `tests/test_ontology_in_pipeline.py` (mới, 9 test):
  - gộp mã;
  - tham số chỉ xuất hiện từ I2;
  - I4 có luật hiệu lực và bảng mô tả sự kiện;
  - luật ontology không lọt vào prompt I1–I3;
  - biển kết thúc không phải quy định;
  - thông báo Điều 26.3 / 26.9;
  - lỗi `supplement_candidate` đã sửa;
  - cảnh báo bịa điều kiện hoặc offset;
  - `param_mismatch` và `length_not_allowed`.
- Chạy lại preset `packets` trên clip RoadBuddy thật `rb_train_5ebbcca5…` (biển "Speed limit 50"). Gói I4 có `codes: [{P.127, 0.697}]`, `params: {speed_kmh: 50}`, và `extent.rule` trích Điều 26.8.

## 6. Giới hạn còn lại

- Chưa kiểm `scope.vehicle` so với S.505a: nhiều biển tự mang loại xe (P.103a cấm ô tô), nên muốn kiểm thì cần biết loại xe gắn với biển, chưa có trong ontology.
- Prompt dặn "chọn sự kiện hợp lệ gặp đầu tiên, bỏ qua sự kiện conf thấp" nhưng không nêu ngưỡng. Ngưỡng thật nằm ở ASP (`reasoning.event_conf_min = 0.7`), và ASP vẫn kiểm lại.
- Chữ trong prompt chưa được thử với MLLM thật. Smoke test ở tuần 2 sẽ cho biết model có làm theo không.

## 7. Cách review

1. Đọc `ONTOLOGY_RULES` trong `src/verdict/mllm/prompts.py`: câu chữ có đúng luật và đủ rõ cho model không.
2. Xem bảng validator ở mục 4: mức lỗi hay cảnh báo của từng mã có hợp lý không.
3. Chạy `python -m pytest -q tests/test_ontology_in_pipeline.py`.
