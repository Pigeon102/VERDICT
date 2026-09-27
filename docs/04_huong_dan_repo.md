# Hướng dẫn repo `verdict-dath`

Repo GitHub (private): https://github.com/Pigeon102/verdict-dath. Checkpoint model không nằm trong git; tải ở Release [`checkpoints-v1`](https://github.com/Pigeon102/verdict-dath/releases/tag/checkpoints-v1).

## 1. Cấu trúc

```text
verdict-dath/
├── README.md                     # Tóm tắt kết quả E1/E2, link checkpoint
├── proposal.md, proposal dath.md # Proposal đề tài và kế hoạch dữ liệu ban đầu
├── *.pdf                         # Proposal và slide báo cáo nhóm (13/09/2026)
├── experiment_roadmap_1.md       # Roadmap thí nghiệm ban đầu (detector, temporal)
├── lane_and_traffic_light.md     # Định hướng cho lane và đèn giao thông
├── literature_review.md          # Related work, có ghi mức đã đọc từng bài
├── architecture                  # Bản nháp kiến trúc đầy đủ (gồm cả phần M2)
├── docs/                         # Tài liệu dự án (bắt đầu từ docs/README.md)
└── traffic-sign-dath-backup/     # Code, config, log, kết quả từ server GPU cũ
    ├── configs/                  # torch_constraints.txt, vn_bbox_data.yaml
    ├── scripts/                  # Script dữ liệu, train, eval, metric (bảng dưới)
    ├── detectors/                # D-FINE, RT-DETRv4, UFLDv2 (đã vá) + UPSTREAM.md + patches/
    ├── results/
    │   ├── E1_detector_bakeoff/  # README + metric, dự đoán, plot của 4 detector
    │   └── E2_merged_sign_tl/    # README + kết quả model gộp biển + đèn
    ├── logs/                     # Log train/eval
    └── temporal/                 # 150 contact sheet RoadBuddy cho tool gán nhãn
```

Tên thư mục `traffic-sign-dath-backup` là do đây là bản sao lưu từ server cũ. Code mới của M1 sẽ nằm ở `pipeline/`, `ontology/`, `asp/`, `eval/` ở thư mục gốc theo [kế hoạch](VERDICT_ke_hoach_M1.md).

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
gh release download checkpoints-v1 -R Pigeon102/verdict-dath
```

Detector dùng cho M1 là `e1_yolo26m_best.pt`. Danh sách đầy đủ: [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md#checkpoint-đã-lưu).

## 4. Môi trường

- **Server RTX 3090 (hiện tại)**: dùng torch bản chuẩn từ pytorch.org, hai môi trường conda riêng (`verdict-train`, `verdict-mllm`). Chi tiết trong [VERDICT_roadmap_nguoi_B.md](VERDICT_roadmap_nguoi_B.md).
- **Server cũ (MIG H100, container NVIDIA NGC)**: torch `2.4.0a0+…nv24.07` cần `numpy<2` và `opencv-python-headless<5`; mọi lệnh `pip install` phải kèm `-c configs/torch_constraints.txt`. RF-DETR, D-FINE, RT-DETRv4 chạy qua `scripts/patched_run.py`.
- Repo detector được vendor kèm bản vá; nguồn upstream, commit gốc và diff nằm trong `detectors/UPSTREAM.md` và `detectors/patches/`.

## 5. Quy ước

- Mỗi người làm trên nhánh riêng, merge qua pull request có người kia review.
- Không commit: dữ liệu, weight (`*.pt`, `*.pth`, `*.ckpt`), `kaggle.json`, file nén. Đã có trong `.gitignore`.
- Mỗi run thí nghiệm ghi `results/<exp>/<run>/{config.yaml, commit.txt, metrics.json}`.
- Ontology và dataset gắn tag phiên bản (`onto-v0.1`, `onto-v0.5`, `onto-v1.0`).
