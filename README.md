# VERDICT — Đồ án Tổng hợp (DATH 261, Nhóm 6)

Nhận diện biển báo giao thông Việt Nam từ video dashcam, làm nền cho bước suy
luận luật giao thông (Regulatory Zone → ASP). Repo này gom tài liệu đề tài, code
thí nghiệm, kết quả và log từ các lần chạy trên server GPU.

**Tài liệu đầy đủ** (tổng quan, thuật ngữ, nhật ký thí nghiệm, kiến trúc M1, kế hoạch,
dữ liệu, hướng dẫn repo): bắt đầu từ [docs/README.md](docs/README.md).

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| [`docs/`](docs/README.md) | Toàn bộ tài liệu; bản đồ code ở [`docs/CODEGRAPH.md`](docs/CODEGRAPH.md) |
| [`src/verdict/`](src/verdict/README.md) | Code pipeline M1 (perception → events → scene → packet → MLLM → validator → ASP) |
| [`ontology/`](ontology/README.md) | Ontology QCVN 41:2024 dạng YAML, biên dịch ra `ontology/build/` |
| [`asp/`](asp/README.md) | Rule clingo tính Regulatory Zone + test tình huống |
| [`configs/`](configs/README.md) | Đường dẫn, tham số pipeline, config thí nghiệm, môi trường |
| [`experiments/`](experiments/README.md) | X1–X6: README + script chạy cho từng thí nghiệm |
| [`scripts/`](scripts/README.md) | Sinh codegraph, cài môi trường, chạy job chịu ngắt, sao lưu kết quả |
| [`tests/`](tests/README.md) | Unit test chạy trên laptop (`make check`) |
| [`data/`](data/README.md), [`results/`](results/README.md) | Quy ước dữ liệu và kết quả (nội dung không nằm trong git) |
| `proposal.md`, `proposal dath.md`, `*.pdf`, `literature_review.md` | Proposal, báo cáo nhóm, related work |
| `traffic-sign-dath-backup/` | Code, config, log, kết quả E1/E2 từ server GPU cũ (mỗi thư mục kết quả có README riêng) |

Bắt đầu nhanh: `pip install -e ".[dev]"` rồi `make check` (xem [docs/04_huong_dan_repo.md](docs/04_huong_dan_repo.md)). Việc chạy được ngay với dữ liệu hiện có, từng lệnh cho từng người: [docs/06_viec_lam_ngay.md](docs/06_viec_lam_ngay.md).

## Kết quả

### E1 — So sánh detector (82 lớp biển báo VN, tập test)
Chi tiết: [`results/E1_detector_bakeoff/README.md`](traffic-sign-dath-backup/results/E1_detector_bakeoff/README.md)

| Model | mAP50 | mAP50:95 | Precision | Recall | F1 | Recall biển nhỏ | Latency |
|---|---|---|---|---|---|---|---|
| **YOLO26-M** | 0.987 | **0.865** | 0.976 | 0.978 | **0.977** | **0.815** | **36 ms** |
| RF-DETR-M | 0.987 | 0.839 | 0.972 | 0.972 | 0.972 | 0.760 | 140 ms |
| RT-DETRv4-M | 0.964 | 0.800 | 0.915 | 0.919 | 0.917 | 0.753 | 135 ms |

D-FINE-M dừng ở epoch 4 vì train quá chậm, không đưa vào so sánh. Cả ba model
đều được đo bằng cùng một pipeline (`scripts/compute_metrics.py`).

### E2 — Gộp biển báo + đèn giao thông vào một model
Chi tiết: [`results/E2_merged_sign_tl/README.md`](traffic-sign-dath-backup/results/E2_merged_sign_tl/README.md)

Kết luận: **tách module riêng**. Model gộp vẫn nhận biển báo tốt, nhưng recall
đèn giao thông chỉ đạt 0.31. Nguyên nhân là đèn trong ảnh BDD100K (1280×720) bị
thu nhỏ còn khoảng 8–10px khi train ở 640. Lần chạy imgsz=960 để kiểm chứng
chưa hoàn tất vì server hết hạn giữa chừng.

## Checkpoint

Weight không nằm trong git. Checkpoint tốt nhất của mỗi model được đính kèm ở
Release [`checkpoints-v1`](https://github.com/Pigeon102/VERDICT/releases/tag/checkpoints-v1):

| File | Model |
|---|---|
| `e1_yolo26m_best.pt` | E1 YOLO26-M |
| `e1_rfdetr_m_best_total.pth` | E1 RF-DETR-M |
| `e1_rtdetrv4_m_best_stg1.pth` | E1 RT-DETRv4-M |
| `e1_dfine_m_best_stg1_unconverged.pth` | E1 D-FINE-M (dừng ở epoch 4, chưa hội tụ) |
| `e2_yolo26m_imgsz640_best.pt` | E2 model gộp, imgsz=640 (đã train xong) |
| `e2_yolo26m_imgsz960_epoch29_best.pt` | E2 model gộp, imgsz=960 (dừng ở epoch 29) |

Muốn tải bằng CLI: `gh release download checkpoints-v1 -R Pigeon102/VERDICT`.

## Môi trường

Các lần chạy dùng container NVIDIA NGC (torch `2.4.0a0+…nv24.07`, CUDA 12.5) trên
một MIG slice H100 20GB. Khi cài thêm gói, luôn kèm
`pip install -c configs/torch_constraints.txt …`. Nếu numpy bị nâng lên 2.x,
`torch.from_numpy()` sẽ hỏng. Với RF-DETR, D-FINE và RT-DETRv4, chạy qua
`scripts/patched_run.py` để né lỗi đọc phiên bản torch. Dataset không nằm trong
repo; nguồn và cách dựng được ghi trong README của từng thí nghiệm.

## Việc còn lại
- Detector đèn giao thông riêng (BDD100K, độ phân giải gốc hoặc chia tile), sau đó phân loại màu đèn trên crop.
- Nhận diện làn đường với UFLDv2 trên CULane (code đã sẵn, cần tải lại dataset).
- Temporal localization (E2–E4 theo roadmap): tool gán nhãn đã có, chưa có nhãn.
