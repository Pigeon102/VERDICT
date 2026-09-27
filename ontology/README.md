# ontology/

Tri thức luật tĩnh từ **QCVN 41:2024**, viết bằng YAML. Đây là nguồn chuẩn duy nhất cho: bảng ánh xạ lớp detector, schema đầu vào/đầu ra của MLLM, fact cho ASP, và danh sách lựa chọn khi gán nhãn. Thiết kế đầy đủ: [docs/05_thiet_ke_ontology.md](../docs/05_thiet_ke_ontology.md). Người phụ trách: **Người A**.

```text
ontology/
├── schema.yaml        # Định nghĩa các trường và enum hợp lệ (6 tầng)
├── entries/           # Mỗi mã biển một file YAML, có trích dẫn điều khoản
└── build/             # Sinh tự động bằng `make onto-build`, KHÔNG sửa tay, không commit
```

## Build

```bash
make onto-build
# hoặc: python -m verdict.ontology.compiler --ontology ontology --out ontology/build
```

Sinh ra trong `build/`:

| File | Ai dùng | Code đọc |
| --- | --- | --- |
| `class_map.csv` | Detector: lớp → mã QCVN | `verdict.perception`, `verdict.events` |
| `output_schema.json` | Schema Regulatory IR cho MLLM (guided JSON) | `verdict.mllm` |
| `evidence_packet.schema.json` | Schema gói bằng chứng | `verdict.packet` |
| `facts.lp` | Fact ASP: `ends_at/2`, `supp_allowed/2`, `modifies/2`, `code_group/2` | `asp/*.lp` qua `verdict.reasoning` |

## Quy tắc

- Mỗi mục **phải** có trường `source` trỏ tới điều khoản cụ thể và `verified: true` trước khi merge vào nhánh chính. Các mục mẫu hiện có đang để `verified: false`.
- Không viết luật kết thúc zone theo trí nhớ.
- Phiên bản gắn tag git: `onto-v0.1` (tuần 2), `onto-v0.5` (tuần 4), `onto-v1.0` (tuần 8, đóng băng trước khi gán gold).
- Thêm hoặc sửa mục thì chạy `make test`: test kiểm tra mọi mục hợp lệ theo `schema.yaml` và build chạy được.
