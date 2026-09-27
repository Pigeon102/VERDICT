# Báo cáo tiến độ VERDICT — trước tuần 1 (27/09/2026)

Bản nháp đầy đủ để chắt lọc cho buổi báo cáo. Slide tương ứng: https://claude.ai/artifact/8AX1M5vpKxy114wQgh5cfe (riêng tư; muốn giảng viên xem thì share từ menu Share). Mọi số liệu dưới đây đều có trong repo; nguồn ghi trong ngoặc.

Đề tài: xác định **vùng hiệu lực của biển báo** (Regulatory Zone) từ video camera hành trình **chỉ có RGB**, kiểm chứng bằng ontology QCVN 41:2024 và ASP. Hệ thống được phép **abstain** (từ chối kết luận, kèm lý do) thay vì đoán.

---

## 1. Construct dataset

### a. What dataset

**Nguồn công khai** (tải về, chuẩn hoá, không gán nhãn mới):

| Nguồn | Nội dung | Quy mô | Dùng cho | License |
| --- | --- | --- | --- | --- |
| HF `star092304/Traffic-sign-detection-VietNam` | Ảnh biển VN có bbox, 82 lớp | 8.125 / 1.016 / 1.016 ảnh | D1, detector (E1) | CC-BY-4.0 |
| VNTS (Roboflow), Kaggle VN traffic signs | Ảnh biển VN có bbox | ~10.900 và ~3.200 ảnh | Bổ sung D1 | Cần kiểm tra |
| RoadBuddy (Zalo AI 2025) | Video dashcam VN 5–15 s | 731 video (549 train + 182 public test); bản HF 7 frame/clip | Chạy thử pipeline, pre-label biển phụ, thử MLLM. **Không làm tập test** | CC-BY-NC-4.0: chỉ nghiên cứu, không phát hành lại |
| BDD100K, CULane | Đèn giao thông; làn đường | 80.000 ảnh; 133.235 frame | Nhánh P2 (đèn, làn) | Theo điều khoản gốc |
| QCVN 41:2024/BGTVT | Quy chuẩn báo hiệu đường bộ | 403 trang | Ontology (mục 2) | Văn bản pháp luật |

**Dữ liệu nhóm tự làm:** nguồn chính là video tự quay D7 (1080p30, chỉ RGB).

### b. Dataset scope

| Mã | Dataset | Dùng cho | Quy mô | Tuần xong | Ưu tiên |
| --- | --- | --- | --- | --- | --- |
| D7 | Video tự quay | Nguồn chính của M1 | 3–5 giờ | 3 | P0 |
| D1 | Biển chính, ánh xạ về mã QCVN | Detector | Từ các nguồn công khai | 3 | P0 |
| D6 | Sự kiện kết thúc (nút giao, ngõ/hẻm, biển hết cấm, R.420/R.421) | Nhánh sự kiện (X5) | ~300 sự kiện | 4 | P0 |
| D2 | Box biển phụ S.5xx | Detector biển phụ | ~1.500–2.000 box | 5 | P0 |
| D3 | Chữ trên biển phụ | Đánh giá OCR (X2) | ~300 crop | 5 | P1 |
| D8 | Episode quy định (gói bằng chứng + đáp án) | Dev / few-shot cho MLLM (X3) | ~300 quy định | 7 | P0 |
| D9 | **Gold zone** (đóng băng) | Test cuối của M1 (X6) | ~120 quy định, 20% gán hai lần | 9 | P0 |
| D4, D5 | Đèn, làn | Nhánh P2 | — | 6–7 | P2 |

**Giới hạn phạm vi:**
- Đường Việt Nam, camera hành trình phía trước, không GPS, không dữ liệu xe.
- Chỉ các biển có trong ontology: hiện 31 biển chính + 6 biển phụ, phủ 39/82 lớp detector. M1 tập trung vào biển cấm và biển có vùng hiệu lực; biển nguy hiểm và chỉ dẫn nằm ngoài phạm vi M1.
- RoadBuddy chỉ dùng để thử nghiệm: clip 5–15 s hiếm khi chứa trọn một zone. Lọc bằng checkpoint E1 cho thấy 377/731 video có biển trong phạm vi ontology (`docs/02_nhat_ky_thi_nghiem.md`).

### c. How to construct

```text
nguồn công khai / video tự quay
  → chuẩn hoá thành thư mục clip (scripts/prepare_roadbuddy.py; video gốc hoặc frame)
  → pre-label bằng model: detector E1 + ứng viên biển phụ (verdict-run --preset prelabel)
  → người sửa trên tool gán nhãn (tools/annotator, sinh từ ontology)
  → import + kiểm lỗi (scripts/import_annotations.py) → manifest + phiên bản
```

**Quy tắc:**
- Test **không bao giờ** gán tự động; pre-label chỉ dùng cho train/dev.
- **Chia split theo tuyến đường**, không theo frame. Clip đã vào D9 không xuất hiện ở tập train, dev hay few-shot nào.
- **Gold gán theo frame bắt đầu/kết thúc + lý do kết thúc chọn từ ontology.** Vị trí s của gold và của dự đoán cùng tính từ một bộ ước lượng, nên sai số của s không làm lệch phép so sánh.
- D9 chỉ đóng băng sau ontology v1.0; 20% gán hai lần để đo độ đồng thuận.
- Mỗi dataset có `manifest.json` (nguồn, license, split, phiên bản ontology dùng khi gán). Dữ liệu gốc lưu ở nơi bền, không chỉ trên server GPU.
- Quay D7: 1080p30, giữ nguyên vị trí camera; chọn tuyến có nhiều biển phụ, biển hết cấm, R.420/R.421 và nhiều nút giao (cả ngã tư lẫn hẻm); đi trọn từ biển tới sự kiện kết thúc.

**Công cụ đã có:**
- tải dữ liệu (`scripts/download_public_data.py`);
- chuẩn hoá RoadBuddy;
- pre-label YOLO cho biển phụ;
- **tool gán nhãn sinh từ ontology**: gán D6 và D8/D9; luật Điều 26 áp ngay trong form; xuất đúng định dạng importer đọc (`docs/reports/06_tool_gan_nhan.md`);
- importer có kiểm lỗi, sinh gold cho X6.

**Chạy thử trên dữ liệu thật (4 clip RoadBuddy), 3 phát hiện đã đưa vào cấu hình:**
1. Frame 2592×1944 cần `imgsz` 1920 (3 box ở 640 so với 11 box ở 1920, trên 16 frame).
2. Frame cách ~1,5 s làm tracker tách một biển thành nhiều track, nên thêm bước nối track.
3. Biển phụ ban đêm chỉ màu xám, nên cần ngưỡng sáng tương đối.

**Trạng thái:** chưa có nhãn tự gán nào (D2–D9). Tuần 1–2 là quay D7 và pre-label.

---

## 2. Construct ontology

### a. For what purposes

Ontology là **hợp đồng chung** giữa mọi thành phần: định nghĩa hệ thống được nói gì về một biển, biển đó nghĩa là gì, hiệu lực bắt đầu và kết thúc ở đâu, cái nào thắng khi chồng nhau. Một file YAML sinh ra mọi sản phẩm dùng trong hệ thống:

| Ai dùng | Dùng gì | Nếu không có ontology |
| --- | --- | --- |
| Detector | Ánh xạ lớp → mã QCVN (`class_map.csv`) | Mỗi dataset đặt tên lớp một kiểu |
| MLLM | Enum mã biển và sự kiện trong schema đầu ra; phần luật trong gói bằng chứng I4 | Sinh văn bản tự do, không kiểm được |
| Validator | Biển phụ được phép, điểm kết thúc hợp lệ | — |
| ASP | Fact `ends_at`, `extent_kind`, `terminates`, `supp_allowed` | Rule viết tay cho từng biển |
| Tool gán nhãn | Danh sách biển, lý do kết thúc, biển phụ | Người gán tự phán đoán |
| Kết quả nghiên cứu | **Bảng khả năng kiểm chứng**: quy định nào camera kiểm được, quy định nào luôn phải abstain | — |

### b. From what knowledges

- **Văn bản gốc:** Thông tư 51/2024/TT-BGTVT kèm QCVN 41:2024/BGTVT (hiệu lực 01/01/2025), tải từ Cổng văn bản Chính phủ (`docs/refs/`). Các phần dùng:

  | Phần | Nội dung | Tầng ontology |
  | --- | --- | --- |
  | Điều 4 | Thứ tự hiệu lực (người điều khiển > đèn > biển > vạch…) | 6 |
  | **Điều 26** | Vị trí đặt và phạm vi hiệu lực của biển cấm | 4, 5 |
  | Điều 34 | Hiệu lực biển hiệu lệnh; R.420/R.421 không bị nút giao cắt | 4 |
  | Điều 41, Phụ lục F | Biển phụ S.501–S.510 | 3 |
  | Phụ lục B | Ý nghĩa từng biển cấm; biển hết cấm chấm dứt biển nào | 1, 2, 4 |
  | Phụ lục D.17–D.18 | Khu đông dân cư R.420/R.421 | 4, 6 |

- **Dữ liệu detector:** `classid.csv` của dataset E1 (tên lớp tiếng Anh + tiếng Việt) và ảnh mẫu từng lớp, để ánh xạ lớp → mã.
- **Hình vẽ trong văn bản:** dùng để phân xử khi lời văn mâu thuẫn. Ví dụ Điều 22.1 liệt kê ngược P.103b/P.103c so với Hình B.3; hình vẽ cho thấy P.103c là cấm ô tô rẽ trái (`docs/07_quyet_dinh_ontology.md`).
- **Để sau:** giới hạn tốc độ mặc định theo Luật Trật tự, an toàn giao thông đường bộ (áp dụng khi hết biển).

### c. How and what the ontology looks like

**Cấu trúc 6 tầng:**
1. danh mục biển (mã, nhóm, lớp detector, tham số);
2. ngữ nghĩa quy phạm (cấm, bắt buộc…);
3. biển phụ (sửa trường nào, kiểu giá trị);
4. phạm vi hiệu lực (`extent.kind`, `ends_at`, `terminates`);
5. từ vựng sự kiện (nút giao, ngõ/hẻm, vị trí dừng đỗ, biển hết cấm, `video_end`);
6. ưu tiên (Điều 4, P.127 thắng P.127a / R.420 về tốc độ).

**Một mục (YAML):**

```yaml
code: P.130
name: Cấm dừng xe và đỗ xe
norm: {deontic: forbidden, action: stop_or_park}
detector_classes: ["No Stopping & No Parking"]
extent: {kind: segment, start: sign_position, ends_at: [intersection, DP.135, designated_stop_area]}
supplements_allowed: [S.501, S.502, S.503, S.505a, S.508, S.509]
observability: {action: observable}
source: {doc: QCVN 41:2024/BGTVT, clauses: ["26.8", "B.30 b"], pages: [23, 93], quote: "..."}
verified: false
```

**Phát hiện chính khi đọc văn bản: không phải biển cấm nào cũng hết ở nút giao.** Từ Điều 26 ra 6 kiểu hiệu lực:

| Kiểu | Biển | Hết hiệu lực khi | Căn cứ |
| --- | --- | --- | --- |
| `segment` | P.125, P.127, P.130, P.131 | nút giao tiếp giáp hoặc biển hết cấm | Điều 26.8 |
| `at_junction` | P.123, P.124 | qua nút giao nơi đặt biển | 26.6–26.7 |
| `road_entry` | P.101–P.120 | không có phạm vi, không có biển hết cấm | 26.3 |
| `distance` | P.121, P.128 | hết độ dài S.501 hoặc DP.135 | 26.5 |
| `area` | R.420 | biển R.421 | D.17 |
| `marker` | DP.133/134/135, R.421 | là biển kết thúc; tự nó không tạo zone | B.33–B.35 |

Giao với ngõ, hẻm, lối vào cơ quan **không** kết thúc lệnh cấm (Điều 26.9), nên được mô hình hoá thành sự kiện `minor_access`.

**Kiểm chứng tự động:**
- Loader từ chối tổ hợp trái luật (ví dụ biển `road_entry` có điểm kết thúc; biển hết cấm và biển nó chấm dứt khai báo không khớp); lớp detector nào cũng phải có mục hoặc có lý do.
- **48 tình huống ASP**: 29 viết theo điều khoản, chạy cùng ontology thật; 19 theo rule.
- Kiểm thử đột biến: 12/12 rule bị cố tình làm hỏng đều bị test bắt.
- Báo cáo ontology sinh tự động (`docs/ontology_report.md`).

**Trạng thái:**

| Chỉ số | Giá trị |
| --- | --- |
| Mục có trích dẫn điều khoản + trang + câu trích | 37 (31 biển chính, 6 biển phụ) |
| Lớp detector có mã | 39/82 (43 còn lại có lý do: 14 cần tra mã, 27 ngoài phạm vi M1, 2 là đèn) |
| Khả năng kiểm chứng (27 biển có phạm vi) | 9 quan sát được, 16 ước lượng có bất định, 2 không kiểm chứng được (P.117 chiều cao, P.128 còi → luôn abstain) |
| Đã đối chiếu tay | **0/37**: bản nháp chờ người phụ trách ontology duyệt; 5 quyết định khó đã tự kiểm bằng hình vẽ và ảnh dataset |

---

## 3. Detail architecture

### Kiến trúc hiện tại (chốt 26/09)

```text
RGB → nhận diện biển (YOLO26-M + ByteTrack + biển phụ + VietOCR)
    → trục s (vị trí dọc đường, có σ) + sự kiện kết thúc
    → Scene Observation Graph → gói bằng chứng I0–I4 (+ phần ontology liên quan)
    → MLLM → Regulatory IR (JSON ràng buộc) → validator (ontology) → ASP (clingo) → zone + trace | abstain
```

Bốn quyết định đã chốt:
1. không dùng encoder học được trong M1 (MLLM zero/few-shot trên gói bằng chứng);
2. temporal localization chỉ để tìm sự kiện kết thúc, không để lọc frame;
3. MLLM chỉ sinh Regulatory IR, không sinh ASP;
4. chuỗi kiểm chứng là ontology → ASP, và `termination.event` là bắt buộc.

**Bằng chứng cho các lựa chọn:**
- **E1:** YOLO26-M mAP50:95 0,865, F1 0,977, 36 ms; tốt hơn RF-DETR-M (0,839; 140 ms) và RT-DETRv4-M (0,800; 135 ms).
- **E2:** gộp đèn vào cùng model chỉ đạt recall đèn 0,31, nên tách module.
- Pipeline chạy thật từ video tới gói bằng chứng trên RoadBuddy.
- Toàn repo có 188 test tự động (Python, ASP, JavaScript, giao diện), trong đó 48 tình huống ASP.

### Đánh giá: chốt hay khoan?

**Đề xuất: chốt có điều kiện.**

| Chốt ngay (đã code và test) | Chưa chốt (thí nghiệm sẽ quyết định) |
| --- | --- |
| Định dạng dữ liệu giữa các stage; Regulatory IR; mã lỗi của validator; ngữ nghĩa ASP (điểm kết thúc sớm nhất, 8 lý do abstain); các biến thể gói I0–I4; cách chấm X6 | Phương pháp ước lượng s (X4: VO + depth hay mặt phẳng đường); model giao lộ (X5); chọn MLLM (tuần 2); detector biển phụ (X1b; hiện là heuristic) |

**Ba chỗ tài liệu kiến trúc cần cập nhật** (đã làm trong code sau ngày 26/09):
1. `termination.event` có thêm lựa chọn **`length`** (kết thúc theo độ dài S.501, Điều 26.5 / F.1); IR có thêm `extent.length_m`.
2. ASP có thêm **tầng ưu tiên** (`priority.lp`, Điều 4) và xử lý **6 kiểu hiệu lực**; sự kiện `minor_access` (Điều 26.9) cần X5 phân biệt ngã tư với hẻm.
3. Mục "ASP abstain khi σ tại biên zone quá lớn" **chưa làm**: σ chưa vào fact ASP. Cần quyết định làm trong M1 hay dời sang M2.

**Ba quyết định còn mở, cần chốt trước tuần 4:**
1. **Lọc timeline ở I4.** Hiện chỉ giữ sự kiện thuộc `ends_at` của top-k mã detector. Nếu detector đoán sai mã, sự kiện kết thúc đúng có thể bị lọc mất. Phương án khác: giữ mọi sự kiện, nhưng ghi mỗi sự kiện hợp lệ cho mã nào; ASP vẫn kiểm như cũ. Nên chạy cả hai trên D8 để so.
2. **Zone vượt biên clip.** D7 dài 3–5 giờ; nếu cắt thành clip ngắn thì nhiều zone bị cắt dở thành "open". Đề xuất xử lý theo đoạn quay liên tục, và gán D9 trên đoạn đủ dài để chứa trọn zone.
3. **σ trong ASP** (điểm 3 ở trên).

Nếu hai quyết định 1 và 2 được chốt trong tuần 2–3 thì có thể tag bản kiến trúc v1.1.

---

## 4. Future work

**Trong M1 (theo kế hoạch 12 tuần):**

| Tuần | Mốc | Việc chính |
| --- | --- | --- |
| 1–2 | **M0**: pipeline chạy đầu cuối trên 3 clip ra zone + trace; ontology v0.1; server tự resume và đồng bộ | Duyệt ontology; quay D7; dựng server RTX 3090; pre-label biển phụ; thử 2–3 MLLM (Qwen2.5-VL 3B/7B, InternVL3) |
| 3–4 | **M1**: detector theo mã QCVN ≥ mức E1; ontology v0.5 (≥ 40 test ASP, đã đạt 48); D7, D6 | X1 (detector), X4 (trục s), gán D6, D2 |
| 5–7 | **M2**: bảng I0–I4 trên D8; I4 tốt hơn I2 | X2 (OCR), X5 (giao lộ), X3 (MLLM), gán D8 |
| 8–9 | **M3**: ontology v1.0 và D9 đóng băng; đo độ đồng thuận | Ghép toàn pipeline, baseline Z0/Z1 |
| 10 | **M4**: kết quả X3 + X6 trên gold, ablation A, C, G, E | Phân tích lỗi theo họ biển và theo thành phần gói bằng chứng |

**Sau M1:**
- **Kết luận vi phạm (M2):** ghép quỹ đạo và tốc độ xe với zone; kiểm khung giờ S.508 và loại xe; giới hạn tốc độ mặc định theo luật khi hết biển.
- **Đèn giao thông và vạch kẻ đường** vào tầng nhận diện; ưu tiên theo Điều 4 giữa đèn, biển và vạch.
- **Mở rộng ontology** sang biển hiệu lệnh (R), chỉ dẫn (I), nguy hiểm (W); phân loại hình biển phụ S.505a (loại xe) và S.503 (hướng tác dụng).
- **Encoder học được** (typed Q-Former) khi pipeline đã sinh đủ dữ liệu silver và cách E0 chạm trần.
- **Định vị toàn cục** (OpenStreetMap, cột km) để có s theo mét thật và loại đường.
- **Công bố dataset** video tự quay và gold zone, nếu giảng viên đồng ý.

**Câu hỏi xin ý kiến giảng viên:**
1. định dạng báo cáo cuối kỳ và hạn nộp;
2. có được dùng RoadBuddy (CC-BY-NC) cho thí nghiệm phụ không;
3. có nên công bố video và gold tự làm không;
4. phạm vi M1 (zone, chưa xét vi phạm) đã phù hợp yêu cầu môn chưa.
