# data/

Dữ liệu **không nằm trong git** (chỉ file này và `manifest.template.json` được commit). Mỗi máy đặt dữ liệu ở đây, hoặc trỏ `VERDICT_ROOT` tới nơi khác (xem `configs/paths.yaml`). Người A quản lý nội dung và nhãn; Người B chỉ đọc (giao diện I2 trong [kế hoạch M1](../docs/VERDICT_ke_hoach_M1.md)). Mô tả chi tiết từng nguồn và từng tập D1–D9: [docs/03_du_lieu.md](../docs/03_du_lieu.md).

## Các tầng

Số thứ tự tăng theo mức độ đã qua xử lý và kiểm tra của con người. Không bao giờ sửa dữ liệu ở tầng thấp hơn để hợp với tầng cao hơn.

| Thư mục | Nội dung | Tập | Ai ghi |
| --- | --- | --- | --- |
| `00_raw/` | Dataset công khai tải về, giữ nguyên (HF 82 lớp, VNTS, BDD100K, RoadBuddy…) | nguồn | script tải |
| `01_videos/<clip_id>/video.mp4` | Clip dashcam tự quay và clip đã cắt; một thư mục mỗi clip, là thư mục làm việc của pipeline | D7 | A + B |
| `02_temporal_seed/d6_events/<clip_id>/events.json` | Nhãn sự kiện kết thúc (giao lộ, biển hết cấm) theo frame | D6 | A |
| `03_detection_seed/` | Dataset detector dạng YOLO: `d1_main/`, `d1_d2_main_supp/` (mỗi cái có `data.yaml`) | D1, D2 | A (B pre-label) |
| `04_geometry/map_segments.json` | Khoảng cách giữa các mốc đo trên bản đồ, để chấm X4 | — | A |
| `05_silver_zone/d8_episodes/{train,dev}/<episode>/` | Episode quy định: `scene_graph.json` + `gold.json` (sửa từ pre-label) | D8 | A |
| `05_silver_zone/annotations/<batch>/` | Nhãn zone từ Verdict Zone Annotator sau khi qua `scripts/import_annotations.py`: `zones.jsonl`, `facts.lp`, `report.md`, `gold.jsonl` | D8, D9 | A |
| `06_gold_zone/d3_ocr/` | Crop biển phụ + phiên âm đúng (`labels.jsonl`) | D3 | A |
| `07_test/` | Tập test đóng băng: `d9_gold_zone/gold.jsonl`, `x1_dashcam_200/` | D9 | A, **chỉ đọc qua `verdict.eval`** |

## Manifest

Mỗi dataset (mỗi thư mục con ở tầng 02–07) có `manifest.json` theo [`manifest.template.json`](manifest.template.json): nguồn, license, split, số mẫu, phiên bản, phiên bản ontology dùng khi gán nhãn, người gán, ngày đóng băng.

## Quy tắc

- **Chia split theo tuyến đường, không theo frame.** Clip đã vào D9 không xuất hiện trong bất kỳ tập train, dev hay few-shot nào.
- Không auto-label tập test. Pre-label từ model chỉ dùng cho train/dev và phải được người sửa.
- RoadBuddy (CC-BY-NC-4.0): dùng nghiên cứu, không phát hành lại, không dùng làm test.
- D9 chỉ đóng băng sau ontology v1.0; đổi ontology sau đó thì D9 phải gán lại.
