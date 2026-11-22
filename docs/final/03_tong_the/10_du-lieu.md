<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 10). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="du-lieu" class="section tab" hidden="">

## Dữ liệu: đã có, còn thiếu

Nguyên tắc: gán mọi loại nhãn trên cùng một bộ đoạn video, phần lớn trong một lượt xem. Cỡ mẫu: một tỉ lệ đúng quanh 80%, đo trên 250 mẫu, có khoảng tin cậy 95% là ±5 điểm.

### 10.1 Tài sản đang có

<div class="tbl">

| Tài sản | Chi tiết | Dùng cho |
|----|----|----|
| 24 clip RoadBuddy | 4–12 s mỗi clip; nhãn quy định v2 (mô hình đề xuất, chờ Nhân xác nhận); `lane_scope` đều là ALL | Kiểm tra code, đối chứng, F1 số |
| File `.npz` hình học | 24 clip: depth, nhãn Mapillary, K, box xe (1/3 frame) | K5.2, phát triển P6–P8 |
| Track biển, crop | 24 clip (`results/work_B0_small3`) | P2, P3 |
| Dải telemetry | 21 / 24 clip đọc được; GPS làm đáp án | C5, A15 |
| Ontology + QCVN | 53 + 7; văn bản và PDF có hình vẽ biển | P2 tổng hợp, ASP |
| Detector E1 | YOLO26-M 82 lớp + dữ liệu huấn luyện của E1 | P1, P4 (fine-tune) |
| Bộ dữ liệu biển số | Bạn đã có | P9 (nếu cần) |
| Bộ CCTV Đà Nẵng | 23.364 ảnh, có xe máy (camera cố định) | Tiền huấn luyện detector xe |
| **Streetview subset** (`data/streetview_subset`, kiểm tra 23/11) | 45 clip × 3 phút = 135,6 phút, 1280×720, ~25 fps, dashcam tự quay ở TP.HCM, ban ngày. 7 chuỗi liền (3–33 phút). 75 quy định (P.102 27, P.131a 24, P.130 19, P.127 5), chỉ có mã + frame thấy biển. Không có tốc độ / GPS trên video; có vệt phản chiếu trên kính; có giàn biển theo làn (MOVI1544). Chi tiết: `docs/final/04_du_lieu_can_gan.md` | **Bộ đoạn chung chính** cho lượt 1–4 (A, C, F, G, H) |
| 315 video vòng 2 | <span class="bad">Không có trong repo local</span> | Nguồn chính cho mọi nhãn |

</div>

### 10.2 Nhãn cần

<div class="tbl">

| \# | Nhãn | Dùng cho | Đã có | Quy mô tối thiểu | Công cụ |
|----|----|----|----|----|----|
| A | Video dài: frame xe đi ngang biển, điểm kết thúc, chỗ mở (nút giao / ngõ hẻm, kèm loại) | X-Z, P8, Q5 | <span class="pill p-miss">không</span> | 20–30 đoạn, mỗi đoạn vài phút | `tools/annotator` (có) |
| B | Box xe theo lớp ontology (người lái ghép), mức che | P9 detector | <span class="pill p-miss">không</span> | 1.000–2.000 frame từ các đoạn của A | CVAT |
| C | ID xe theo thời gian, đánh dấu sự kiện che khuất | P9 tracker, ReID, C4 | <span class="pill p-miss">không</span> | 20–30 đoạn 10–20 s; vài trăm sự kiện che khuất | CVAT (chế độ track) |
| D | Biển số | P9 (nếu cần) | <span class="pill p-have">bộ có sẵn</span> | Vài trăm từ video của mình để kiểm tra | — |
| E | Crop có đáp án: số trên biển / ô, chữ biển phụ, telemetry | P3, F1 | <span class="pill p-part">8 biển P.127; telemetry</span> | ~250 crop số (gồm ≥ 100 dòng khung giờ / khoảng cách); 100–200 dòng chữ tiếng Việt. Dùng để hiệu chỉnh τ_m | Script crop + gõ đáp án |
| F | Mức thực thể cho Q1–Q7: π, loại xe trên ô, biển áp cho đường mình, đỗ / dừng, ngoại lệ | C1, X-L | <span class="pill p-miss">gần như không</span> | ~250 mỗi câu hỏi, ít nhất Q1, Q2, Q4, Q6 | Mở rộng annotator |
| G | Làn kiểu CULane trên frame + số làn theo đoạn s | P6 | <span class="pill p-miss">không</span> | Vài trăm frame | CVAT polyline |
| H | Vi phạm theo từng xe | X-V | <span class="pill p-miss">không</span> | Trên các đoạn của A và C | Mở rộng annotator |
| P2-syn | Ô tổng hợp từ hình QCVN | P2 | <span class="pill p-part">có hình trong PDF</span> | Vài nghìn (sinh tự động) | Script |
| Hub-S0 | Thực thể không nhãn (đích là đầu ra của chính các model) | S0 | <span class="pill p-part">24 clip</span> | Mọi video có được | Pipeline |

</div>

### 10.3 Quy trình gán nhãn

1.  Chọn 20–30 đoạn dài: có biển trong phạm vi, có xe máy dày, ngày / đêm, có đường hai chiều không phân cách, có giàn biển theo làn nếu tìm được.
2.  Lượt xem 1, trên mỗi đoạn:
    - sự kiện vùng (A);
    - ID xe + sự kiện che khuất (C);
    - xe đứng yên, đỗ / dừng, ngoại lệ, vi phạm (F-Q6, F-Q7, H).
3.  Lấy mẫu frame cho B và G.
4.  Cắt crop cho E và F (Q1, Q2, Q4).
5.  20% gán hai lần để đo độ đồng thuận (Cohen κ cho nhãn loại; sai số frame cho điểm bắt đầu / kết thúc).
6.  Chia: fold theo đoạn nguồn (không theo frame), cố định một lần, ghi ra file.

</div>
