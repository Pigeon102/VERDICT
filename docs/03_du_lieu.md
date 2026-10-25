# Dữ liệu

Danh mục mọi nguồn dữ liệu VERDICT dùng hoặc định dùng, cách tổ chức dữ liệu, và hướng dẫn quay video own dashcam. Kế hoạch gán nhãn theo tuần nằm trong [VERDICT_ke_hoach_M1.md](VERDICT_ke_hoach_M1.md) (mục A1).

Không có dữ liệu nào nằm trong repo git. Dữ liệu tải về trên server GPU; bản gốc cần lưu ở nơi bền (Google Drive hoặc HF dataset private), vì server cũ hết hạn đã làm mất toàn bộ dữ liệu trên đó.

## 1. Nguồn công khai

| Nguồn | Nội dung | Quy mô | Dùng cho | License |
| --- | --- | --- | --- | --- |
| [star092304/Traffic-sign-detection-VietNam](https://huggingface.co/datasets/star092304/Traffic-sign-detection-VietNam) (HuggingFace) | Ảnh biển VN có bbox, 82 lớp | 8.125 / 1.016 / 1.016 ảnh, 640×640 | D1, E1 | CC-BY-4.0 |
| [VNTS — Roboflow vnts-merge](https://universe.roboflow.com/nl-gt2le/vnts-merge) | Ảnh biển VN có bbox | ~10.900 ảnh | D1 | Cần kiểm tra |
| [Vietnamese traffic signs — Kaggle](https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs/versions/4) | Ảnh biển VN có bbox | ~3.200 ảnh | D1 | Cần kiểm tra |
| [Vietnam traffic sign detection — Roboflow](https://universe.roboflow.com/vietnam-traffic-sign-detection/vietnam-traffic-sign-detection-2i2j8/dataset/5) | Ảnh biển VN có bbox | — | D1 (dự phòng) | Cần kiểm tra |
| RoadBuddy — Zalo AI Challenge 2025 ([train](https://huggingface.co/datasets/OpenHay/zalo-ai-2025-training-data-v2), [public test](https://huggingface.co/datasets/OpenHay/zalo-ai-2025-public-test-data-v2)) | Clip dashcam VN 5–15 giây | 3.843 frame train, 1.274 frame public test (bản HF) | Thử pipeline, khai thác biển phụ (D2), prototype MLLM | CC-BY-NC-4.0 (bản HF): dùng nghiên cứu được, **không phát hành lại**; không dùng làm test của VERDICT |
| Mapillary (ảnh đường phố VN) | Ảnh có geotag, một số nhãn tự động | Lớn | Khai thác biển phụ (D2) | Theo điều khoản Mapillary |
| BDD100K — mirror Kaggle [a7madmostafa/bdd100k-yolo](https://www.kaggle.com/datasets/a7madmostafa/bdd100k-yolo) | Ảnh đường Mỹ, bbox 10 lớp dạng YOLO | 70.000 train / 10.000 val, 5,7GB | E2 (lớp đèn giao thông) | Theo điều khoản BDD100K |
| BDD100K bản gốc (có `trafficLightColor`) | Nhãn màu đèn | — | D4 (P2) | Chưa tìm được mirror đầy đủ |
| CULane — mirror Kaggle [manideep1108/culane](https://www.kaggle.com/datasets/manideep1108/culane) | Lane, 133.235 frame | 45,7GB | D5 (P2) | Theo điều khoản CULane |
| [VinText](https://openaccess.thecvf.com/content/CVPR2021/html/Nguyen_Dictionary-Guided_Scene_Text_Recognition_CVPR_2021_paper.html) | Chữ tiếng Việt trong cảnh | — | Đánh giá / fine-tune OCR | Theo điều khoản tác giả |
| QCVN 41:2024/BGTVT | Quy chuẩn báo hiệu đường bộ (hiệu lực từ 01/01/2025) | Văn bản | Ontology | Văn bản pháp luật |

Tải từ Kaggle cần file `kaggle.json`. File này **không được commit** (đã có trong `.gitignore`).

## 2. Dữ liệu nhóm tự tạo

| Mã | Tên | Quy mô dự kiến | Ai gán | Xong tuần |
| --- | --- | --- | --- | --- |
| D7 | Own dashcam | 3–5 giờ video | Cả hai quay | 3 |
| D2 | Biển phụ (bbox) | ~1.500–2.000 box | A (từ pre-label của B) | 5 |
| D3 | OCR biển phụ | ~300 crop | A | 5 |
| D6 | Sự kiện kết thúc | ~300 sự kiện | A | 4 |
| D8 | Episode quy định | ~300 quy định | A | 7 |
| D9 | **Gold zone** | ~120 quy định | A (20% gán hai lần) | 9 |

## 3. Quy tắc dữ liệu

- **Test không bao giờ được auto-label.** Pre-label từ model chỉ dùng cho train/dev.
- **Chia split theo tuyến đường, không theo frame.** Clip nào đã vào D9 thì không xuất hiện ở bất kỳ tập train, dev hay few-shot nào.
- Mỗi dataset có `manifest.json`: nguồn, license, split, số ảnh/box, version, phiên bản ontology dùng khi gán.
- Tổ chức theo tầng: `00_raw` → `01_public_import` → `02_temporal_seed` → `03_detection_seed` → `04_geometry` → `05_silver_zone` → `06_gold_zone` → `07_test`.
- Gold zone D9 gán theo **frame bắt đầu / kết thúc + lý do kết thúc** (chọn từ ontology). s của gold và của dự đoán tính bằng cùng một bộ ước lượng, nên sai số ước lượng s không làm lệch phép so sánh.
- Chỉ đóng băng D9 sau khi ontology v1.0 đã chốt; ontology đổi sau đó thì D9 mất giá trị.

## 4. Hướng dẫn quay own dashcam (D7)

**Chỉ có video RGB**, không có GPS hay log tốc độ. Nếu dashcam có hiển thị giờ/tốc độ trên màn hình (overlay) thì giữ nguyên, sau này có thể dùng làm điểm neo.

**Thiết bị và cài đặt**

- 1080p, 30 fps; camera gắn giữa kính lái, nhìn thẳng, không nghiêng.
- Giữ nguyên vị trí camera trong suốt một buổi quay (thay đổi vị trí làm ước lượng s kém đi).
- Ưu tiên ban ngày, trời khô; quay thêm một ít chiều tối để có dữ liệu khó.

**Chọn tuyến** (khảo sát trước trên bản đồ hoặc Street View)

- Có nhiều **biển phụ** (giờ, loại xe, khoảng cách, ngoại lệ).
- Có **biển hết cấm** (DP.133/134/135) và **biển khu đông dân cư** (R.420/R.421).
- Có nhiều **nút giao**, cả ngã tư lớn lẫn lối vào hẻm, vì đây là nơi zone kết thúc.
- Đi trọn đoạn từ biển tới sự kiện kết thúc, đừng cắt clip giữa chừng.

**Sau khi quay**

- Đặt tên file theo tuyến + ngày, ghi chú tuyến đường (đi từ đâu tới đâu) vào `manifest.json`.
- Sau tuần 2, đếm số nhóm biển có biển phụ. Dưới 30 thì khảo sát lại tuyến và quay bù.

## 5. Trạng thái (27/09/2026)

| Dữ liệu | Trạng thái |
| --- | --- |
| HF 82 lớp, BDD100K, RoadBuddy | Đã từng tải trên server cũ, đã mất theo server; cần tải lại |
| RoadBuddy lọc theo scope ontology | **377/731 clip** có biển trong 9 mã đã thống nhất (Nhóm A+B); đã dựng vào `data/01_videos/` (285 train, 92 test) — xem [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md#tổng-hợp-dataset-để-bắt-đầu-gán-nhãn-25102026). Sẵn sàng mở trong annotator, chưa có nhãn |
| CULane | Chưa tải xong lần nào |
| Contact sheet RoadBuddy | 150 ảnh, trong `traffic-sign-dath-backup/temporal/annotation_contactsheets/` |
| Own dashcam, D2, D3, D6, D8, D9 | Chưa có |
