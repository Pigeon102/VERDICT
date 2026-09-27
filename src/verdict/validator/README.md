# validator/ — kiểm Regulatory IR

`validate(ir, packet, onto)` → `ValidationResult` (danh sách `Issue`, `ok` khi không có lỗi mức error). Validator chỉ loại IR mà ASP không dùng được; nó **không** quyết định zone.

| Mã lỗi | Điều kiện | Mức |
| --- | --- | --- |
| `unknown_sign` | `semantic.sign` không phải biển chính trong ontology | error |
| `supplement_not_allowed` | IR dựa vào biển phụ mà biển chính không cho phép | error |
| `unknown_event` | `termination.event` không có trong timeline và không phải `open`/`unknown` | error |
| `event_type_mismatch` | `termination.type` khác kiểu của sự kiện được chọn | error |
| `end_type_not_allowed` | Kiểu sự kiện không thuộc `ends_at(sign)` (ASP cũng kiểm lại) | error |
| `unknown_evidence` | Id trong `evidence` không có trong gói | warning |

IR bị lỗi được ghi vào `validation.jsonl` và tính là abstain (lý do = mã lỗi) khi đo risk–coverage; không sửa IR tự động.

**Import:** `schemas`, `ontology`. **Dùng bởi:** `pipeline`. **Người:** A (luật) + B (code). **Test:** `tests/test_validator.py`.
