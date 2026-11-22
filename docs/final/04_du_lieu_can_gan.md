# Dữ liệu còn thiếu: kế hoạch thu thập và gán nhãn một lần

Nhựt, 23/11/2026. Dành cho Nhân và Nhựt.

**Nguyên tắc:** chọn một bộ đoạn video chung, rồi gán **mọi loại nhãn trên cùng bộ đoạn đó**, theo 4 lượt có thứ tự. Mỗi đoạn vì vậy dùng được cho vùng hiệu lực, làn, xe, vi phạm, OCR và latent cùng lúc.

**Cỡ mẫu:** với một tỉ lệ đúng quanh 80%, khoảng 250 mẫu cho khoảng tin cậy 95% là ±5 điểm. Đó là mốc của các con số dưới đây.

Chi tiết dùng nhãn nào cho thí nghiệm nào: artifact *VERDICT Tổng Thể*, tab 9 và tab 10.

---

## Bộ mới: `data/streetview_subset` (kiểm tra 23/11/2026)

### Có gì

| Mục | Giá trị |
| --- | --- |
| Video | 45 clip × 3 phút = **135,6 phút**; 1280×720, ~24,9 fps; H.264 crf 28 (mã hóa lại từ AVI) |
| Nguồn | Dashcam tự quay ở TP.HCM, ngày 09/09/2026, 11:45–14:45, **chỉ ban ngày** |
| Chuỗi liền | Đọc giờ in trên video: các clip nối liền từng giây, chỉ hở ở chỗ clip bị loại. Có **7 chuỗi liền**: 1537–1546 (30 phút), 1548 (3), 1554–1558 (15), 1566–1574 (27), 1576–1577 (6), 1579–1589 (33), 1592–1598 (21) |
| Nhãn | 75 quy định: P.102 27, P.131a 24, P.130 19, P.127 5. Chỉ có `sign` + `sign_frame` (đã xem bằng mắt) |
| Tình huống có trong video | Xe máy dày; **giàn biển treo trên làn có biển làn dành riêng và biển tốc độ theo loại xe cho từng làn** (MOVI1544); ngõ hẻm có P.131a (MOVI1598); xe máy đỗ sát lề trong vùng (MOVI1597); nhiều nút giao |

### Thiếu gì, có vấn đề gì

1. **Nhãn mới ở mức "thấy biển".**
   - `frame_start` đang bằng `sign_frame`, trong khi định nghĩa của mình là frame xe đi ngang biển.
   - Chưa có điểm kết thúc (mọi `end_open`), chưa có làn (mọi `ALL`), chưa có biển phụ.
   - Giàn biển MOVI1544 đang ghi "P.127, ALL", nhưng thực tế là quy định theo từng làn (R.412 + P.127 kèm loại xe).
2. **Không có tốc độ và GPS trên video**, chỉ có ngày giờ. Vì vậy:
   - trục s phải lấy từ VO với thang đo từ depth;
   - không kiểm được sai số quãng đường trên bộ này. Kiểm tra C5 vẫn dùng RoadBuddy.
3. **Có vệt phản chiếu trên kính** ở giữa phía dưới khung hình. Vệt đổi theo ánh sáng nên lọc theo phương sai chỉ bắt được 15%. Cả bộ dùng cùng một camera, nên **vẽ tay một polygon che** dùng chung cho mọi clip. Việc này ảnh hưởng P5, P6, P9.
4. **21 clip bị loại** (16 không có biển trong phạm vi, 5 trong hầm) tạo chỗ hở trong chuỗi. Vùng hiệu lực có thể kéo qua những clip đó, nên **cần lấy lại 16 clip không có biển** cho liền mạch. Clip trong hầm được coi là ranh giới kiểm duyệt.
5. **Mã hóa lại crf 28** làm chữ trên biển phụ khó đọc. Nếu còn AVI gốc thì dùng AVI để cắt crop chữ (lượt 4).
6. **Chỉ có 4 mã biển, chỉ ban ngày.** Thiếu DP.*, P.101, P.127b / P.127c đặt bên đường, biển phụ, ban đêm.

### Bộ này đáp ứng được gì trong kế hoạch dưới đây

| Hạng mục | Mức đáp ứng |
| --- | --- |
| V2 (video dài) | **Đủ về độ dài** (135 phút, vượt mức 60–150 phút). Thiếu ban đêm, biển phụ, biển bên đường theo làn |
| Lượt 1 | Đã có `sign`, `sign_frame`. Còn thiếu mọi trường còn lại |
| Lượt 2, 3, 4 | Chưa có gì |

**Đề xuất:** dùng 7 chuỗi liền của bộ này làm **bộ đoạn chung chính**. Sau đó bổ sung từ 315 video hoặc YouTube khoảng 5–10 đoạn có: ban đêm, biển phụ khung giờ / khoảng cách, P.127b / P.127c đặt bên đường, biển hết (DP.*).

---

## 0. Video nguồn (làm trước tiên)

| # | Cần | Hiện trạng | Việc |
| --- | --- | --- | --- |
| V1 | 315 video vòng 2 | Không có trong repo local | Đưa lên chỗ lưu chung (Drive hoặc Kaggle dataset private), ghi đường dẫn vào `configs/paths.yaml` |
| V2 | **20–30 đoạn dài, mỗi đoạn 3–5 phút** | Chưa có | Cắt từ V1 hoặc YouTube dashcam Việt Nam. Giữ nguyên dải chữ giờ / tốc độ / GPS nếu có |
| V3 | Bộ dữ liệu biển số | Đã có | Ghi đường dẫn; chỉ dùng nếu tracker không giữ được ID (kiểm tra C4) |

**Tiêu chí chọn đoạn V2.** Cả bộ phải phủ đủ các tình huống sau, mỗi tình huống ít nhất 3 đoạn:

- Biển trong phạm vi: P.130, P.131a, P.127, P.101 / P.102, DP.127 / DP.133 / DP.134 / DP.135.
- **Biển theo làn:** P.127b, P.127c, R.412, có cả loại treo trên làn (giá long môn) lẫn loại **đặt bên đường**.
- **Biển phụ:** khung giờ (S.508), khoảng cách (S.501, S.502), loại xe.
- **Ngõ hẻm dày đặc** sau biển cấm (để thấy ngõ hẻm không kết thúc vùng) và nút giao thật.
- **Xe máy đông**, xe đỗ sát lề trong vùng cấm dừng / đỗ.
- Ngày và đêm; đường hai chiều không có dải phân cách.

---

## 1. Lượt 1: vùng hiệu lực và sự kiện

**Công cụ:** `tools/annotator` (VERDICT Zone Labeler), cần thêm các trường đánh dấu "mới".
**Phạm vi:** toàn bộ đoạn V2.

| Trường | Mỗi gì | Ghi chú |
| --- | --- | --- |
| `sign` | Quy định | Mã QCVN |
| `sign_frame` | Quy định | Frame thấy biển rõ nhất |
| `pass_frame` **(mới)** | Quy định | Frame xe mình đi ngang biển; vùng bắt đầu ở đây |
| `frame_end`, `end_reason` | Quy định | Lý do: nút giao, biển hết, biển cùng họ thay thế, hết video (`open`) |
| `applies_to_ego_road` **(mới)** | Quy định | Có / không / không chắc |
| `supp_text` **(mới)** | Biển phụ | Người gõ nguyên văn, có dấu |
| `lane_scope`, `vehicle_scope` | Quy định | |
| `panel_lane` **(mới)** | Ô biển ghép | Ô thứ i áp cho làn nào; ghi rõ biển treo hay đặt bên đường |
| `panel_vehicle_types` **(mới)** | Ô biển ghép | Loại xe theo hình trên ô |
| `opening` **(mới)** | Chỗ mở | Frame bắt đầu, phía (trái / phải), loại (nút giao / ngõ hẻm / lối vào nhà); có vạch dừng / đèn không |

**Nhãn dùng cho:** A (vùng, sự kiện), F-Q1, F-Q2, F-Q3, F-Q4, F-Q5.

---

## 2. Lượt 2: xe, ID qua che khuất, vi phạm

**Công cụ:** CVAT, chế độ track.
**Phạm vi:** trong mỗi đoạn V2, cắt 1–2 đoạn con dài 10–20 s **nằm trong vùng hiệu lực** (ưu tiên vùng cấm dừng / đỗ và vùng biển theo làn). Tổng 20–30 đoạn con.

| Nhãn | Mỗi gì | Ghi chú |
| --- | --- | --- |
| Box + ID theo thời gian | Xe | Mọi xe trong khoảng 40 m. **Giữ cùng ID khi xe bị che rồi hiện lại** |
| `class` | Track | car / coach / bus / truck / motorbike / bicycle / other / pedestrian. Người lái gộp chung box với xe máy |
| `occluded` | Frame | none / partial / full |
| `stationary` | Khoảng frame | Từ frame nào tới frame nào |
| `state` | Xe đứng yên | parked / stopped |
| `exception` | Xe đứng yên trong vùng cấm | none / bus_stop / red_light / congestion |
| `lane` | Xe, ở các frame mẫu | Chỉ số làn từ trái, hoặc "trên vạch" |
| `violation` | Xe | Loại vi phạm + khoảng frame, hoặc none |

**Nhãn dùng cho:** C (tracker, ReID, thời gian đứng yên), F-Q6, F-Q7, H (vi phạm). Box của lượt này **cũng là nhãn B** cho detector xe.

**Bổ sung cho B:** khoảng 500 frame lấy rải ở các đoạn còn lại, chỉ gán box + class (không ID), để đủ đa dạng.

---

## 3. Lượt 3: làn

**Công cụ:** CVAT, polyline.
**Phạm vi:** lấy mỗi 2 giây một frame trên các đoạn V2, tổng vài trăm frame. Ưu tiên đoạn có biển theo làn.

| Nhãn | Ghi chú |
| --- | --- |
| Polyline từng vạch làn | Kiểu CULane; ghi liền / đứt |
| Số làn cùng chiều và chiều của từng làn | Theo đoạn đường; ghi làn xe máy nếu có |

**Nhãn dùng cho:** G (độ chính xác làn), Mệnh đề 6 (gán ô ↔ làn).

---

## 4. Lượt 4: crop chữ (crop do script cắt sẵn, người chỉ gõ đáp án)

| Nhãn | Số lượng | Dùng cho |
| --- | --- | --- |
| Số trên biển tốc độ / ô biển ghép | ~250 crop | OCR R1, hiệu chỉnh ngưỡng τ |
| Dòng số trên biển phụ (khung giờ, khoảng cách) | ≥ 100 dòng | R2, so VLM / OCR / bản nháp OCR |
| Dòng chữ tiếng Việt trên biển phụ | 100–200 dòng | R3 |
| Biển số (chỉ khi cần) | Vài trăm | P9 |

Crop lấy từ chính các biển đã gán ở lượt 1, nên không phải tìm lại. **Nhãn dùng cho:** E.

---

## 5. Việc khác

| # | Việc | Ai |
| --- | --- | --- |
| K1 | Xác nhận nhãn v2 của 24 clip RoadBuddy (`data/subset_for_test_v2/`) | Nhân |
| K2 | Gán hai lần 20% số đoạn ở lượt 1 và lượt 2 (người thứ hai không xem nhãn của người thứ nhất), để đo độ đồng thuận | Cả hai |
| K3 | Tra văn bản: định nghĩa dừng / đỗ, ngoại lệ của P.130 / P.131a, định nghĩa ngõ hẻm, thời gian đứng yên tối thiểu | Nhân |
| K4 | Kiểm chứng các entry ontology biển theo làn (`verified: false`) | Nhân |
| K5 | Chia fold **theo đoạn nguồn**, ghi ra file một lần, dùng chung cho mọi thí nghiệm | Nhựt |

---

## 6. Không cần gán tay

- **Kho thực thể cho latent hub (S0):** sinh tự động từ mọi video, không nhãn.
- **Ô biển ghép tổng hợp cho P2:** sinh từ hình vẽ trong QCVN.
- **Episode huấn luyện và cặp counterfactual:** ghép từ thực thể thật, đáp án do ASP tính.

---

## 7. Nếu thiếu thời gian, làm theo thứ tự này

1. V1, V2 (không có video thì không làm được gì).
2. Lượt 1 trên toàn bộ V2.
3. Lượt 2 trên 20 đoạn con.
4. Lượt 4 (crop).
5. Lượt 3 (làn).
6. Phần bổ sung 500 frame cho B; biển số.
