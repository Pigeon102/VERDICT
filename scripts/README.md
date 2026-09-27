# scripts/

Script tiện ích cho repo và server. Không chứa logic thí nghiệm (logic nằm ở `src/verdict/`, điều phối ở `experiments/`).

| Script | Việc | Chạy ở |
| --- | --- | --- |
| `gen_codegraph.py` | Sinh [docs/codegraph.generated.md](../docs/codegraph.generated.md) + `docs/codegraph.json`: đồ thị luồng dữ liệu (từ `pipeline/stages.py`), phụ thuộc subpackage và module (đọc import bằng `ast`), bảng module, thí nghiệm → module. `--check` báo lỗi nếu file đã commit bị cũ | Laptop (`make codegraph`) |
| `setup_env.sh` | Tạo môi trường `dev` (venv + test), `train` hoặc `mllm` (conda), tải checkpoint E1 từ Release | Laptop / server |
| `server_selftest.sh` | Kiểm server tuần 1: GPU, torch+CUDA+numpy, unit test, checkpoint, suy luận detector, train bị kill rồi resume, sync. In bảng PASS/FAIL (`logs/selftest_summary.txt`) | Server GPU (`make selftest`) |
| `download_public_data.py` | Tải HF 82 lớp (D1), RoadBuddy train + public test vào `data/00_raw/`, giải nén, sinh `data.yaml` và `manifest.json` | Server (`make data`) |
| `prepare_roadbuddy.py` | RoadBuddy → thư mục clip: video gốc (`--videos-root`, tuỳ chọn `--scope-manifest`) thành `data/01_videos/rbv_<split>_<video>/video.mp4`, hoặc frame bản HF thành `rb_<split>_<clip>/frames/`; kèm `meta.json` (không chép câu hỏi) và file index | Server (`make roadbuddy [RB_VIDEOS=...]`) |
| `mllm_smoke.sh` | Lần lượt `vllm serve` từng model, chạy `experiments/x3_mllm/smoke.py`, tắt server, rồi so sánh các model | Server, env `verdict-mllm` |
| `import_annotations.py` | Đọc `verdict_dataset.json` của Verdict Zone Annotator → `data/05_silver_zone/annotations/<batch>/`: `zones.jsonl` chuẩn hoá (mã QCVN, clip id, frame), `facts.lp` hợp lệ với clingo, `report.md` lỗi từng bản ghi, và `gold.jsonl` cho X6 (`--x6-gold`, s từ `ego_s.csv`) | Laptop (Người A) |
| `build_annotator.py` | Sinh tool gán nhãn `tools/annotator/verdict_annotator.html` từ `template.html` + ontology; `--check` cho CI; `--artifact` xuất phần thân trang để publish | Laptop (`make annotator`) |
| `asp_mutation_check.py` | Kiểm thử đột biến cho `asp/zone.lp` và `asp/priority.lp`: mỗi rule bị làm hỏng phải làm ít nhất một test ASP thất bại | Laptop (`make asp-mutation`, cần clingo) |
| `ontology_report.py` | Sinh [docs/ontology_report.md](../docs/ontology_report.md) từ `ontology/`, `ontology/unmapped.yaml` và `asp/tests/` (chạy luôn các tình huống ASP nếu có clingo); `--scope-manifest` thêm tần suất trên RoadBuddy | Laptop (`make ontology-report`) |
| `extract_refs.py` | Trích chữ QCVN 41:2024 từ PDF ra `docs/refs/QCVN_41_2024_BGTVT.txt` (sửa ký tự NUL, chuẩn hoá NFC) | Laptop (`make refs`) |
| `ontology_class_coverage.py` | Liệt kê lớp detector nào chưa được ánh xạ sang mã QCVN, entry nào chưa có lớp detector, entry nào chưa kiểm | Laptop (`make coverage`, Người A) |
| `run_resumable.sh` | Chạy job dài trong tmux, ghi log `logs/<name>.log`, tự chạy lại khi lỗi (tối đa `RETRIES` lần) | Server GPU |
| `sync_results.sh` | Sao `results/` và `checkpoints/` sang rclone remote hoặc rsync target (chỉ copy, không xoá); nên đặt cron mỗi giờ khi train | Server GPU |
| `scope_filter_roadbuddy.py` | Chạy `checkpoints/e1_yolo26m_best.pt` @ 4fps trên RoadBuddy (train/ + public_test/, tải riêng), giữ lại clip có biển nằm trong scope ontology hiện tại (`ontology/build/class_map.csv`). Ghi `results/scope_filter_roadbuddy/` (video_path + detection, KHÔNG copy câu hỏi từ train.json/public_test.json vì RoadBuddy license CC-BY-NC-4.0 cấm phát hành lại) | Laptop / server, cần GPU cho nhanh |

Script của server cũ (tải dataset, đổi YOLO↔COCO, metric E1, vẽ so sánh…) vẫn ở `traffic-sign-dath-backup/scripts/` và được mô tả trong [docs/04_huong_dan_repo.md](../docs/04_huong_dan_repo.md#2-script-có-sẵn). Script nào còn dùng cho M1 thì chuyển dần sang đây và bỏ đường dẫn ghi cứng.

Hai bài học từ server cũ đã đưa vào đây: job phải tự chạy tiếp sau khi container bị reset (`run_resumable.sh`), và kết quả phải được sao ra ngoài liên tục (`sync_results.sh`), vì server có thể hết hạn bất cứ lúc nào.
