# pipeline/ — registry stage và CLI

| File | Việc |
| --- | --- |
| `stages.py` | `STAGES`: danh sách `Stage(name, version, module, inputs, outputs, config, owner, experiment, status)` theo đúng thứ tự chạy. **Nguồn duy nhất** của luồng dữ liệu: `scripts/gen_codegraph.py` đọc nó để vẽ đồ thị data-flow |
| `execute.py` | `EXECUTORS`: mỗi stage một hàm đọc/ghi file trong `results/work/<clip_id>/`; `Context` giữ clip, config, đường dẫn, ontology; lỗi thiếu input / dependency báo bằng `StageError` có hướng dẫn |
| `run.py` | CLI `verdict-run` (hay `python -m verdict.pipeline.run`): chạy một clip (`--clip`) hoặc cả thư mục (`--clips-dir --glob`), chọn stage bằng `--preset` / `--until` / `--only` / `--with`, bỏ qua stage có khoá cache không đổi (`--force` để chạy lại), `--dry-run` chỉ in kế hoạch. Chế độ lô: clip lỗi được ghi vào `results/work/failures.json`, các clip khác vẫn chạy |

## Preset

| Preset | Stage | Dùng khi |
| --- | --- | --- |
| `perception` | detect_track → supp_candidates → crop_select → grouping | Chỉ cần track, crop, nhóm biển |
| `prelabel` | `perception` + prelabel | Tạo pre-label cho Người A (D2) |
| `packets` | `perception` + ego_s → events → scene_graph → packet | Tạo gói bằng chứng cho smoke test MLLM |
| `full` | mọi stage không optional (tới `reason`) | Chạy đầu cuối; cần server MLLM và clingo |

Stage optional (`prelabel`, `ocr`) chỉ chạy khi thêm bằng `--with` hoặc có trong preset.

```bash
verdict-run --clip data/01_videos/rb_train_xxx --preset packets --experiment configs/experiments/smoke_roadbuddy.yaml
verdict-run --clips-dir data/01_videos --glob "rb_train_*" --preset prelabel --prelabel-dir results/prelabel/roadbuddy_v1
verdict-run --clip data/01_videos/rb_train_xxx --preset full --model Qwen/Qwen2.5-VL-7B-Instruct --dry-run
```

## Thêm hoặc sửa một stage

1. Viết code trong subpackage tương ứng, dùng record trong `schemas/`.
2. Thêm/sửa dòng trong `STAGES` (input, output, khối config trong `configs/pipeline.yaml`, owner, thí nghiệm).
3. Đổi định dạng output → tăng `version` để cache cũ bị bỏ.
4. Chạy `make codegraph` và commit `docs/codegraph.generated.md` + `docs/codegraph.json`.

**Import:** mọi tầng. **Người:** B. **Test:** `tests/test_pipeline.py`.
