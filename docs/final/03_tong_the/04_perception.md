<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 4). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="perception" class="section tab" hidden="">

## Perception: từng model, kiến trúc, đầu vào, đầu ra

Mỗi module ghi ba thứ vào kho: **sym** (ký hiệu kèm xác suất), **geo** (vị trí trên mặt đường), **feat** (tensor trước head, cho latent hub). Kích thước tensor ghi ở đây đã kiểm tra trực tiếp trên model thật, trừ chỗ ghi "kiểm ở P0".

### Tổng hợp

<div class="tbl">

| \# | Module | Model | Fact tạo ra | Hiện trạng |
|----|----|----|----|----|
| P1 | Biển | YOLO26-M (E1) + tracker hệ thế giới | regulation, end_sign, same_family | <span class="pill p-part">có, cần tap feat + đổi tracker</span> |
| P2 | Biển ghép | Mới: nắn phẳng + tách cột + phân loại nội dung ô | panel (cấu trúc) | <span class="pill p-miss">chưa có</span> |
| P3 | OCR | PP-OCRv6 small det; v6 rec + giải mã MAP theo ngữ pháp cho số; VietOCR cho chữ tiếng Việt | param, panel (số), supp (chuỗi) | <span class="pill p-part">có v4 / VietOCR</span> |
| P4 | Biển phụ | Detector 1 lớp "biển phụ" + ghép | supp (vị trí, ghép) | <span class="pill p-part">luật thủ công</span> |
| P5 | Hình học đường | MoGe-2 ViT-L, Mask2Former Swin-L, VO | s, pose, mặt đường | <span class="pill p-part">có, ngoài package</span> |
| P6 | Làn | Khớp vạch trên mặt đất, bản đồ làn theo s | lanes, lane_dir, veh_lane | <span class="pill p-part">bản đầu</span> |
| P7 | Vị trí, hướng biển | Hình học trên điểm 3D + pháp tuyến MoGe + lớp Mapillary | pass_s, applies_to_ego_road (D) | <span class="pill p-miss">chưa có</span> |
| P8 | Nút giao / ngõ hẻm | Mới: phát hiện chỗ mở của phần đường trên hệ s | event | <span class="pill p-miss">chưa có</span> |
| P9 | Xe | YOLO11m (COCO) hoặc fine-tune + ghép người lái + tracker W + ReID | vehicle, veh_at, veh_lane, veh_stationary | <span class="pill p-part">YOLO11m + ByteTrack trong notebook</span> |
| P10 | Ngữ cảnh | Lớp của P1 (đèn, trạm buýt) + thống kê P9 | bằng chứng cho Q7 | <span class="pill p-miss">chưa có</span> |

</div>

### P1. Phát hiện và theo dõi biển

<div class="grid2">

<div class="card">

#### Kiến trúc (đã kiểm tra)

- YOLO26-M, checkpoint `checkpoints/e1_yolo26m_best.pt`, 82 lớp.
- Checkpoint có cả nhánh một-đối-một (`one2one_cv3`), nhưng ultralytics 8.3.183 chạy với `end2end=False`: suy luận dùng nhánh `cv2` / `cv3` rồi NMS. Đã kiểm trên frame thật. Cần kiểm K1.3: đường suy luận này có cho lại mAP của E1 không.
- Đầu vào head ở ảnh 640:
  - P3 `(256, 80, 80)`, stride 8;
  - P4 `(512, 40, 40)`, stride 16;
  - P5 `(512, 20, 20)`, stride 32.

  Tổng 8.400 anchor; ở 1920 là 75.600.
- Nhánh phân loại tầng l: `cv3[l]` = DWConv(3×3) → Conv(1×1) → DWConv → Conv → **256 kênh** → `Conv2d(256, 82)`.
- Lớp hữu ích ngoài biển cấm:
  - `Green Light`, `Red Light`, `Bus Stop` (dùng cho P10);
  - `One way street` (dùng cho P5);
  - `Lane Allocation` (đầu vào P2);
  - `End of all prohibition`.

</div>

<div class="card">

#### Đầu ra

- **sym:** track `S*`: top-5 lớp + xác suất (trung bình theo frame), box theo frame, crop tốt nhất (diện tích × độ tin cậy × độ nét).
- **geo:** do P7 tính.
- **feat:** `h_t ∈ R^256` = đầu ra của `cv3[l][-2]` tại anchor (l, i, j) đã sinh ra detection, ở mỗi frame. Theo track: lưu cả chuỗi; hub tự gộp.

</div>

</div>

#### Lấy đặc trưng tại anchor

    # hook lưu bản đồ 256 kênh của nhánh cls ở cả 3 tầng
    feats = {}
    for l in range(3):
        head.cv3[l][-2].register_forward_hook(lambda m, i, o, l=l: feats.__setitem__(l, o))
    y, raw = model(x)                     # y: (1, 4 + 82, A) box + xác suất trước NMS, A = Σ H_l·W_l
    B = xywh2xyxy(y[0, :4].T.clone())     # giữ bản sao TRƯỚC NMS (NMS của ultralytics sửa tensor tại chỗ)
    det = non_max_suppression(y, conf_thres, iou_thres)[0]
    a = int((B - det[k, :4]).abs().sum(1).argmin())   # khớp chính xác: sai lệch 0 (đã kiểm)
    l, i, j = level_and_cell(a, sizes=[(80, 80), (40, 40), (20, 20)])
    h = feats[l][0, :, i, j]              # (256,)
    # K1.1 (đã chạy): head.cv3[l][-1](h[None, :, None, None]) == logits tại anchor a, sai lệch ≤ 1,1e-5

#### Tracker

Biển là vật đứng yên, nên dùng chung tracker hệ thế giới với P9, với tiên nghiệm vận tốc bằng 0. Vị trí 3D của biển gần như không đổi giữa các frame, nên các track bị tách (82 → 166 ở E3) sẽ được gộp đúng bằng khoảng cách trong W, không cần luật nối track theo khung hình.

### P2. Phân tích biển ghép <span class="pill p-miss">xây mới</span>

**Đầu vào:** crop các biển thuộc lớp `Lane Allocation`, các biển tốc độ có tỉ lệ ngang / cao \> 1,6, và biển phụ.

1.  **Nắn phẳng.**
    - Ngưỡng HSV cho nền xanh của biển (P.127b/c, R.412 nền xanh) hoặc nền trắng (biển phụ).
    - Lấy contour lớn nhất, xấp xỉ 4 góc bằng `cv2.approxPolyDP`.
    - Biến đổi homography về khung chuẩn rộng 384 px, giữ tỉ lệ.
2.  **Tách ô.**
    - Đường phân cách giữa các ô là vạch trắng dọc. Lấy profile cột = tỉ lệ pixel trắng theo cột trên ảnh đã nắn; đỉnh vượt ngưỡng thì là vạch phân cách.
    - Kiểm chéo bằng số box chữ số của PP-OCRv6 det: mỗi ô số có đúng một box.
    - Kết quả: n ô, xếp trái → phải, kèm box trong crop và trong frame.
3.  **Phân loại nội dung ô:** {số, hình xe, mũi tên, hình vạch làn, trống}.
    - Model: ResNet-18 (torchvision, ImageNet) thay lớp cuối thành 5 lớp.
    - Dữ liệu: ô tổng hợp dựng từ hình vẽ QCVN (Hình B.27d, B.27e, R.412a–h trong `docs/refs/51-bgtvt.pdf`), tăng cường bằng phối cảnh, mờ, lóa, đổi màu; cộng ô thật từ video.
4.  **Không phân loại hình loại xe ở P2.** Loại xe trên ô là fact loại I (Q2), để VLM quyết định. Có một bộ phân loại 6 lớp huấn luyện riêng, nhưng chỉ dùng làm baseline "head chuyên dụng" (nhánh Probe ở tab 9), không đưa vào pipeline chính.

<div class="grid2">

<div class="card">

#### Đầu ra

- **sym:** `P*`: thứ tự, n, loại nội dung (xác suất), số vạch làn vẽ trên biển nếu có.
- **geo:** thứ tự ô; vị trí 3D lấy theo biển cha (P7).
- **feat:** `RoIAlign(F_l, box_ô, 2×2)` trên bản đồ 256 kênh của P1, ra (256, 2, 2) = 1.024. Ô và biển dùng chung không gian đặc trưng.

</div>

<div class="card">

#### Kiểm tra

- Số ô và thứ tự đúng 100% trên các giàn biển của 3 clip (2c55aef7, 7129cec7, 688c7015) và trên ô tổng hợp có đáp án.
- Nắn phẳng: góc dự đoán lệch \< 3 px so với góc tổng hợp.
- RoIAlign trên box cả biển (không tách ô) phải gần `h` tại anchor của biển đó (cosine).

</div>

</div>

### P3. OCR (đã chốt 22/11: phát hiện PP-OCRv6 small; số → nhận dạng v6; chữ tiếng Việt → VietOCR)

<div class="ok">

**Đã chạy kiểm chứng trên dữ liệu thật** (script trong `scripts/checks/ppv6_*.py`, `vietocr_check.py`):

- **Bộ phát hiện v6 small** (ONNX chính thức): ra bản đồ xác suất (B, 1, H, W). Trên dải telemetry tìm đúng 2 dòng; v6 rec đọc `S720 13/10/2025 15:00:38 40KM/HE:106.71082 N:10.78945`, khớp overlay.
- **Bộ nhận dạng v6 small:** C = 18.710 = blank + 18.708 ký tự + space. Từ điển có chữ Hán: trên crop nhỏ, giải mã tự do ra '源', '見', '16:四'.
- **Giải mã theo ngữ pháp** (MAP với xác suất CTC đầy đủ):
  - số tốc độ: đúng 3/3, biên ≈ 11 nats;
  - khung giờ: đúng `6:00-9:00` (biên 2,03); 3 dòng sai "00" ↔ "30" đều có biên thấp (0,10–1,73).

  Ngưỡng biên khoảng 2 nats tách được đúng / sai trên 7 lần đọc này. Ngưỡng thật phải hiệu chỉnh trên nhãn E.
- **VietOCR:** K3.3 qua (trạng thái ẩn ở đầu vào `fc` tái tạo đúng token). Trên khung giờ đọc kém hơn v6 nhiều ('00-90', '1019'), nên số đi qua v6 là đúng.

</div>

<div class="ok">

**Thử VLM đọc biển phụ** (Kaggle `verdict-vlm-read-supp`, Qwen3.5-4B fp16, greedy, tắt thinking; kết quả lưu ở `results/checks/vlm_read_supp.json`).

<div class="tbl">

| Crop | Đáp án đúng | v6 + MAP ngữ pháp | VietOCR | VLM, chỉ ảnh | VLM, ảnh + chuỗi OCR sai |
|----|----|----|----|----|----|
| Khung giờ 1 | 6:00-9:00 / 16:00-19:00 | 6:00-9:00 ✓ / 16:00-19:30 ✗ | 00-90 / 1019 | **6:00 - 9:00 / 16:00 - 19:00 ✓** | đúng (không chép "6:0-90") |
| Khung giờ 2 | 9:00-16:00 / 19:00-6:00 | 9:30-16:30 ✗ / 19:00-6:30 ✗ | 90-10 / 19-0540 | **9:00 - 16:00 / 19:00 - 6:00 ✓** | đúng |
| Biển 70 | 70 | 70 ✓ (biên 11,6) | — | 70 ✓ | 70 (không chép "60") |
| Băng rôn "CẤM …" (độ phân giải rất thấp) | dòng 2 không đọc được bằng mắt | — | Cam / CONSTRUCTION | "CAM / CẢNH BÁO XE ĐẠP" (log p nhỏ nhất −2,45: không chắc) | <span class="bad">chép nguyên "Cam / CONSTRUCTION"</span>, log p nhỏ nhất −0,78 (tự tin hơn) |

</div>

**Kết luận:**

1.  Khi chữ còn đọc được, VLM đọc biển phụ đúng 4/4 dòng khung giờ, trong khi v6 + ngữ pháp đúng 1/4 và VietOCR 0/4.
2.  Khi ảnh không đọc được, VLM **chép chuỗi OCR trong prompt** và còn tự tin hơn. Vì vậy **không đưa chuỗi OCR vào prompt** của câu hỏi đọc chữ.
3.  Log-prob nhỏ nhất của token tách được trường hợp không đọc được (−2,45, so với ≥ −0,66 ở các dòng đúng), nhưng chỉ khi không có gợi ý OCR.

Mới có 4 crop, nên đây là bằng chứng định hướng. Kết luận cuối phải đo trên nhãn E.

</div>

#### 3.1 Định tuyến: mỗi loại nội dung đi đường nào

<div class="tbl">

| Tuyến | Nội dung | Lấy vùng chữ | Nhận dạng | Giải mã | Ngữ pháp G (tập chuỗi hợp lệ) |
|----|----|----|----|----|----|
| R1 | Số trên biển tốc độ, ô biển ghép loại "số" (P2) | Phần trong viền đỏ / ô đã tách; không cần det | v6 rec | MAP CTC trên G | {5, 10, …, 120} |
| R2 | Dòng số trên biển phụ: khung giờ (S.508), khoảng cách (S.501, S.502), tải trọng / chiều cao | v6 det small trên crop phóng ×3 khi chiều cao crop \< 100 px | **Đọc chính: VLM (Q3), chỉ nhận ảnh crop.** Đọc phụ độc lập: v6 rec | VLM: kiểm đầu ra bằng G. v6: MAP CTC trên G. Quy tắc đồng thuận ở 3.1b | Khung giờ `H:MM-H:MM` (MM ∈ {00, 15, 30, 45}, 9.216 chuỗi); khoảng cách `\d{1,4} ?(m|km)` (bội 10); một hoặc nhiều dòng |
| R3 | Dòng chữ tiếng Việt trên biển phụ (loại xe, "trừ …", hướng, chữ giải thích) | v6 det small | **Đọc chính: VLM (Q3), chỉ nhận ảnh crop.** Đọc phụ độc lập: VietOCR | VLM: chuẩn hóa về cụm từ của ontology. VietOCR: MAP theo từ điển cụm từ (teacher forcing). Quy tắc đồng thuận ở 3.1b | Cụm từ của biển phụ trong ontology (S.501–S.509) + tên loại xe |
| R4 | Dải telemetry (kiểm tra chéo trục s) | v6 det trên 12% dưới cùng của frame | v6 rec | Regex theo trường | Ngày, giờ, `\d+KM/H`, `E:\d+\.\d+`, `N:\d+\.\d+` |
| R5 | Biển số (chỉ khi cần, P9) | Detector biển số | v6 rec | MAP CTC trên G | Ngữ pháp biển số Việt Nam (ô tô 1 / 2 dòng, xe máy 2 dòng) |

</div>

#### 3.1b OCR làm bản nháp, VLM xác minh (ý tưởng từ speculative decoding)

OCR không được đưa vào prompt, vì đã thấy lỗi chép chữ. Thay vào đó, OCR đóng vai **bản nháp**:

<div class="eq">

Prompt chỉ có ảnh crop. Bản nháp d = chuỗi OCR (đã đưa về đúng định dạng VLM được yêu cầu xuất) + \<\|im_end\|\>. 1. Một lượt forward trên \[prompt ; d\] → token argmax của VLM tại từng vị trí của d 2. Giữ tiền tố dài nhất k mà argmax = d_i; tại vị trí đầu tiên khác, lấy token của VLM 3. Từ đó VLM tự sinh tiếp như bình thường (greedy) Tính chất: đầu ra GIỐNG HỆT VLM tự đọc một mình (quy nạp trên vị trí token, giải mã greedy). Bản nháp chỉ quyết định số lượt gọi model, không bao giờ quyết định nội dung. Tín hiệu đồng thuận (miễn phí): k = \|d\| (giữ trọn bản nháp) ⇔ OCR và VLM đọc ra cùng một chuỗi

</div>

<div class="ok">

**Đã chạy** (Kaggle CPU, Qwen3.5-4B fp32; `results/checks/vlm_ocr_draft_cpu.json`):

<div class="tbl">

| Crop | Bản nháp | VLM tự đọc | Có bản nháp | Token nháp được giữ | Lượt gọi model (tự đọc → có nháp) |
|----|----|----|----|----|----|
| Khung giờ 1 | OCR: 6:00 - 9:00 / 16:00 - 19:**30** | 6:00 - 9:00 / 16:00 - 19:00 | giống hệt | 21 / 24 | 26 → 5 |
| Khung giờ 1 | Đúng | như trên | giống hệt | 24 / 24 | 26 → 1 (14 s thay vì 30 s) |
| Khung giờ 2 | OCR: 9:**30** - 16:**30** / … | 9:00 - 16:00 / 19:00 - 6:00 | giống hệt | 2 / 24 | 26 → 24 |
| Khung giờ 2 | Đúng | như trên | giống hệt | 24 / 24 | 26 → 1 (18 s thay vì 33 s) |
| Biển 70 | OCR: 70 | 70 | giống hệt | 3 / 3 | 5 → 1 |
| Biển 70 | Sai cố ý: 60 | 70 | giống hệt (**không chép 60**) | 0 / 3 | 5 → 5 |
| Băng rôn "CẤM …" | VietOCR: Cam / CONSTRUCTION | CÁM / CẤU LỆNH XE ĐẾN THỜI | giống hệt (**không chép**) | 0 / 5 | 19 → 19 |

</div>

Đầu ra chữ giống hệt VLM tự đọc ở cả **7/7** trường hợp, kể cả khi bản nháp sai. Khi bản nháp đúng, số lượt gọi model giảm từ 26 xuống 1. Khi bản nháp sai, không lợi gì, nhưng cũng không hại tới kết quả; bản cài đặt thử còn chậm hơn vì chạy lại phần đầu chuỗi.

Băng rôn không đọc được cho ra hai chuỗi khác nhau ở hai lần chạy: GPU fp16 ra "CAM / CẢNH BÁO XE ĐẠP", CPU fp32 ra "CÁM / CẤU LỆNH XE ĐẾN THỜI". Đây là dấu hiệu VLM đang bịa, nên crop dưới ngưỡng chất lượng phải ra U.

</div>

<div class="eq">

Quy tắc kết luận cho R2 / R3: giữ trọn bản nháp OCR (k = \|d\|) → T (hai bộ đọc độc lập đồng thuận) không giữ trọn, nhưng c_V ≥ τ_V và kết quả ∈ G → T (tin VLM; c_V = log p nhỏ nhất của token) còn lại, hoặc chiều cao chữ \< ngưỡng → U

</div>

- **Khi cài đặt thật:** Qwen3.5 có 24 tầng Gated DeltaNet, trạng thái hồi quy không cắt ngắn được như KV-cache. Vì vậy phải lưu trạng thái cache trước lượt xác minh và khôi phục sau đó (bản thử chạy lại cả phần đầu chuỗi nên chậm).
- **Lợi về tốc độ là phụ.** Đầu ra chỉ khoảng 20 token và prefill ảnh mới là phần tốn. Lợi chính là tín hiệu đồng thuận có được mà không cần thêm lượt gọi VLM. Đây không phải đóng góp của paper (Paper 2 đã bỏ).

**Phân dòng R2 hay R3:** dùng chính P̃ của v6 trên dòng đó. Nếu khối lượng xác suất của cột "chữ cái" (trừ blank) \< 0,2 thì đi R2, ngược lại đi R3. Một dòng lẫn số và chữ (ví dụ "Trừ 7h-9h") đi R3, rồi phần số được kiểm chéo bằng R2 trên cùng dòng.

#### 3.2 Giải mã MAP theo ngữ pháp (lý do và công thức)

<div class="eq">

CTC: p(y \| x) = Σ\_{π ∈ B⁻¹(y)} Π_t P\[t, π_t\] (B: gộp ký tự lặp rồi bỏ blank) MAP: y\* = argmax\_{y ∈ G} log p(y \| x) tính đúng bằng thuật toán forward, O(T·\|y\|) mỗi chuỗi Nhiều crop của cùng một track: y\* = argmax\_{y ∈ G} Σ_c log p(y \| x_c) (các góc nhìn coi như độc lập) Độ tin cậy: biên m = log p(y\* \| x) − max\_{y ≠ y\*} log p(y \| x) Fact: val = T nếu m ≥ τ_m (hiệu chỉnh theo Mệnh đề 1 trên nhãn E); ngược lại U → Q3 (VLM) hoặc từ chối

</div>

- **Vì sao không giải mã greedy:** greedy chỉ lấy một đường căn chỉnh. Khi hai số 0 in dính nhau, đường greedy không có blank xen giữa nên gộp "00" thành "0". Thuật toán forward cộng trên mọi đường căn chỉnh, nên chuỗi đúng vẫn nhận đúng xác suất của nó. Bản thân G loại bỏ chữ Hán và các chuỗi vô nghĩa.
- **Đã kiểm:** kéo giãn ảnh theo chiều ngang (×1,5, ×2) không sửa được lỗi "00". Giải mã theo ngữ pháp sửa được ở dòng có tín hiệu đủ rõ; ở dòng còn lại, biên thấp nên đúng là phải từ chối.

#### 3.3 Tiền xử lý (theo `inference.yml` chính thức)

- **v6 det small:**
  - ảnh BGR, chia 255, chuẩn hóa ImageNet (mean 0,485 / 0,456 / 0,406; std 0,229 / 0,224 / 0,225);
  - cạnh dài ≤ 960, làm tròn bội 32;
  - hậu xử lý DB: ngưỡng 0,2, box_thresh 0,45, unclip 1,4.

  Crop nhỏ (\< 100 px) phóng ×3 bằng nội suy bicubic trước.
- **v6 rec small:** ảnh BGR, cao 48, rộng theo tỉ lệ (bội 8), chuẩn hóa (x/255 − 0,5)/0,5. Đầu ra (T, 18.710), T = W/8.
- **VietOCR:** RGB, cao 32 (`image_height`), rộng trong \[32, 512\]. Memory (T_enc, 1, 256); trạng thái ẩn decoder (L, 256).
- **Chặn theo chất lượng:** chiều cao dòng chữ gốc \< 10 px thì không đọc; fact là U.

#### 3.4 Đầu ra cho kho thực thể và cho hub

<div class="tbl">

| Tuyến | sym (vào ASP / chữ cho VLM) | feat (vào hub) | Đã kiểm |
|----|----|----|----|
| R1, R2, R5 | y\*, biên m, top-3 chuỗi trong G kèm log p | P̃ ∈ R^{T×13} = \[blank, 0–9, Σ chữ cái, Σ ký tự khác\] của từng crop / dòng | P̃ là phép gộp chính xác: tổng hàng sai ≤ 3,1e-5 (float32); 10 cột chữ số chép đúng 0,0 |
| R2, R3 | y_V của VLM, y_O của OCR, c_V, m, kết quả đồng thuận (T / U) | Ảnh crop đi thẳng vào vision encoder của VLM; P̃ (R2) và memory VietOCR (R3) vào hub | 4 crop (bảng trên) |
| R3 (OCR phụ) | Chuỗi VietOCR, cụm từ khớp từ điển + biên, hoặc "không khớp" | Memory encoder (T_enc × 256) + trạng thái ẩn decoder (L × 256) | K3.3 qua trên 6 dòng |
| R4 | Giờ, GPS (chỉ để kiểm tra chéo) | — | Đọc đúng dải của clip 341c6494 |

</div>

#### 3.5 Kiểm tra cho P3

- **K3.1:** P̃ là phép gộp chính xác của P (tổng hàng, cột chữ số). Không yêu cầu giải mã greedy trên P̃ bằng chuỗi engine, vì gộp cột có thể đổi argmax.
- **K3.2:** forward CTC đúng: so với brute-force cộng mọi đường căn chỉnh trên P ngẫu nhiên nhỏ (T ≤ 6). **Đã qua** (2,2e-16).
- **K3.3:** trạng thái ẩn VietOCR tái tạo token (đã qua).
- **K3.4:** định tuyến R2 / R3 đúng trên các dòng có nhãn.
- **X-P OCR (tab 9):** trên nhãn E, so:
  - greedy v6;
  - MAP ngữ pháp v6;
  - VietOCR;
  - v4;
  - một bộ nhận dạng v6 tiếng Việt của cộng đồng (`tieubaoca/pp-ocrv6-medium-rec-vietnamese`, chưa kiểm, chỉ là ứng viên cho R3).

  Báo độ đúng cả chuỗi và đường coverage–risk theo biên m.

### P4. Biển phụ

- **Hiện tại:** luật thủ công tìm "bảng sáng có nét tối" ngay dưới biển chính (`supp_candidates.py`).
- **Đề xuất:** một detector YOLO **1 lớp** "biển phụ" (dễ hơn nhiều so với tách S.501–S.509). Nội dung do P3 + Q3 quyết định.
  - Ghép với biển chính trong hệ W: cùng cột, tức \|Δs\| \< 1 m, \|Δℓ\| \< 0,5 m, và nằm dưới biển chính.
  - Huấn luyện fine-tune từ YOLO26-M của E1 (dùng lại backbone), khoảng 500–1.000 box biển phụ.
- **feat:** như P1, trên box biển phụ.

### P5. Hình học đường

<div class="tbl">

| Thành phần | Kiến trúc (đã kiểm tra) | Đầu ra | Tap cho hub |
|----|----|----|----|
| MoGe-2 `Ruicheng/moge-2-vitl-normal` | Encoder DINOv2-L (ViT-L/14, 1.024 chiều; lấy tầng trung gian, chiếu 1×1 về `dim_out`), 1.200–3.600 token; neck chung; các head points / normal / mask; `scale_head` trên CLS cho thang đo mét | Điểm 3D theo mét mỗi pixel, pháp tuyến, mask hợp lệ, K | Pháp tuyến tại biển (P7); thống kê điểm 3D |
| Mask2Former `facebook/mask2former-swin-large-mapillary-vistas-semantic` | Swin-L (embed 192, depths 2-2-18-2); pixel decoder ra mask feature 256 kênh ở 1/4; 100 query, hidden 256; **65 lớp Mapillary v1.2** | Nhãn mỗi pixel | Mask feature 256 kênh, RoIAlign theo vùng (P8, P9) |
| VO | ORB 3.000 điểm + essential matrix RANSAC, chỉ trên pixel tĩnh (lớp Mapillary tĩnh) | R_t, hướng t_t | — |
| **Thang đo (mới)** | Với điểm khớp tĩnh có điểm 3D MoGe X_t, X\_{t+1}: giải độ dài bước bằng Umeyama không co giãn (đã biết R): t\* = argmin Σ‖X\_{t+1} − (R X_t + t)‖, lọc ngoại lai RANSAC | Độ dài bước theo mét | — |
| Mặt đất, phần đường | RANSAC mặt phẳng trên điểm của pixel `Road`; phần đường cùng chiều chặn bởi `Curb`, `Barrier`, `Guard Rail`, `Sidewalk`; dấu hiệu tách chiều (mục 10 của `docs/reports/11_subset_for_test.md`) | Π_t, mask phần đường, (s, ℓ) mỗi pixel | — |

</div>

Lớp Mapillary có ích, đã kiểm tra trong bộ 65 lớp:

- `Traffic Sign (Front)` / `Traffic Sign (Back)`: hướng mặt biển (P7).
- `Traffic Sign Frame`: giá long môn / khung biển (P7).
- `Curb Cut`: chỗ vỉa hè hạ thấp, dấu hiệu ngõ hẻm / lối vào (P8).
- `Crosswalk - Plain`, `Lane Marking - Crosswalk` (P8).
- `Parking`: mặt đỗ xe (Q6).
- `Bike Lane`, `Service Lane` (P6).
- `Motorcyclist`, `Bicyclist` (P9).
- `Traffic Light` (P10).

**Kiểm tra:**

- Chiếu ngược rồi chiếu xuôi trùng điểm gốc (\< 1e-6).
- Thang đo từ depth: sai số hình dạng quỹ đạo so với GPS trên 14 clip, so với bản dùng tốc độ overlay (đang là 2,7 m).
- Stage cho kết quả bằng script cũ trên 24 clip.

### P6. Làn

1.  Pixel `Lane Marking - General` trên phần đường cùng chiều → điểm 3D → tọa độ mặt đất (X, Z) trong W.
2.  **Bản đồ làn theo s (mới):** vạch kẻ là vật tĩnh trong W, nên tích lũy điểm vạch của nhiều frame vào lưới (s, ℓ) với ô 0,5 m × 0,1 m, chỉ lấy điểm cách camera 4–30 m. Mỗi đoạn s dài 5 m: lấy các đỉnh theo ℓ, khớp đường X = a + bZ + cZ² (cong) cho từng ranh giới, theo dõi qua các đoạn.
3.  **Loại vạch:** tỉ lệ có điểm dọc theo ranh giới: \> 0,8 là liền, 0,2–0,8 là đứt.
4.  **Chiều của làn:** lấy từ dấu hiệu của P5. Làn xe máy: phân biệt bằng vạch liền + bề rộng 1,5–3 m (QCVN), cộng `Bike Lane`.
5.  Không đoán làn trong nút giao (đoạn s nằm trong vùng mở của P8).
6.  **Baseline so sánh:** CLRerNet hoặc UFLDv2 (mã nguồn mở, huấn luyện trên CULane), chiếu xuống mặt đất bằng depth.

**Đầu ra:**

- **sym:** `L*`: số làn cùng chiều, loại vạch, làn của xe mình.
- **geo:** ranh giới theo (s, ℓ).
- **feat:** hệ số (a, b, c), bề rộng, loại vạch, mật độ điểm.

### P7. Vị trí và hướng mặt biển <span class="pill p-miss">xây mới</span>

- **Vị trí 3D:** trung vị điểm 3D MoGe trên các pixel `Traffic Sign (Front|Back)` nằm trong box biển, gộp qua các frame trong W.
- **Chiều cao** so với mặt đất Π; **ℓ** so với ranh giới phần đường.
- **Kiểu đặt** (code, loại D):
  - "treo trên làn" nếu cạnh dưới biển cao \> 4,0 m và ℓ nằm trong phần đường;
  - "bên phải" nếu ℓ \> ranh giới phải;
  - "giải phân cách" nếu điểm chân cột thuộc lớp `Barrier` / `Curb` giữa hai chiều;
  - "bên trái" nếu ℓ nhỏ hơn ranh giới trái.
- **Hướng mặt biển:**
  - pháp tuyến n = trung vị pháp tuyến MoGe trên pixel biển; d = hướng di chuyển của xe mình;
  - "hướng về mình" nếu cos(−n, d) \> 0,7 và tỉ lệ pixel `Traffic Sign (Back)` \< 0,2;
  - trường hợp không rõ đưa sang Q4 (VLM).
- **Điểm qua biển:** s_r⁰ = s(vị trí 3D của biển) theo `along_track`. Cách này thay cho "frame cuối của track", vốn sai khi biển ra khỏi khung hình sớm.
- **Kiểm tra:** cảnh tổng hợp (camera, biển ở vị trí và hướng biết trước) cho kiểu đặt và hướng đúng; s_r⁰ khớp nhãn "frame xe đi ngang biển".

### P8. Nút giao / ngõ hẻm <span class="pill p-miss">xây mới</span>

1.  Tích lũy trên lưới (s, ℓ) giống P6, cho các lớp `Road`, `Curb`, `Sidewalk`, `Curb Cut`, `Crosswalk*`, `Lane Marking - Crosswalk`, với các điểm cách camera 5–30 m.
2.  Với mỗi phía, tại mỗi ô s: w(s) = độ rộng ngang của mặt đường vượt ra ngoài ranh giới phần đường (lề / vỉa hè).
3.  **Chỗ mở** = đoạn s liên tục có w(s) \> 2 m, hoặc có `Curb Cut` dài \> 2 m. Thuộc tính:
    - độ dài chỗ mở dọc s;
    - phía;
    - chiều sâu w lớn nhất;
    - có vạch người đi bộ / vạch dừng;
    - có đèn (P1 / Mapillary);
    - có biển nút giao (lớp `Intersection with …` của P1).
4.  **Sự kiện** E tại s = đầu chỗ mở, độ tin cậy từ độ ổn định qua các frame.
5.  **Loại (nút giao hay ngõ hẻm)** là Q5 (VLM). Baseline luật: ngõ hẻm nếu độ dài chỗ mở \< ngưỡng và không có vạch / đèn. Ngưỡng do Nhân chốt theo định nghĩa trong văn bản.

- **feat:** mask feature Mask2Former (256 kênh) RoIAlign trên vùng chỗ mở trong frame nhìn rõ nhất, cộng vector thuộc tính.
- **Kiểm tra:** cảnh tổng hợp; recall và sai số s so với nhãn A.

### P9. Xe trong giao thông hỗn hợp

<div class="grid2">

<div class="card">

#### Detector

- Bước đầu: YOLO11m COCO (đã kiểm tra: Detect 3 tầng (256, 80, 80), (512, 40, 40), (512, 20, 20); nhánh cls ra 256 kênh → `Conv2d(256, 80)`).
- Ánh xạ lớp COCO → ontology:
  - car → car;
  - motorcycle → motorbike;
  - bicycle → bicycle;
  - bus → bus / coach;
  - truck → truck;
  - person → pedestrian hoặc người lái.
- Đo recall theo lớp, theo khoảng cách (≤ 40 m) và mức che trên nhãn B. Nếu recall xe máy \< ngưỡng chốt trước thì fine-tune với lớp = `vehicle_types` + other + pedestrian. Dữ liệu: nhãn B, cộng bộ CCTV Đà Nẵng 23.364 ảnh (khác góc nhìn, chỉ dùng tiền huấn luyện).
- Chạy mọi frame (không lấy 1/3), ảnh 1280.

</div>

<div class="card">

#### Ghép người lái

- Box `person` được ghép vào box xe máy / xe đạp nếu:
  - điểm giữa cạnh dưới của người nằm trong nửa trên của box xe mở rộng 30% lên trên;
  - IoA(người, box xe mở rộng) \> 0,5.
- Thực thể ghép có điểm tiếp đất lấy từ cạnh dưới box xe; lưu số người trên xe.
- Kiểm chéo bằng lớp `Motorcyclist` của Mapillary.

</div>

</div>

#### Tracker trong hệ thế giới

<div class="eq">

Trạng thái x = (X, Z, Ẋ, Ż) trên mặt đất trong W Quan sát g = điểm giữa cạnh dưới box, chiếu ngược bằng điểm 3D MoGe (trung vị dải đáy box) Hiệp phương sai Σ_g: σ_Z ≈ c·Z, σ_X ≈ σ_px·Z/f phóng to ×4 nếu cạnh dưới box chạm box khác (bị che) Dự đoán vận tốc hằng số; Q theo lớp (xe máy có gia tốc ngang lớn hơn) Ghép mỗi frame (Hungarian từng tầng): 1. detection tin cậy cao ↔ track đang hoạt động: chi phí = d_M² (cổng χ²₂,0.99 = 9,21) + w_a·(1 − cos ngoại hình) + phạt khác lớp 2. detection tin cậy thấp ↔ track còn lại: chỉ dùng chuyển động 3. detection còn lại ↔ track đã mất (≤ T_lost): hiệp phương sai P + k·Q; ngưỡng ngoại hình chặt hơn 4. tạo track mới (ở trạng thái thử tới khi được ghép n_init lần) Đứng yên ‖v‖ \< 0,5 m/s liên tục ≥ 2 s → khoảng \[T0, T1\]; cùng ID qua che khuất

</div>

- **ReID:** chọn bằng thí nghiệm trên cặp cùng xe / khác xe quanh sự kiện che khuất (nhãn C). Ứng viên:
  - OSNet-x1.0 (torchreid, 512 chiều; ngoại hình người lái);
  - FastReID R50 trên VeRi-776 (2.048 chiều; ô tô);
  - đặc trưng 256 chiều của chính detector (không thêm mạng).
- **Biển số:** không bắt buộc. Chỉ thêm nếu tỉ lệ giữ ID sau che khuất trên xe đứng yên không đạt. Khi đó: detector biển số huấn luyện trên bộ dữ liệu biển số có sẵn, OCR đọc chuỗi, và chuỗi chỉ dùng làm ràng buộc khi ghép.
- **Gán làn:** P(làn = j) = khối lượng của N(g, Σ_g) nằm giữa hai ranh giới của làn j. Nếu max \< 0,8 thì `veh_lane_unknown`.
- **Đầu ra:**
  - **sym:** `V*`: xác suất lớp, box, cờ bị che;
  - **geo:** chuỗi (s, ℓ), xác suất làn, các khoảng đứng yên;
  - **feat:** cls 256 chiều gộp theo track, vector ReID, quỹ đạo 2 s (8 điểm × 2), mask feature Mask2Former 256 chiều trên vùng chân xe.

### P10. Ngữ cảnh cho ngoại lệ

- **Đèn:** lớp `Green Light` / `Red Light` của P1, kèm vị trí 3D (P7) và s.
- **Trạm buýt:** lớp `Bus Stop` của P1, kèm s.
- **Kẹt xe:** tỉ lệ xe đứng yên trong làn của xe đang xét, trong 30 m phía trước (từ P9).
- Ba bằng chứng này đi vào Q7. Không tự sinh fact ngoại lệ.

</div>
