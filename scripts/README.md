# scripts/

Script tiện ích cho repo và server. Không chứa logic thí nghiệm (logic nằm ở `src/verdict/`, điều phối ở `experiments/`).

| Script | Việc | Chạy ở |
| --- | --- | --- |
| `gen_codegraph.py` | Sinh [docs/codegraph.generated.md](../docs/codegraph.generated.md) + `docs/codegraph.json`: đồ thị luồng dữ liệu (từ `pipeline/stages.py`), phụ thuộc subpackage và module (đọc import bằng `ast`), bảng module, thí nghiệm → module. `--check` báo lỗi nếu file đã commit bị cũ | Laptop (`make codegraph`) |
| `setup_env.sh` | Tạo môi trường `dev` (venv + test), `train` hoặc `mllm` (conda), tải checkpoint E1 từ Release | Laptop / server |
| `run_resumable.sh` | Chạy job dài trong tmux, ghi log `logs/<name>.log`, tự chạy lại khi lỗi (tối đa `RETRIES` lần) | Server GPU |
| `sync_results.sh` | Sao `results/` và `checkpoints/` sang rclone remote hoặc rsync target (chỉ copy, không xoá); nên đặt cron mỗi giờ khi train | Server GPU |
| `scope_filter_roadbuddy.py` | Chạy `checkpoints/e1_yolo26m_best.pt` @ 4fps trên RoadBuddy (train/ + public_test/, tải riêng), giữ lại clip có biển nằm trong scope ontology hiện tại (`ontology/build/class_map.csv`). Ghi `results/scope_filter_roadbuddy/` (video_path + detection, KHÔNG copy câu hỏi từ train.json/public_test.json vì RoadBuddy license CC-BY-NC-4.0 cấm phát hành lại) | Laptop / server, cần GPU cho nhanh |

Script của server cũ (tải dataset, đổi YOLO↔COCO, metric E1, vẽ so sánh…) vẫn ở `traffic-sign-dath-backup/scripts/` và được mô tả trong [docs/04_huong_dan_repo.md](../docs/04_huong_dan_repo.md#2-script-có-sẵn). Script nào còn dùng cho M1 thì chuyển dần sang đây và bỏ đường dẫn ghi cứng.

Hai bài học từ server cũ đã đưa vào đây: job phải tự chạy tiếp sau khi container bị reset (`run_resumable.sh`), và kết quả phải được sao ra ngoài liên tục (`sync_results.sh`), vì server có thể hết hạn bất cứ lúc nào.
