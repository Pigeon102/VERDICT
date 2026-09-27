# ontology/ (package) — nạp và biên dịch ontology QCVN

Code đọc dữ liệu ở thư mục gốc [`ontology/`](../../../ontology/README.md) (do Người A soạn) và sinh các file trong `ontology/build/` mà phần còn lại của pipeline dùng. Người B **không sửa tay** file build; muốn đổi thì sửa entry YAML rồi build lại.

| File | Việc |
| --- | --- |
| `loader.py` | `load_ontology(root)` → `Ontology`; kiểm mỗi entry theo `schema.yaml` (field bắt buộc, enum group/deontic/supplement field/value type/read_by, tên file = mã biển, `supplements_allowed` trỏ tới entry có thật). Tra cứu: `main_codes`, `ends_at`, `supplements_allowed`, `class_map`, `event_types`, `unverified` |
| `compiler.py` | `build(ontology_dir, out_dir)` và CLI `python -m verdict.ontology.compiler` (hay `make onto-build`) |
| `query.py` | `subgraph(onto, codes)`: phần ontology gửi vào gói bằng chứng I4 (chỉ các mã top-k của detector + biển phụ cho phép) |

## File sinh ra (`ontology/build/`)

| File | Dùng bởi |
| --- | --- |
| `class_map.csv` | Lớp detector → mã QCVN (`events.collect`, `scene.graph`) |
| `output_schema.json` | JSON schema của Regulatory IR, enum lấy từ ontology; dùng cho guided decoding (`mllm.client`) |
| `evidence_packet.schema.json` | Schema gói bằng chứng (kiểm `packet.builder`) |
| `facts.lp` | Fact ASP `ends_at/2`, `supp_allowed/2`, `modifies/2`, `code_group/2` (`reasoning.asp_runner`) |

Compiler in cảnh báo cho mọi entry còn `verified: false`: chưa đối chiếu với văn bản QCVN 41:2024, không được dùng để báo cáo kết quả cuối.

**Import:** PyYAML. **Dùng bởi:** `packet`, `validator`, `reasoning`, `pipeline`. **Người:** A. **Test:** `tests/test_ontology.py`.
