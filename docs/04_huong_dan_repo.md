# Hướng dẫn repo `VERDICT`

Repo GitHub (private): https://github.com/Pigeon102/VERDICT. Checkpoint model không nằm trong git; tải ở Release [`checkpoints-v1`](https://github.com/Pigeon102/VERDICT/releases/tag/checkpoints-v1).

## 1. Cấu trúc

```text
VERDICT/
├── README.md                     # Tóm tắt dự án, kết quả E1/E2, link checkpoint
├── pyproject.toml, Makefile      # Package `verdict` (src layout); lệnh test / onto-build / codegraph / check
├── configs/                      # Mọi config: paths, tham số pipeline, config từng thí nghiệm, môi trường
├── ontology/                     # Ontology QCVN 41:2024 (Người A): schema.yaml, entries/*.yaml, build/ (sinh ra)
├── asp/                          # Rule clingo: zone.lp, priority.lp, verdict.lp + tests/cases/
├── src/verdict/                  # Code pipeline M1, mỗi subpackage một khối kiến trúc (xem src/verdict/README.md)
│   ├── schemas/ utils/ ontology/
│   ├── perception/ geometry/ events/
│   ├── scene/ packet/
│   ├── mllm/ validator/ reasoning/
│   └── pipeline/ eval/
├── experiments/x1_detector … x6_zone/   # README + run.py cho từng thí nghiệm
├── scripts/                      # gen_codegraph.py, setup_env.sh, run_resumable.sh, sync_results.sh
├── tests/                        # Unit test chạy trên laptop (không GPU)
├── data/                         # Chỉ README + manifest template trong git; dữ liệu đặt tại chỗ, chia tầng 00–07
├── results/                      # Chỉ README trong git; results/<exp>/<run>/{config.yaml, commit.txt, metrics.json}
├── docs/                         # Tài liệu (bắt đầu từ docs/README.md), CODEGRAPH.md + codegraph.generated.md
├── proposal.md, proposal dath.md, *.pdf, literature_review.md, architecture, experiment_roadmap_1.md, lane_and_traffic_light.md
└── traffic-sign-dath-backup/     # Code, config, log, kết quả E1/E2 từ server GPU cũ (giữ nguyên, chỉ đọc)
```

Mỗi thư mục có `README.md` riêng. Quan hệ giữa các module (ai import ai, file nào chảy vào stage nào) xem ở [CODEGRAPH.md](CODEGRAPH.md) và bản sinh tự động [codegraph.generated.md](codegraph.generated.md).

### Bắt đầu nhanh trên laptop

```bash
python -m venv .venv && source .venv/Scripts/activate   # Windows Git Bash; Linux: .venv/bin/activate
pip install -e ".[dev]"                                   # pyyaml, numpy, pytest, clingo
make check                                                # test + kiểm codegraph (không có make: python -m pytest -q)
make onto-build                                           # sinh ontology/build/
python -m verdict.pipeline.run --clip data/01_videos/demo/video.mp4   # in kế hoạch chạy các stage
```

### `traffic-sign-dath-backup/`

```text
traffic-sign-dath-backup/
├── configs/                  # torch_constraints.txt, vn_bbox_data.yaml
├── scripts/                  # Script dữ liệu, train, eval, metric (bảng dưới)
├── detectors/                # D-FINE, RT-DETRv4, UFLDv2 (đã vá) + UPSTREAM.md + patches/
├── results/
│   ├── E1_detector_bakeoff/  # README + metric, dự đoán, plot của 4 detector
│   └── E2_merged_sign_tl/    # README + kết quả model gộp biển + đèn
├── logs/                     # Log train/eval
└── temporal/                 # 150 contact sheet RoadBuddy cho tool gán nhãn
```

Tên thư mục là do đây là bản sao lưu từ server cũ. Thư mục này giữ nguyên làm hồ sơ E1/E2; code mới của M1 nằm ở `src/verdict/`, `experiments/`, `scripts/`. `verdict.eval.detection` vẫn gọi `compute_metrics.py` ở đây để số X1 so được với E1.

## 2. Script có sẵn

Mọi script trong `traffic-sign-dath-backup/scripts/` viết cho server cũ và **ghi cứng đường dẫn `/home/jovyan/work/traffic-sign-dath`**. Trên server mới phải sửa hằng số `ROOT` ở đầu file; riêng `download_datasets.py` đọc biến môi trường `DATH_ROOT`.

| Script | Việc làm |
| --- | --- |
| `download_datasets.py` | Tải HF 82 lớp và RoadBuddy (train + public test) |
| `yolo_to_coco.py` | Đổi dataset YOLO sang COCO JSON cho D-FINE/RT-DETRv4/RF-DETR (id lớp 0-based) |
| `compute_metrics.py` | **Metric dùng chung**: mAP50, mAP50:95, P/R/F1 tại ngưỡng F1 tốt nhất, recall biển nhỏ, latency/FPS |
| `export_preds_yolo.py`, `export_preds_rfdetr.py` | Xuất dự đoán trên tập test ra COCO JSON + latency từng ảnh (batch 1) |
| `eval_dfine_family.sh`, `measure_latency_dfine_family.py` | Eval và đo latency cho D-FINE/RT-DETRv4 |
| `train_rfdetr.py`, `rfdetr_retry.sh`, `measure_vram_rfdetr.py` | Train và đo VRAM RF-DETR |
| `run_e1_queue.sh`, `run_rtv4_only.sh` | Hàng đợi chạy các model E1 |
| `early_stop_watcher.py` | Early stopping bên ngoài cho D-FINE/RT-DETRv4 (hai repo này không có sẵn) |
| `patched_run.py` | Chạy script qua bản vá lỗi đọc phiên bản torch của NVIDIA |
| `draw_box_comparison.py` | Ảnh so sánh box giữa các model cho báo cáo E1 |
| `build_merged_sign_tl_dataset.py` | Dựng dataset gộp biển VN + đèn giao thông BDD100K (E2) |
| `diag_traffic_light.py` | Chẩn đoán kích thước box đèn so với biển (E2) |
| `make_annotation_contactsheets.py` | Dựng contact sheet 7 frame từ clip RoadBuddy cho tool gán nhãn |
| `bootstrap_pod.sh` | Khôi phục tmux, credential Kaggle, PATH CUDA sau khi container bị reset (server cũ) |
| `observe.sh` | Bảng theo dõi tiến độ train trong tmux |

Ví dụ tính metric từ một file dự đoán:

```bash
python compute_metrics.py --gt instances_test.json --pred test_predictions.json \
    --out metrics.json --model-name YOLO26-M --times-json test_latency_sec.json
```

## 3. Tải checkpoint

```bash
gh release download checkpoints-v1 -R Pigeon102/VERDICT
```

Detector dùng cho M1 là `e1_yolo26m_best.pt`. Danh sách đầy đủ: [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md#checkpoint-đã-lưu).

## 4. Môi trường

- **Server RTX 3090 (hiện tại)**: dùng torch bản chuẩn từ pytorch.org, hai môi trường conda riêng (`verdict-train`, `verdict-mllm`). Chi tiết trong [VERDICT_roadmap_nguoi_B.md](VERDICT_roadmap_nguoi_B.md).
- **Server cũ (MIG H100, container NVIDIA NGC)**: torch `2.4.0a0+…nv24.07` cần `numpy<2` và `opencv-python-headless<5`; mọi lệnh `pip install` phải kèm `-c configs/torch_constraints.txt`. RF-DETR, D-FINE, RT-DETRv4 chạy qua `scripts/patched_run.py`.
- Repo detector được vendor kèm bản vá; nguồn upstream, commit gốc và diff nằm trong `detectors/UPSTREAM.md` và `detectors/patches/`.

## 5. CI

`.github/workflows/ci.yml` chạy mỗi khi push `main` hoặc mở PR, trên Python 3.9 và 3.11: unit test + ASP, biên dịch ontology, kiểm `docs/codegraph.*` và `docs/ontology_report.md` khớp code. Chạy cùng các bước đó trên máy: `make ci` (cần clingo + OpenCV: `pip install -e ".[dev]" opencv-python-headless`). Tình trạng hiện tại của Actions: [reports/02_ci.md](reports/02_ci.md).

Sửa code thì sinh lại `make codegraph`; sửa ontology thì sinh lại `make ontology-report`, rồi commit cả file sinh ra.

## 6. Quy ước

- Mỗi người làm trên nhánh riêng, merge qua pull request có người kia review.
- Không commit: dữ liệu, weight (`*.pt`, `*.pth`, `*.ckpt`), `kaggle.json`, file nén. Đã có trong `.gitignore`.
- Mỗi run thí nghiệm ghi `results/<exp>/<run>/{config.yaml, commit.txt, metrics.json}`.
- Ontology và dataset gắn tag phiên bản (`onto-v0.1`, `onto-v0.5`, `onto-v1.0`).
