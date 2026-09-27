# ontology/

Tri thức luật tĩnh từ **QCVN 41:2024/BGTVT**, viết bằng YAML. Đây là nguồn chuẩn duy nhất cho: bảng ánh xạ lớp detector, schema đầu vào/đầu ra của MLLM, fact cho ASP, danh sách lựa chọn khi gán nhãn, và [báo cáo ontology](../docs/ontology_report.md). Thiết kế: [docs/05_thiet_ke_ontology.md](../docs/05_thiet_ke_ontology.md). Văn bản gốc: [docs/refs/](../docs/refs/README.md). Người phụ trách: **Người A**.

```text
ontology/
├── schema.yaml        # Trường và enum hợp lệ (6 tầng), kiểu hiệu lực extent.kind, từ vựng sự kiện
├── entries/           # Mỗi mã biển một file YAML, có trích dẫn điều khoản + trang + câu trích
├── unmapped.yaml      # Lớp detector chưa có mục, kèm lý do (cần tra mã / ngoài phạm vi M1 / không phải biển)
└── build/             # Sinh tự động bằng `make onto-build`, KHÔNG sửa tay, không commit
```

## Trạng thái (27/09/2026)

37 mục (31 biển chính, 6 biển phụ), phủ 39/82 lớp detector. Mọi mục là **bản nháp có trích dẫn** soạn từ văn bản gốc, `verified: false`, chờ Người A đối chiếu. Số liệu mới nhất và danh sách câu hỏi mở: `make ontology-report` → [docs/ontology_report.md](../docs/ontology_report.md).

## Quy trình đối chiếu một mục (Người A)

1. Mở PDF (`make refs` nếu chưa có) tới trang ghi trong `source.pages`; so `source.quote` với văn bản.
2. Kiểm `extent.kind` và `extent.ends_at` với điều khoản trích dẫn (Điều 26 cho biển cấm).
3. Nếu `class_mapping: draft`: xem ảnh mẫu của lớp detector, xác nhận lớp đó đúng là biển này; xoá dòng `class_mapping`.
4. Trả lời từng `review_notes` bằng cách sửa mục, rồi xoá ghi chú đã xong.
5. Đổi `verified: true`, chạy `make test` (loader từ chối `verified: true` nếu `source` không có điều khoản và trang) và `make ontology-report`.

## Build

```bash
make onto-build
# hoặc: python -m verdict.ontology.compiler --ontology ontology --out ontology/build
```

| File | Ai dùng | Code đọc |
| --- | --- | --- |
| `class_map.csv` | Detector: lớp → mã QCVN | `verdict.perception`, `verdict.events` |
| `output_schema.json` | Schema Regulatory IR cho MLLM (guided JSON); enum sự kiện kết thúc bỏ `minor_access` | `verdict.mllm` |
| `evidence_packet.schema.json` | Schema gói bằng chứng | `verdict.packet` |
| `facts.lp` | Fact ASP: `ends_at/2`, `extent_kind/2`, `terminates/2`, `family/2`, `supp_allowed/2`, `modifies/2`, `code_group/2` | `asp/*.lp` qua `verdict.reasoning` |

## Loader kiểm gì

- Trường bắt buộc và enum theo `schema.yaml`; tên file trùng mã.
- `extent.kind` hợp lệ; `road_entry` / `marker` không được có `ends_at` (Điều 26.3); các kiểu khác phải có.
- Mọi phần tử `ends_at` là sự kiện trong `schema.yaml` hoặc mã có mục; `minor_access` không bao giờ được là điểm kết thúc (Điều 26.9).
- Biển kết thúc và biển bị kết thúc khai báo khớp hai chiều (`DP.134.terminates` có `P.127` ⇔ `P.127.ends_at` có `DP.134`).
- `params_by_class` chỉ dùng lớp có trong `detector_classes`; `observability` thuộc 3 mức.
- `verified: true` cần `source` có cấu trúc (`doc`, `clauses`, `pages`, `quote`).
- Test: mọi lớp trong 82 lớp detector hoặc có mục, hoặc có lý do trong `unmapped.yaml`.

## Quy tắc

- Không viết luật kết thúc zone theo trí nhớ; mọi `ends_at` phải chỉ được điều khoản.
- Sửa `ends_at` mà trái luật thì test ở [`asp/tests/legal/`](../asp/tests/legal/README.md) hỏng.
- Phiên bản gắn tag git: `onto-v0.1` (tuần 2), `onto-v0.5` (tuần 4), `onto-v1.0` (tuần 8, đóng băng trước khi gán gold).
