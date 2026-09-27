# pipeline/ — registry stage và CLI

| File | Việc |
| --- | --- |
| `stages.py` | `STAGES`: danh sách `Stage(name, version, module, inputs, outputs, config, owner, experiment, status)` theo đúng thứ tự chạy. **Nguồn duy nhất** của luồng dữ liệu: `scripts/gen_codegraph.py` đọc nó để vẽ đồ thị data-flow |
| `run.py` | `python -m verdict.pipeline.run --clip <video> [--experiment <yaml>] [--until <stage>] [--only ...]` (hoặc lệnh `verdict-run`): nạp config, tính khoá cache từng stage, in kế hoạch chạy. Hook thực thi từng stage được nối vào khi stage chuyển sang `ready` |

## Thêm hoặc sửa một stage

1. Viết code trong subpackage tương ứng, dùng record trong `schemas/`.
2. Thêm/sửa dòng trong `STAGES` (input, output, khối config trong `configs/pipeline.yaml`, owner, thí nghiệm).
3. Đổi định dạng output → tăng `version` để cache cũ bị bỏ.
4. Chạy `make codegraph` và commit `docs/codegraph.generated.md` + `docs/codegraph.json`.

**Import:** mọi tầng. **Người:** B. **Test:** `tests/test_pipeline.py`.
