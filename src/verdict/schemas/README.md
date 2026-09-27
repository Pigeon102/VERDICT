# schemas/ — hợp đồng dữ liệu

Tầng thấp nhất: chỉ dùng thư viện chuẩn, không import gì khác trong `verdict`. Mọi stage giao tiếp với nhau qua các record ở đây, nên mỗi stage có thể phát triển, test và cache riêng.

| File | Nội dung | File trung gian tương ứng |
| --- | --- | --- |
| `io.py` | `BBox`, `Detection`, `Track`, `SignGroup`, `OcrResult`, `EgoState`, `Event`; `to_dict` / `from_dict` | `tracks.jsonl`, `sign_groups.jsonl`, `ocr.jsonl`, `ego_s.csv`, `events.jsonl` |
| `packet.py` | `SceneObservationGraph` (node + cạnh có id), `EvidencePacket`, `VARIANTS` I0–I4-oracle | `scene_graph.json`, `packets/<variant>.jsonl` |
| `ir.py` | `RegulatoryIR` (đầu ra MLLM), `IRFormatError`; `termination.event` bắt buộc | `ir_raw.jsonl`, `ir.jsonl` |

## Quy tắc

- Thêm field mới luôn có giá trị mặc định; `from_dict` bỏ qua key lạ → file cũ vẫn đọc được.
- Đổi nghĩa một field = đổi `version` của stage ghi ra field đó (`pipeline/stages.py`).
- Id node (`S17`, `SUB18`, `E3`) là id bằng chứng mà IR trích dẫn; không đổi cách đặt id khi chưa sửa `validator` và `reasoning.facts`.

**Dùng bởi:** mọi subpackage. **Test:** `tests/test_schemas.py`.
