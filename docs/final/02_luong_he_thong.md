# Luồng hệ thống VERDICT: perception nào, làm gì, đưa gì cho VLM và ASP

Nhựt, 22/11/2026 (bản 2). Bản đề xuất để nhóm chốt.

**Phạm vi bài:** một framework đáng tin cậy cho **vùng hiệu lực của biển báo trong giao thông hỗn hợp Việt Nam**, gồm:
1. khái niệm và hình thức hóa;
2. bộ dữ liệu;
3. method baseline dùng **latent communication** giữa perception và VLM.

**Đo tốc độ nằm ngoài phạm vi** (future work), vì không có nguồn tốc độ đáng tin cậy. Biển tốc độ (P.127, P.127b, P.127c) **vẫn được dựng vùng hiệu lực và gán theo làn**, chỉ không kết luận vượt tốc độ.

Liên quan:
- [../research/02_latent_evidence_plan.md](../research/02_latent_evidence_plan.md) (kênh latent);
- [../research/03_perception_review_and_vehicles.md](../research/03_perception_review_and_vehicles.md) (rà soát model, module xe).

---

## 1. Thứ tự quyết định

| # | Quyết định | Phụ thuộc | Trạng thái |
| --- | --- | --- | --- |
| D1 | Đầu ra: kết luận những gì | Không | Đề xuất ở mục 2 |
| D2 | Hợp đồng fact cho ASP | D1 | Đề xuất ở mục 3; `asp/verdict.lp` còn trống |
| D3 | Fact nào do code, head perception hay VLM quyết định | D2 | Đề xuất ở mục 4 |
| **D4** | **Danh sách perception: làm gì, ra gì** | D3 | **Đề xuất ở mục 5** (câu hỏi lần này) |
| D5 | VLM nhận gì cho từng câu hỏi | D3, D4 | Đề xuất ở mục 6 |
| D6 | Hệ quy chiếu, ID chung, kho thực thể | D4 | Mục 7 |
| D7 | Kênh vào VLM (chữ hay latent) | D5 | 02 |
| D8 | Nhãn và đánh giá | D1–D5 | Đối lại 03, mục 4 sau khi chốt |

---

## 2. D1: đầu ra

**Đầu ra 1: vùng hiệu lực.** Với mỗi quy định R:

```text
zone(R, Code, Param, S_start, S_end | open, EndEvent)
lane_rule(R, Lane, Param, VehicleTypes)      % biển ghép: mỗi làn một quy định con
abstain(R, Lý_do)
```

**Đầu ra 2: kết luận tuân thủ** cho xe mình và từng xe khác. Không có vi phạm tốc độ.

| Vi phạm | Xe | Quy định | Fact quyết định |
| --- | --- | --- | --- |
| Đi vào đường cấm | Xe mình | P.101, P.102 | Xe mình đi qua điểm đi vào |
| Dừng / đỗ trong vùng cấm | Xe khác | P.130, P.131a | Xe trong vùng, đứng yên liên tục, đỗ hay dừng, không có ngoại lệ |
| Đi sai làn dành riêng | Xe khác | R.412a–h | Làn của xe, loại xe |
| Đi sai làn theo loại xe | Xe khác | P.127c ("các loại phương tiện phải đi đúng làn đường") | Làn của xe, loại xe, ô ↔ làn |

---

## 3. D2: fact cho ASP

Khoảng cách nhân `s_scale` = 10 (0,1 m). Fact quyết định mà thiếu hoặc độ tin cậy thấp thì ASP sinh `abstain(…, tên_fact)`.

| Predicate | Nghĩa | Dùng cho |
| --- | --- | --- |
| `regulation(R, Code)`, `param(R, K, V)` | Quy định và tham số | Vùng |
| `supp(R, Kind, Value)` | Nghĩa của biển phụ (khoảng cách, giờ, loại xe, hướng) | Vùng |
| `panel(R, I, Value, VehTypes)` | Ô thứ I của biển ghép (đếm từ trái) | Vùng, làn |
| `panel_lane(R, I, L)` / `panel_lane_unknown(R)` | Ô I áp cho làn L | Vùng, làn |
| `applies_to_ego_road(R)` | Biển áp cho phần đường của mình | Vùng |
| `pass_s(R, S)` | Xe mình đi ngang biển tại s | Vùng |
| `event(E, S, Conf)`, `event_kind(E, junction \| alley)` | Sự kiện dọc đường | Vùng |
| `lanes(T, N)`, `lane_dir(T, L, ours \| opposite)` | Số làn và chiều của từng làn tại thời điểm T | Làn |
| `ego_enters(R, T)` | Xe mình đi qua điểm đi vào | Vi phạm |
| `vehicle(V, Class, Conf)` | Xe và loại xe theo `vehicle_types` | Vi phạm |
| `veh_at(V, T, S, Lat)`, `veh_lane(V, T, L)` / `veh_lane_unknown(V, T)` | Vị trí, làn của xe | Vi phạm |
| `veh_stationary(V, T0, T1)` | Đứng yên liên tục, cùng ID | Vi phạm |
| `veh_parked(V)` / `veh_stopped_only(V)` | Đỗ hay chỉ dừng | Vi phạm |
| `exception(V, R, Kind)` | Ngoại lệ: buýt ở trạm, chờ đèn, kẹt xe | Vi phạm |

---

## 4. D3: ai quyết định từng fact

| Loại | Điều kiện | Ai quyết định |
| --- | --- | --- |
| **D** | Tính chính xác được từ đầu ra của các module khác | Code |
| **H** | Có model được huấn luyện đúng cho dữ kiện này | Model đó |
| **I** | Không có head; cần kết hợp ngoại hình với ngữ cảnh hoặc luật | VLM |

### 4.1 Gán ô biển với làn (`panel_lane`)

Theo QCVN 41:2024 (B.27b, B.27c), P.127b / P.127c có thể **đặt bên đường** hoặc treo trên giá long môn / cột cần vươn. Xe chạy trên làn nào thì tuân theo ô của làn đó. Vì vậy:

| Trường hợp | Cách gán | Loại |
| --- | --- | --- |
| Treo trên làn (giá long môn), thấy rõ ô nằm trên làn nào | Chiếu tâm ô xuống mặt đường tại khoảng cách của biển, so với ranh giới làn | D |
| Đặt bên đường, số ô = số làn cùng chiều thấy được | Ô thứ i từ trái ↔ làn thứ i từ trái của phần đường cùng chiều | D |
| Số ô khác số làn; làn xe máy tách bằng vạch liền; làn đang nhập / tách; biển vẽ sơ đồ làn | Cần diễn giải: đọc hình vẽ trên biển, so với làn và mũi tên trên mặt đường | **I (VLM)** |
| Không đủ bằng chứng | `panel_lane_unknown(R)`; mọi kết luận theo làn của R bị từ chối | |

### 4.2 Bảng phân loại

| Fact | Loại | Bên tạo (mục 5) |
| --- | --- | --- |
| `regulation` | H | P1 |
| `param`, `panel` (số) | H | P2 + P3 |
| `panel` (loại xe theo hình) | **I** | VLM |
| `supp` | H (chuỗi) → **I** (nghĩa, khi ngữ pháp không đủ) | P3, VLM |
| `panel_lane` | D hoặc **I** (mục 4.1) | Code / VLM |
| `applies_to_ego_road` | **I** (D khi biển treo trên phần đường của mình) | VLM |
| `pass_s` | D | P1 + P5 |
| `event` | H | P8 |
| `event_kind` | **I** | VLM |
| `lanes`, `lane_dir` | H + D | P6 |
| `ego_enters` | D | P5 |
| `vehicle` | H | P9 |
| `veh_at`, `veh_lane`, `veh_stationary` | D | P9 + P5 + P6 |
| `veh_parked` | **I** | VLM |
| `exception` | **I** | VLM (+ P10) |

---

## 5. D4: các model perception

Mỗi module ghi vào kho thực thể (mục 7) ba loại đầu ra:
- **sym**: ký hiệu kèm xác suất. Code / ASP dùng; nhánh chữ của VLM cũng dùng.
- **geo**: vị trí trên mặt đường, kèm σ.
- **feat**: đặc trưng dày trước head, cho kênh latent.

| # | Module | Model / method | Đầu vào | Đầu ra sym | Đầu ra geo | Đầu ra feat (latent) | Hiện trạng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | Phát hiện + theo dõi biển | YOLO26-M (E1, 82 lớp) + tracker | Frame | Track `S*`: top-k lớp + xác suất, box theo frame, crop tốt nhất | — (geo do P7) | Vector 256 chiều của nhánh phân loại tại anchor, gộp theo track | Có; cần lưu feat; track còn bị tách |
| P2 | **Phân tích cấu trúc biển ghép** | Mới: tách bảng thành ô theo cột / vạch phân cách vẽ trên biển; phân loại nội dung ô (số / hình xe / mũi tên / vạch làn) | Crop biển P.127b/c, R.411, R.412, R.415 và biển phụ | Ô `P*`: thứ tự trái → phải, box trong crop, loại nội dung, số vạch làn vẽ trên biển | Thứ tự ô | RoI trên bản đồ đặc trưng của P1 cho mỗi ô | **Chưa có** |
| P3 | OCR | PP-OCRv6 (phát hiện small; nhận dạng v6 cho số; VietOCR cho chữ tiếng Việt nếu v6 kém) | Crop ô, crop biển phụ | Top-k chuỗi + xác suất; giá trị đã chuẩn hóa theo ngữ pháp (số, giờ, khoảng cách) | — | Ma trận xác suất CTC theo vị trí (với số) | Có bản v4 ngoài pipeline; cần so v4 / v6 |
| P4 | Biển phụ | Detector (bổ sung lớp S.5xx) + ghép với biển chính | Frame | Track `U*`, ghép với `S*` | — | Như P1 | Đang dùng luật thủ công |
| P5 | Hình học đường | MoGe-2 (thông số camera + depth theo mét), Mask2Former Mapillary (phân đoạn), visual odometry | Frame | Mặt đường, phần đường cùng chiều, dải phân cách, lề; dấu hiệu tách chiều | Pose camera, mặt phẳng đường, (s, lateral) của mọi pixel | Bản đồ phân đoạn quanh thực thể (cho P8) | Có, ngoài package |
| P6 | Làn | Vạch kẻ từ P5, khớp trên mặt phẳng đường từng frame, theo dõi qua thời gian (sau này có thể so với lane detector có sẵn) | Phân đoạn + depth | `L*`: số làn, ranh giới, loại vạch (liền / đứt), chiều của làn, làn của xe mình; mũi tên trên mặt đường | Ranh giới làn trong hệ đường | Hình dạng làn | Có bản đầu trong script vẽ video; làn cong chưa có |
| P7 | Vị trí biển so với đường | Depth tại box biển + P5 | Track biển, depth | Kiểu đặt (bên phải, bên trái, giải phân cách, treo trên làn), hướng mặt biển | s khi xe đi ngang biển, lateral của biển | — | Chưa có (đang lấy s ở frame cuối của track) |
| P8 | Nút giao / ngõ hẻm | Mới: phát hiện chỗ ranh giới phần đường bị hở (từ P5), kèm vạch dừng, vạch người đi bộ, đèn | Chuỗi bản đồ P5 | `E*`: có sự kiện, bên nào, độ rộng chỗ mở, có vạch dừng / đèn | s của sự kiện | Đặc trưng ảnh quanh sự kiện | **Chưa có** (code là khung) |
| P9 | Xe (giao thông hỗn hợp) | Detector theo lớp ontology (thử YOLO COCO trước, fine-tune nếu đo thấy kém) + ghép người lái với xe + tracker trong hệ thế giới + ReID ngoại hình (03, mục 3) | Frame, P5, P6 | `V*`: xác suất lớp, box, cờ bị che | (s, lateral) theo thời gian, xác suất làn, các khoảng đứng yên | Vector của head detector + vector ReID | Có YOLO11m + ByteTrack ngoài package; chưa đủ |
| P10 | Ngữ cảnh cho ngoại lệ | Đèn giao thông và trạng thái đèn; biển / vạch trạm buýt; hàng xe phía trước (từ P9) | Frame | Trạng thái đèn, có trạm buýt, kẹt xe | s | — | Chưa có |

**Ngoài phạm vi:**
- Tốc độ xe khác và tốc độ xe mình.
- Telemetry chỉ còn vai trò tùy chọn: kiểm tra chéo quãng đường khi video có dải chữ.

**Thang đo của trục s phải chốt (D6).** Visual odometry đang lấy độ dài bước từ tốc độ đọc trên video. Nếu không dùng nguồn tốc độ nữa, thang đo lấy từ **depth theo mét của MoGe**: khoảng cách tới các điểm tĩnh được theo dõi giữa hai frame. Cần đo lại sai số so với GPS trên 14 clip đã có.

---

## 6. D5: VLM nhận gì cho từng câu hỏi

VLM chỉ trả lời câu hỏi loại I. Mỗi câu hỏi có đầu ra cố định (JSON có ID) và một bộ bằng chứng cố định từ các module:

| Câu hỏi | Đầu ra | Bằng chứng (sym + geo; feat khi dùng latent) | Ảnh crop |
| --- | --- | --- | --- |
| Q1. Ô nào áp cho làn nào (khi mục 4.1 không quyết định được) | `panel_lane(R, I, L)` hoặc unknown | P2 (ô, thứ tự, sơ đồ làn vẽ trên biển), P6 (số làn, chiều, vạch liền / đứt, mũi tên), P7 (kiểu đặt biển) | Crop biển; frame có làn rõ |
| Q2. Loại xe trên từng ô | `panel(R, I, _, VehTypes)` | P2 (ô), P3 (số) | Crop từng ô |
| Q3. Nghĩa của biển phụ | `supp(R, Kind, Value)` | P3 (chuỗi top-k), P4 (ghép với biển nào) | Crop biển phụ |
| Q4. Biển có áp cho đường của mình | true / false / unknown | P1, P7 (kiểu đặt, hướng mặt biển), P5 (phần đường, nhánh rẽ gần biển), P6 | Crop biển; frame |
| Q5. Nút giao hay ngõ hẻm | `event_kind` | P8 (độ rộng chỗ mở, vạch dừng, đèn), P5 | Frame quanh sự kiện |
| Q6. Đỗ hay chỉ dừng | `veh_parked` / `veh_stopped_only` | P9 (thời gian đứng yên, khoảng cách tới lề, làn, loại xe) | Crop xe |
| Q7. Ngoại lệ | `exception(V, R, Kind)` | P10 (đèn, trạm buýt, kẹt xe), P9 | Frame quanh xe |

**Kênh latent (02) áp vào đúng cột "bằng chứng" của bảng này.** Nhánh chữ đưa sym + geo dạng chữ (có xác suất). Nhánh latent đưa thêm feat của các thực thể trong cột đó.

---

## 7. D6: hệ quy chiếu, ID, kho thực thể

| Thứ | Định nghĩa |
| --- | --- |
| Thời gian | Chỉ số frame gốc; t = frame / fps |
| Trục s | Quãng đường xe mình đi, từ VO với thang đo từ depth (mục 5), kèm σ |
| Hệ thế giới | (X, Z) trên mặt đất, gốc ở camera tại frame 0 |
| ID | `S` biển, `P` ô, `U` biển phụ, `E` sự kiện, `L` làn, `V` xe; duy nhất trong video |

Mỗi thực thể trong kho có: `id`, `type`, `source` (module, phiên bản), `frames`, `sym`, `geo`, `feat_ref`, `crops`.
- Fact loại D và H sinh từ kho bằng code.
- Fact loại I sinh bởi VLM, qua validator.

```text
P1 biển ─┐
P2 ô ────┤
P3 OCR ──┤
P4 phụ ──┤                            ┌─ fact loại D, H (code) ─────────────────────────▶┐
P5 đường ┼──▶ kho thực thể ──────────┤                                                   ASP ──▶ vùng hiệu lực + quy định theo làn
P6 làn ──┤   (ID, frame, s, sym,      └─ câu hỏi Q1–Q7 + bằng chứng (chữ / latent) ─▶ VLM ─┘      + kết luận tuân thủ + từ chối có lý do
P7 vị trí┤    geo, feat, crop)                                    (qua validator)
P8 nút ──┤
P9 xe ───┤
P10 ngữ cảnh
```

---

## 8. Ví dụ: P.127c đặt bên đường, xe máy đi sai làn

| Bước | Fact | Loại | Bên tạo |
| --- | --- | --- | --- |
| 1 | `regulation(R2, "P.127c")` | H | P1 |
| 2 | Ba ô `P1`, `P2`, `P3` (trái → phải) | H | P2 |
| 3 | `panel(R2, 1, 80, [car])`, `panel(R2, 2, 60, [truck, bus])`, `panel(R2, 3, 50, [motorbike])` | H (số, P3) + I (loại xe, Q2) | P3, VLM |
| 4 | Biển đặt bên phải; phần đường cùng chiều có 3 làn | H + D | P7, P6 |
| 5 | Số ô = số làn, nên `panel_lane(R2, i, i)` | D | Code (mục 4.1) |
| 6 | Vùng R2 từ `pass_s` tới nút giao kế tiếp | D + H | ASP, P8 |
| 7 | `vehicle(V9, motorbike)`, `veh_lane(V9, t, 1)` liên tục trong vùng | H + D | P9, P6 |
| 8 | Xe máy ở làn 1, mà làn 1 chỉ cho ô tô con: `violation(V9, R2, …)` | | ASP |

Nếu ở bước 4 chỉ thấy 2 làn, thì bước 5 chuyển thành Q1 cho VLM. Nếu VLM cũng không quyết định được thì ASP trả `abstain(V9, R2, panel_lane)`.

---

## 9. Cần chốt

1. **D1:** bốn loại vi phạm ở mục 2; tốc độ là future work.
2. **D2 / D3:**
   - các predicate (mục 3);
   - quy tắc gán ô ↔ làn (mục 4.1);
   - danh sách câu hỏi cho VLM Q1–Q7.
3. **D4:**
   - 10 module ở mục 5;
   - hai module mới phải xây: **P2** (phân tích biển ghép) và **P8** (nút giao / ngõ hẻm);
   - P7 và P10 cũng chưa có.
4. **D6:** thang đo trục s từ depth thay cho tốc độ.

Sau khi chốt: viết `verdict.lp`, đưa các module về thành stage có test theo thứ tự P5 → P6 → P1 / P7 → P3 → P2 → P9 → P8 → P10, rồi tới VLM và kênh latent.
