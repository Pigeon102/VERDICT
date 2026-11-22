# Rà soát perception, OCR, module xe cho giao thông hỗn hợp, và danh sách dữ liệu cần

> **Đã gộp vào [docs/final](../final/README.md) (23/11/2026).** File này là bản nháp trước đó; chỗ nào khác với docs/final thì docs/final đúng (ví dụ: OCR lai, encoder theo thực thể trong latent hub).

Nhựt, 22/11/2026. Bản để review. Chưa viết code mới, chưa chạy gì mới.

Tài liệu gồm bốn phần:
1. Rà soát từng model đang dùng: chạy ở đâu, hiện thực thế nào, có vấn đề gì (mục 1).
2. OCR: chuyển sang PP-OCRv6 và cách kiểm chứng (mục 2).
3. Method cho module xe: phát hiện, cấp ID qua che khuất, giao thông hỗn hợp (mục 3).
4. Dữ liệu cần, đã có và còn thiếu (mục 4).

Liên quan: [02_latent_evidence_plan.md](02_latent_evidence_plan.md) (kênh latent).

---

## 1. Rà soát các model trong pipeline

### 1.1 Bảng tổng hợp

| Bước | Model / thuật toán | Code ở đâu | Hiện thực | Vấn đề |
| --- | --- | --- | --- | --- |
| Phát hiện + theo dõi biển | YOLO26-M (E1, 82 lớp) + ByteTrack | `src/verdict/perception/detect_track.py` | `model.track(..., tracker="bytetrack.yaml", persist=True)`; nối track cùng lớp nếu cách ≤ 2 frame và tâm box dịch < 0,25 chiều rộng ảnh | ByteTrack chỉ dùng chuyển động, không dùng ngoại hình; một biển bị tách thành nhiều track (82 → 166 ở E3) |
| Ứng viên biển phụ | Luật thủ công (vùng ngay dưới biển, điểm "bảng sáng có nét tối") | `supp_candidates.py` | Detector chưa có lớp S.5xx | Không phải model; độ chính xác chưa đo |
| Chọn crop, ghép biển chính + phụ | Luật (diện tích × độ tin cậy × độ nét; chồng lấn hình học) | `crop_select.py`, `grouping.py` | | |
| OCR biển phụ | VietOCR `vgg_transformer` | `perception/ocr.py`, cấu hình `ocr.engine` | Có ngữ pháp S.508 (`ocr_grammar.py`) | Một engine riêng, khác với engine đọc số |
| OCR số tốc độ | RapidOCR (PP-OCRv4, ONNX) | `scripts/read_speed_crops.py` | Chỉ lấy phần trong viền đỏ; bỏ phiếu giữa các crop | **Nằm ngoài pipeline**, chạy tay rồi ghi `speeds.json` |
| Telemetry (tốc độ, giờ) | RapidOCR (PP-OCRv4) | `scripts/read_telemetry.py` | OCR dải dưới khung hình 2 lần mỗi giây | **Nằm ngoài pipeline** |
| Trục s của xe mình | `constant_speed` (8 m/s) | `geometry/ego_s.py`, mọi config thí nghiệm | `vo_depth` và `ground_plane` vẫn là TODO | **s trong pipeline là giá trị giả.** Telemetry (E5) và VO (`zone_map.py`) có nhưng chưa nối vào bước `ego_s` |
| Sự kiện nút giao / ngõ hẻm | Chưa có model | `events/intersection.py`, `events/features.py` | `features.extract` báo `NotImplementedError` | **Pipeline chưa sinh sự kiện nút giao nào**; điểm kết thúc chỉ đến từ biển cùng họ và hết video |
| VLM | Qwen3.5-4B qua vLLM (Kaggle T4) | `mllm/` | Schema JSON, có bảng mã biển (code glossary) | `pipeline.yaml` vẫn ghi `model: TBD` |
| Validator, ASP | Ontology + clingo | `validator/`, `reasoning/` | 48 test | |
| Depth, thông số camera | MoGe-2 | Notebook Kaggle `verdict-geo-maps` | Cứ 3 frame lấy 1 | **Nằm ngoài package** |
| Phân đoạn mặt đường | Mask2Former (Mapillary) | Notebook Kaggle | Như trên | Như trên |
| Quỹ đạo xe mình | ORB + essential matrix, độ dài bước lấy từ tốc độ overlay | `geometry/zone_map.py` | Có trong package; chỉ script vẽ video gọi tới | Không phải bước của pipeline |
| Làn | RANSAC theo frame trên mặt phẳng đường | `scripts/render_zone_video.py` (`GeoClip`) | | **Nằm trong script vẽ video** |
| Xe | YOLO11m (COCO: car, motorcycle, bus, truck) + ByteTrack | `scratchpad/kaggle/kernel_geo/verdict_geo_maps.py` | `imgsz=1280`, `conf=0.3`, **chỉ trên frame đã lấy mẫu (1/3)** | Xem 1.2 |

### 1.2 Kết luận rà soát

1. **Trục s là giả.** Các con số E3 / E4 (vùng đúng 27/30, quyết định kết thúc đúng 26/27) được tính trên s = 8 m/s × t. Những con số đó vẫn đúng vì chỉ chấm mã biển và trạng thái kết thúc, không chấm mét. Nhưng mọi metric bằng mét (sai số điểm bắt đầu / kết thúc, Zone IoU) **chưa tính được** cho tới khi nối telemetry / VO vào bước `ego_s`.
2. **Chưa có sự kiện nút giao.** Đây là phần cốt lõi của V1 (ngõ hẻm theo Điều 26.9) nhưng mới chỉ có khung code.
3. **Nhiều phần quan trọng nằm ngoài package:** OCR số, telemetry, depth, phân đoạn, làn, xe. Mỗi phần chạy bằng script hoặc notebook riêng, không có test, không theo cấu trúc stage. Muốn bảo đảm đúng như yêu cầu (mỗi phần hoàn chỉnh trước khi sang phần sau), các phần này phải được đưa về thành stage có test trước khi xây thêm.
4. **Module xe hiện tại không đủ cho bài toán:**
   - Lớp COCO không khớp với `vehicle_types` của ontology (không có ô tô khách, xe đạp, xe ba bánh; người lái xe máy là một đối tượng `person` riêng).
   - ByteTrack mô hình hóa chuyển động trong **mặt phẳng ảnh**, trong khi camera đang chạy. Chuyển động của xe mình trở thành gia tốc không được mô hình hóa.
   - ByteTrack không có ngoại hình: track mất quá `track_buffer` (30 lần cập nhật, tức khoảng 9 s ở 1/3 frame) thì xe quay lại nhận ID mới.
   - Chạy trên 1/3 số frame làm việc ghép giữa các frame khó hơn.

---

## 2. OCR: chuyển sang PP-OCRv6

### 2.1 Thông tin đã kiểm tra

- **Phát hành** 11/06/2026, là mặc định từ PaddleOCR 3.7.0. Có ba bản tiny / small / medium (1,5M–34,5M tham số); backbone PPLCNetV4; bộ nhận dạng dùng EncoderWithLightSVTR.
- **Theo benchmark nội bộ của PaddleOCR**, bản medium nhận dạng đúng 83,2%, hơn PP-OCRv5_server 5,1 điểm, và nhanh hơn khoảng 5,2 lần trên CPU. Đây là số của chính tác giả, chưa có đánh giá độc lập.
- **Một model cho 50 ngôn ngữ.** Danh sách ngôn ngữ của RapidOCR cho PP-OCRv6 có tiếng Việt (`vi`). Backend onnxruntime của RapidOCR hỗ trợ v4, v5 và v6.
- **Môi trường hiện tại** đang dùng `rapidocr-onnxruntime` 1.4.4, bản cũ đi kèm PP-OCRv4. Muốn dùng v6 phải nâng lên gói `rapidocr` mới.

### 2.2 Có hợp với method không

- **Có thể dùng chung một engine** cho số tốc độ, dải telemetry, và chữ tiếng Việt trên biển phụ (thay VietOCR). Pipeline sẽ gọn hơn.
- **Kênh latent (02, mục 3.2) cần đầu ra dạng ma trận xác suất CTC theo vị trí** (T × kích thước từ điển). Phải kiểm tra đầu ra của bộ nhận dạng v6 bản ONNX: nếu vẫn là softmax (B, T, C) với giải mã CTC thì định nghĩa P̃ giữ nguyên, chỉ đổi chỉ số cột theo từ điển mới. Nếu không phải CTC thì phải định nghĩa lại P̃ trước khi đi tiếp.

### 2.3 Kiểm chứng trước khi đổi

Không đổi vì benchmark của tác giả. Chạy v4 (đang dùng), v6 small và v6 medium trên **cùng các crop của mình**, có đáp án do người gõ:

| Tập | Hiện có | Metric |
| --- | --- | --- |
| Số trên biển P.127 | 8 biển trong 24 clip (cần thêm, mục 4) | Đúng cả chuỗi |
| Dải telemetry | 21 clip đọc được | Đúng từng trường (tốc độ, giờ, GPS) |
| Chữ tiếng Việt trên biển phụ | Rất ít | CER, đúng cả chuỗi |

Kèm thời gian chạy trên CPU và trên T4.

**Phương án lai nếu v6 đọc tiếng Việt không tốt.** Danh sách của RapidOCR có `vi`, nhưng chất lượng dấu tiếng Việt trên biển phụ phải đo, không suy ra từ danh sách.
- Nếu bộ nhận dạng v6 thua VietOCR trên tập chữ tiếng Việt, dùng kiến trúc lai: **phát hiện chữ bằng PP-OCRv6 small** (nhanh), **nhận dạng bằng VietOCR**.
- **Số tốc độ và dải telemetry vẫn dùng bộ nhận dạng v6**, vì chữ số không phụ thuộc ngôn ngữ, và bộ nhận dạng CTC cho được ma trận xác suất theo vị trí mà kênh latent cần.
- VietOCR (`vgg_transformer`) là decoder tự hồi quy, không phải CTC. Nếu chữ biển phụ đưa vào kênh latent thì phải dùng xác suất từng bước của decoder (beam top-k), và định nghĩa riêng phần này trong 02.
- **Kiểm tra cho phương án lai:** box chữ của v6 small phải phủ đúng các dòng chữ trên biển phụ (so với box người vẽ, IoU), và VietOCR trên crop từ box của v6 phải đọc đúng không kém VietOCR trên crop người cắt. Chọn bản tốt nhất trên **dữ liệu của mình**; nếu hòa thì chọn bản nhanh hơn.

Ngoài ra có hai kiểm tra đúng-sai:
- Giải mã CTC greedy trên ma trận xác suất phải bằng chuỗi engine trả ra.
- Phiên bản model và checksum được ghi vào log của mỗi lần chạy.

---

## 3. Module xe: phát hiện, cấp ID qua che khuất, giao thông hỗn hợp

### 3.1 Yêu cầu, suy ra từ các luật cần kiểm

| Luật | Module xe phải cho | Hệ quả |
| --- | --- | --- |
| Dừng / đỗ trong vùng cấm (P.130, P.131a) | **Thời gian đứng yên** của từng xe | Xe bị che rồi hiện lại **phải giữ ID**, nếu không thời gian đứng yên bị cắt ngắn và kết luận sai |
| Sai làn dành riêng (R.412) | Loại xe theo `vehicle_types`; làn của xe | Lớp phải khớp ontology; gán làn phải có xác suất |
| Tốc độ theo loại xe (P.127c) | Loại xe | Như trên |
| Mọi luật | Vị trí xe trên mặt đường (s, lateral) | Điểm tiếp đất đáng tin; biết khi nào không đáng tin |

### 3.2 Phân loại xe theo ontology

- **Lớp:** car, coach, bus, truck, motorbike, bicycle (khớp `vehicle_types` của ontology), thêm `other_vehicle` (xe ba bánh, xe kéo) và `pedestrian`.
- **Ghép người lái với xe máy / xe đạp thành một thực thể.** Một box `person` được ghép vào box xe máy nếu:
  - điểm giữa cạnh dưới của người nằm trong nửa trên của box xe;
  - IoA(người, xe mở rộng lên trên) > θ.

  Thực thể ghép có điểm tiếp đất lấy từ cạnh dưới của box xe, và giữ số người trên xe (dùng cho luật sau này). Có test đơn vị trên các box dựng tay.
- **Kiểm tra trước, không giả định.** Chạy YOLO11m COCO (đã có) trên các frame dashcam có nhãn (mục 4, mục B). Đo recall từng lớp theo khoảng cách và mức che. Chỉ fine-tune detector nếu recall xe máy trong phạm vi đánh giá thấp hơn ngưỡng chốt trước.
- **Phạm vi đánh giá:** chỉ các xe trong khoảng 40 m, vì xa hơn thì depth từ một ảnh không đủ tin để gán vùng / làn. Ngưỡng này được chốt và ghi lại.

### 3.3 Theo dõi trong hệ tọa độ thế giới (đề xuất chính)

**Ý tưởng.** Mình đã có pose camera ở mọi frame (visual odometry, scale từ tốc độ overlay) và depth theo mét. Vì vậy có thể theo dõi xe **trên mặt đất trong hệ tọa độ thế giới**, thay vì trong mặt phẳng ảnh.

| Tracker | Chuyển động của xe mình được xử lý thế nào |
| --- | --- |
| ByteTrack | Không xử lý; trở thành nhiễu trong Kalman ảnh |
| BoT-SORT, Deep OC-SORT | Bù bằng một phép biến đổi ảnh toàn cục (homography / affine). Giả định cảnh phẳng hoặc ở xa; **sai với xe ở gần**, nơi thị sai lớn |
| Đề xuất | Bị loại bỏ hoàn toàn nhờ pose 3D + depth. Một xe đỗ có vị trí thế giới **không đổi**, dù camera đang chạy |

**Mô hình.**
- **Trạng thái của track i:** x_i = (X, Z, Ẋ, Ż) trên mặt đất trong hệ thế giới (m, m/s).
  - Kèm phân phối lớp, kho ngoại hình (trung bình trượt EMA + K mẫu), và giả thuyết biển số {chuỗi: xác suất}.
- **Quan sát:** điểm tiếp đất g_d = điểm giữa cạnh dưới box, chiếu ngược bằng depth, K_t, R_t, C_t.
  - Hiệp phương sai Σ_d tăng theo khoảng cách: dọc σ_Z ≈ c·Z; ngang σ_X ≈ σ_px·Z/f.
  - Nếu cạnh dưới box bị xe khác che (cạnh dưới chạm box khác), Σ_d được phóng to và quan sát được đánh dấu "không đáng tin".
- **Dự đoán:** vận tốc hằng số trong hệ thế giới. Nhiễu quá trình Q theo lớp: xe máy có gia tốc ngang lớn hơn ô tô.
- **Ghép mỗi frame (theo tầng, như ByteTrack nhưng trong hệ thế giới):**
  1. Detection độ tin cậy cao ↔ track đang hoạt động. Chi phí = khoảng cách Mahalanobis² (cổng χ²₂ ở mức 0,99, tức 9,21) + w·(1 − cosine ngoại hình) + phạt khác lớp. Giải bằng Hungarian.
  2. Detection độ tin cậy thấp ↔ track còn lại, chỉ dùng chuyển động.
  3. Detection chưa ghép ↔ **track đã mất** (mất chưa quá T_lost). Hiệp phương sai dự đoán đã tăng theo thời gian mất (P + kQ). Ngưỡng ngoại hình chặt hơn. Có ràng buộc biển số (mục 3.4).
  4. Detection độ tin cậy cao còn lại tạo track mới, ở trạng thái thử cho tới khi được ghép đủ n lần.
- **Xe rời khỏi khung hình** (xe mình đã vượt qua) vẫn giữ vị trí thế giới. Nếu xe mình chậm lại và chiếc xe đó quay lại khung hình, nó được ghép lại theo bước 3.

**Tính chất kiểm chứng được bằng mô phỏng (đáp án biết trước).**

**Mệnh đề 2.** Giả sử:
- detection hoàn hảo;
- hình học không nhiễu;
- mọi xe chuyển động với vận tốc hằng số;
- không có hai xe trong cùng cổng ghép.

Khi đó tracker **không đổi ID** với mọi đoạn che khuất dài ≤ T_lost.

*Lý do:* dự đoán vận tốc hằng số trùng vị trí thật, nên detection thật nằm trong cổng, và chỉ mình nó nằm trong cổng.

Mệnh đề này cho một test chính xác cho code. Khi thêm nhiễu, cùng bộ mô phỏng cho ra đường cong (số lần đổi ID theo mức nhiễu và độ dài che khuất). Đường cong này dùng để chọn T_lost và ngưỡng cổng **trước khi** chạy trên dữ liệu thật.

**Vì sao trường hợp xe đỗ lại dễ nhất.** Xe đứng yên có Ẋ = Ż = 0 và Q nhỏ, nên cổng ghép không nở ra theo thời gian mất. Đây đúng là trường hợp luật dừng / đỗ cần, vì vậy method có lợi thế lớn nhất ở chỗ bài toán cần nhất.

### 3.4 Biển số: bằng chứng ID mạnh nhưng thưa

- Chỉ đọc khi box xe đủ lớn (ngưỡng chiều cao chốt sau khi đo):
  - phát hiện vùng biển số trong crop xe;
  - đọc bằng PP-OCRv6;
  - lọc theo ngữ pháp biển số Việt Nam (ô tô một dòng và hai dòng, xe máy hai dòng) để có xác suất.
- Mỗi track tích lũy các giả thuyết biển số.
- **Ràng buộc khi ghép:**
  - hai track có cùng chuỗi biển số với xác suất cao thì **được ghép** dù vượt cổng chuyển động;
  - khác chuỗi, cả hai có xác suất cao, thì **cấm ghép**.
- Không đọc được biển số thì tracker vẫn chạy bằng chuyển động thế giới + ngoại hình (yêu cầu "không có biển số vẫn biết").
- Có test đơn vị cho logic ràng buộc. Có đo tỉ lệ track đọc được biển số; tỉ lệ này dự kiến thấp ở xe máy.

### 3.5 Ngoại hình (ReID)

- **Xe máy:** ngoại hình chủ yếu là người lái (áo, mũ), nên model ReID cho ô tô (huấn luyện trên VeRi-776) có thể không hợp. Ứng viên:
  - ReID ô tô;
  - ReID người (OSNet);
  - đặc trưng lấy thẳng từ detector, không thêm mạng.
- **Chọn bằng thí nghiệm nhỏ** trên các cặp "cùng xe / khác xe" quanh đoạn che khuất có nhãn (mục 4, mục C). Metric: AUC, rank-1, tách xe máy và ô tô. Không chọn theo giả định.

### 3.6 Gán làn có xác suất

- Ground point g ~ N(μ, Σ) so với ranh giới làn của frame đó cho P(làn = j).
- Nếu max_j P < 0,8 thì làn = không xác định. Khi đó ASP **từ chối** kết luận các luật cần làn.
- Xe máy hay chạy trên vạch, nên trường hợp này phải được xử lý rõ, không ép vào một làn.

### 3.7 Kiểm tra code đúng (đáp án biết trước)

| # | Kiểm tra | Đạt khi |
| --- | --- | --- |
| V1 | Chiếu điểm 3D vào ảnh rồi chiếu ngược (với depth đúng) | Trùng điểm gốc, sai lệch < 1e-6 |
| V2 | Mô phỏng theo Mệnh đề 2: quỹ đạo camera và xe biết trước, có các đoạn che | **0 lần đổi ID**, đúng thời gian đứng yên |
| V3 | Chế độ "ảnh + chỉ chuyển động" của tracker mới, so với ByteTrack của ultralytics trên **cùng detection** | Cùng ID (chứng minh phần ghép theo tầng hiện thực đúng) |
| V4 | Logic biển số: các trường hợp được ghép / bị cấm / không có biển số | Đúng mọi trường hợp |
| V5 | Ghép người lái với xe trên box dựng tay | Đúng mọi trường hợp |
| V6 | Xe đỗ thật trong 24 clip: độ lệch chuẩn của vị trí thế giới trên cả track | Nhỏ hơn mức nhiễu depth dự kiến (kiểm tra thực tế, không phải đáp án chính xác) |

### 3.8 Đánh giá trên dữ liệu thật

- **Metric:**
  - HOTA, IDF1, số lần đổi ID;
  - **ghép lại đúng sau che khuất** (trên các sự kiện che có nhãn);
  - sai số thời gian đứng yên;
  - mọi metric tách xe máy và ô tô.
- **So sánh trên cùng detection:**
  - ByteTrack (đang dùng);
  - BoT-SORT có ReID;
  - Deep OC-SORT;
  - tracker trong hệ thế giới; bản không có ngoại hình; bản không có biển số.

---

## 4. Dữ liệu: cần gì, đã có gì, thiếu gì

**Nguyên tắc:** gán nhãn **cùng một bộ đoạn video** cho mọi loại nhãn, để mỗi đoạn dùng được cho vùng hiệu lực, xe, vi phạm và latent cùng lúc.

**Cỡ mẫu:** một tỉ lệ đúng quanh 80%, đo trên 250 mẫu, có khoảng tin cậy 95% là ±5 điểm. Đây là lý do nhiều mục dưới lấy mốc vài trăm.

| # | Loại nhãn | Dùng cho | Đã có | Còn thiếu | Quy mô tối thiểu đề xuất |
| --- | --- | --- | --- | --- | --- |
| A | Vùng hiệu lực trên **video dài**: frame xe đi ngang biển, điểm kết thúc, sự kiện nút giao / ngõ hẻm | So sánh phương pháp (RQ2), detector nút giao | 24 clip RoadBuddy ngắn (nhãn mô hình đề xuất, chờ xác nhận) | **Toàn bộ video dài** | 20–30 đoạn, mỗi đoạn vài phút |
| B | Box xe theo lớp ontology (có người lái ghép), mức che | Kiểm tra / fine-tune detector xe | Không có | **Toàn bộ** | Khoảng 1.000–2.000 frame dashcam lấy rải trên các đoạn của A, ngày / đêm, đường đông xe máy |
| C | ID xe qua thời gian (MOT), có đánh dấu sự kiện che khuất | Tracker, ReID, thời gian đứng yên | Không có | **Toàn bộ** | 20–30 đoạn 10–20 s; vài trăm sự kiện che khuất |
| D | Biển số: box + chuỗi | Phát hiện và đọc biển số | Không có | Toàn bộ; xem trước bộ dữ liệu biển số Việt Nam công khai và giấy phép | Vài trăm biển số từ video của mình để kiểm tra |
| E | Crop có đáp án chữ: số tốc độ, chữ biển phụ, dải telemetry | So OCR v4 / v6; latent F1 | 8 biển P.127; 21 clip telemetry | Chữ biển phụ; thêm số tốc độ | Khoảng 250 crop số, 100–200 crop chữ |
| F | Nhãn mức thực thể cho latent: hình loại xe trên ô P.127c, biển hướng về đường mình, xe đỗ hay dừng | Kiểm tra C1 của 02 | Gần như không có | **Toàn bộ** | Khoảng 250 thực thể mỗi dữ kiện, ít nhất 2 dữ kiện |
| G | Làn: đường làn kiểu CULane trên frame | Độ chính xác làn | Không có | Toàn bộ | Vài trăm frame từ các đoạn của A |
| H | Vi phạm theo từng xe: đứng yên trong vùng, sai làn dành riêng | Thí nghiệm vi phạm (V8) | Không có | Toàn bộ | Trên các đoạn của A và C |
| I | Video nguồn | Mọi thứ | 24 clip trong repo | **315 video vòng 2 không có trong repo local**; chưa có đoạn YouTube dài | Cần vị trí lưu và quyền truy cập |

**Thứ tự gán nhãn đề xuất**, sao cho mỗi lượt xem dùng được nhiều nhất:
1. Chọn các đoạn của A.
2. Trên cùng các đoạn đó, trong một lượt xem: sự kiện (A), ID xe và sự kiện che khuất (C), xe đứng yên và vi phạm (H).
3. Lấy mẫu frame cho B và G.
4. Crop cho E và F.

---

## 5. Việc làm, theo thứ tự (không ước lượng ngày)

Mỗi bước chỉ bắt đầu khi bước trước qua hết kiểm tra.

1. **Đưa các phần đang nằm ngoài package về thành stage có test:**
   - telemetry vào `ego_s` (thay `constant_speed`);
   - OCR số;
   - depth / phân đoạn (đọc file `.npz`);
   - VO;
   - làn;
   - xe.

   Kiểm tra: kết quả của stage bằng kết quả của script cũ trên 24 clip.
2. **OCR:** so v4 / v6 (mục 2.3); kiểm tra đầu ra CTC; chốt engine.
3. **Module xe, phần không cần nhãn:** V1, V2, V4, V5 (mô phỏng và test đơn vị); V3 (khớp ByteTrack).
4. **Có nhãn B / C:** đo detector COCO, quyết định có fine-tune hay không; chọn ReID; V6; đánh giá 3.8.
5. **Detector nút giao / ngõ hẻm** (cần nhãn A).
6. **Phần latent** theo [02_latent_evidence_plan.md](02_latent_evidence_plan.md); kiểm tra C1 cần nhãn F.

---

## Nguồn

- PP-OCRv6: [Hugging Face blog](https://huggingface.co/blog/PaddlePaddle/pp-ocrv6), [tài liệu PaddleOCR](https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv6/PP-OCRv6.html), [lịch sử phát hành](https://paddleocr.dev/releases), [danh sách ngôn ngữ trong Docling / RapidOCR](https://docling-project.github.io/docling/concepts/OCR_native/), [các engine OCR trong Docling](https://docling-project.github.io/docling/concepts/OCR/)
- Tracker: [BoT-SORT](https://arxiv.org/pdf/2206.14651), [Deep OC-SORT](https://huggingface.co/papers/2302.11813.md), [khảo sát MOT 2025](https://arxiv.org/pdf/2506.13457), [che khuất dài hạn, 2026](https://arxiv.org/pdf/2609.17427)
- Dữ liệu Việt Nam: [bộ CCTV Đà Nẵng, 2026](https://www.techscience.com/cmc/v88n1/67301) (camera cố định, chỉ phát hiện, không theo dõi)
