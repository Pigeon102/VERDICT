# utils/ — tiện ích chung

| File | Việc |
| --- | --- |
| `config.py` | `REPO_ROOT`, `load_yaml`, `deep_merge`, `project_paths()` (đọc `configs/paths.yaml`, biến `VERDICT_ROOT` ghi đè), `pipeline_config(experiment_yaml)` (pipeline.yaml + override của thí nghiệm) |
| `cache.py` | Khoá cache theo stage: `sha256(tên stage + version + config + fingerprint input)`; marker `.done-<key>` trong thư mục output |
| `rundir.py` | `start_run(experiment, config)`: tạo `results/<exp>/<run>/` kèm `config.yaml` và `commit.txt` (hash git, thêm `-dirty` nếu có thay đổi chưa commit) |
| `jsonl.py` | `write_jsonl`, `read_jsonl(path, cls)`, `write_ego_csv`, `read_ego_csv` |

## Vì sao cần cache theo stage

Đổi prompt MLLM chỉ làm đổi config khối `mllm` → chỉ stage `mllm` và các stage sau chạy lại; detector, OCR, ego_s dùng lại kết quả cũ. Fingerprint dùng `path:size:mtime` thay vì hash nội dung để không phải đọc lại video lớn.

**Import:** `schemas`. **Dùng bởi:** `pipeline`, `eval`, mọi script. **Test:** `tests/test_utils.py`.
