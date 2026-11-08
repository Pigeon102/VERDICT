# Subset có nhãn `data/subset_for_test`: dùng được gì, kế hoạch và kết quả bước đầu

Subset do thành viên A chuẩn bị (08/11/2026): 24 clip RoadBuddy public test, 30 quy định. Báo cáo này ghi lại những gì kiểm được trên máy cá nhân (không GPU), những gì phát hiện ra trong nhãn, và việc cần làm tiếp. File nhãn gốc không bị sửa; các đề xuất sửa nằm ở mục 4.

## 1. Nội dung subset

| | |
| --- | --- |
| Clip | 24 clip, 4–12 s, 30 fps, kèm `videos/<clip_id>/video.mp4` |
| Quy định | 30: P.102 ×12, P.130 ×6, P.131a ×6, P.127 ×6 |
| Mã biển | Người và Gemini cùng xác nhận |
| Điểm bắt đầu | `sign_frame = frame_start`, các frame đều là bội số của 8 |
| Điểm kết thúc | 7 quy định có (đều `intersection`, Gemini đề xuất, độ tin cậy ≥ 0,9, chưa có người kiểm); 23 để mở |
| Biển phụ, sự kiện | Không có |
| Tham số | P.127 chưa có giá trị tốc độ |

P.102 để `end_open` là đúng quy ước của tool gán nhãn: biển `road_entry` không có điểm kết thúc (Điều 26.3), importer báo lỗi `road_entry_with_end` nếu có. Khi chấm vùng hiệu lực phải loại P.102 ra, hoặc chấm như ràng buộc tại một điểm.

## 2. Kế hoạch

| # | Việc | Ở đâu | Trạng thái |
| --- | --- | --- | --- |
| A1 | Importer đọc thẳng thư mục subset (`--clips-root`) | máy cá nhân | xong: 30/30 quy định nhập không lỗi |
| A2 | Bảng ảnh kiểm nhãn cho từng quy định (`scripts/subset_review_sheets.py`) | máy cá nhân | xong: 30 ảnh |
| A3 | Kiểm bằng mắt 7 điểm kết thúc và tốc độ P.127 | máy cá nhân | xong bản đề xuất (mục 4), cần người xác nhận |
| A4 | Chấm mã biển của detector E1 ở mức clip (`scripts/eval_subset_signs.py`, CPU) | máy cá nhân | xong (mục 3) |
| B1 | Sửa nhãn theo mục 4: frame xe đi ngang biển, tốc độ P.127, điểm kết thúc | Sonnet đề xuất, Claude kiểm một phần, thành viên A xác nhận | bản đề xuất xong (mục 7), chờ người xác nhận |
| B2 | Thêm sự kiện nút giao / ngõ hẻm cho 24 clip | như B1 | 14 sự kiện trong bản đề xuất |
| B3 | Đọc dải telemetry VIETMAP (tốc độ, giờ, GPS) và đo sai số quãng đường bằng GPS | máy cá nhân hoặc server | chưa |
| C1 | Chạy pipeline tới gói bằng chứng (`run.py --clips-dir data/subset_for_test/videos`) | Kaggle T4 | xong: 24/24 clip (mục 6) |
| C2 | Đợt lọc VLM: mã biển và "vùng có kết thúc trong clip không", VLM một mình so với trong pipeline | server GPU | chưa |
| C3 | Validator + ASP trên câu trả lời của VLM; P.102 phải ra "không có vùng" | server | chưa |

## 3. Kết quả: detector E1 trên 24 clip

Cấu hình: `checkpoints/e1_yolo26m_best.pt`, imgsz 640, conf 0,25, mỗi 2 frame chạy một lần, một lớp được tính khi xuất hiện ở ít nhất 2 frame đã chạy. CPU, khoảng 30–45 s mỗi clip. Chi tiết từng quy định: `results/subset_for_test/report.md`.

**Recall theo quy định đã gán nhãn: 26/30 = 0,87.**

| Mã | Gán nhãn | Detector thấy | Bỏ sót | Recall |
| --- | --- | --- | --- | --- |
| P.102 | 12 | 12 | 0 | 1,00 |
| P.130 | 6 | 6 | 0 | 1,00 |
| P.131a | 6 | 5 | 1 | 0,83 |
| P.127 | 6 | 3 | 3 | **0,50** |

Bốn trường hợp bỏ sót:
- **P.127 là điểm yếu.** 341c6494 (biển 70 km/h): detector chỉ thấy "60 km/h" ở 1 frame. 508ebad7: thấy "40" và "30" mỗi số 1 frame. 5913f9d3: không thấy biển tốc độ nào. Biển tốc độ vừa bị sót, vừa bị đọc sai số. Ở 3 quy định detector thấy, cả 3 đều đọc 40 km/h, cần người xác nhận.
- 20500494 (P.131a): biển xuất hiện ở frame 296/300, sát cuối clip, chỉ kịp thấy 1 frame.

**Detector thấy nhưng nhãn không có.** P.130 xuất hiện ở 9 clip mà nhãn không có P.130, nhiều clip có hàng chục frame với độ tin cậy 0,87–0,92. Xem ảnh cắt clip 18c8a616: ở đó có thật hai biển cạnh nhau, một P.131a (một vạch chéo) và một P.130 (hai vạch chéo). Nhãn chỉ giữ P.131a. Lý do có thể là subset chỉ giữ những mã người và Gemini cùng đồng ý. Như vậy **nhãn chưa đầy đủ**: những trường hợp này không nên tính là báo nhầm khi chưa kiểm bằng mắt.

Lệch frame (frame detector thấy đầu tiên trừ `sign_frame`): trên 26 quy định detector thấy, có 13 sớm hơn, 10 trùng, 3 muộn hơn; trung vị −2 frame, sớm nhất −94 frame. Tức nhãn thường ghi lúc biển đã rõ, không phải lúc biển xuất hiện lần đầu. Cả hai mốc này đều khác mốc xe đi ngang biển mà đặc tả cần (mục 4.1).

## 4. Phát hiện trong nhãn và đề xuất sửa

### 4.1 `sign_frame` là lúc thấy biển, không phải lúc xe đi ngang biển

Đặc tả (mục 5, 6) lấy mốc bắt đầu là lúc xe đi ngang biển (`f_passed`). Trong subset, `sign_frame` là lúc biển đã thấy rõ trên hình (mục 3): 8 quy định có `sign_frame = 0`, tức biển đã thấy ngay frame đầu. Ở nhiều clip, biển cắm **bên kia nút giao**, nên lúc thấy biển và lúc đi ngang biển cách nhau cả nút giao.

### 4.2 Năm trên bảy điểm kết thúc của Gemini nhiều khả năng sai

Kiểm bằng bảng ảnh trong `results/subset_for_test/sheets/` (kiểm bằng mắt, cần người xác nhận lại):

| Clip | Quy định | Gemini: kết thúc | Nhận xét |
| --- | --- | --- | --- |
| 175ba98d | P.130 | f286, nút giao | Hợp lý: biển ở gần, xe qua biển rồi mới tới chỗ giao dưới cầu vượt |
| 53ac2ab9 | P.131a | f90, nút giao | Hợp lý: biển sát bên phải ở đầu clip, nút giao có vạch qua đường ở f90 |
| 18c8a616 | P.131a | f69, nút giao | **Nghi sai**: biển cắm ở góc bên kia nút giao; f69 xe đang trong nút giao, chưa qua biển |
| 1bb43332 | P.130 | f195, nút giao | **Nghi sai**: cột biển ở bên phải ngay sau vạch qua đường (thấy rõ f180–f210); xe chưa qua biển lúc f195 |
| 5913f9d3 | P.130 | f238, nút giao | **Nghi sai**: biển ở bên kia ngã tư lớn; f238 xe còn đang băng qua ngã tư |
| 688c7015 | P.127 | f187, nút giao | **Nghi sai**: cụm biển ở bên kia nút giao; f187 xe đang qua nút giao |
| 7129cec7 | P.127 | f53, nút giao | **Nghi sai**: tương tự, xe đang qua vạch qua đường để vào nút giao, biển ở phía trước |

Cùng một kiểu lỗi: lấy nút giao xe **đang băng qua để tới biển** làm điểm kết thúc. Theo luật thì vùng hiệu lực bắt đầu sau biển, nên nút giao này nằm trước vùng. Trong 5 trường hợp này, vùng nhiều khả năng còn mở ở cuối clip.

Hệ quả:
- Đây là một ví dụ thật cho thiết kế: bước 2 của ASP (`term_candidate` chỉ nhận sự kiện có F > F0) loại được lỗi này, **với điều kiện F0 là frame xe đi ngang biển**. Nếu dùng frame thấy biển lần đầu thì lỗi lọt qua.
- Không dùng 7 điểm kết thúc này làm đáp án trước khi người kiểm lại.

### 4.3 Tốc độ trên P.127

Nhãn chưa có giá trị tốc độ. Detector cho giá trị qua tên lớp (`params_by_class`), nhưng chỉ ở 3/6 quy định (đều 40 km/h) và có lúc đọc sai, nên phải có người điền. Clip 341c6494 là 70 km/h, trùng với số 70 sơn trên mặt đường; detector đọc thành 60.

### 4.3b Nhãn thiếu biển

Ở 18c8a616 có cả P.131a lẫn P.130 trên cùng cột, nhãn chỉ có P.131a. Có thêm 8 clip khác detector thấy P.130 rõ mà nhãn không có (mục 3). Cần kiểm lại.

### 4.4 Dải telemetry có sẵn trên video

Tất cả clip kiểm được đều có dải chữ in trên hình, hai định dạng:
- `S720 13/10/2025 15:03:18 10KM/H E:106.70623 N:10.78243` (VIETMAP S720);
- `04-10-2025 14:21:28 N10.728960 E106.708895 0KM/H`.

Như vậy bước 1 (đọc tốc độ, giờ) chạy được ngay trên subset. Thêm nữa, GPS in trên hình cho quãng đường tham chiếu để đo sai số của quãng đường tính từ tốc độ × thời gian. Lưu ý: M1 không dùng GPS làm đầu vào, chỉ dùng làm đáp án để đo.

### 4.5 Đề xuất sửa nhãn (cho thành viên A)

1. Thêm trường `f_passed` (frame xe đi ngang biển), giữ `sign_frame` là frame thấy biển lần đầu.
2. Điền tốc độ cho 6 quy định P.127.
3. Kiểm lại 7 điểm kết thúc theo bảng 4.2; trường hợp nghi sai thì đổi về `end_open`.
4. Gán sự kiện `junction_entered` / `alley_passed` cho 24 clip, để chấm bộ tìm nút giao và để ASP có sự kiện thật.
5. Kiểm 9 clip có P.130 mà nhãn không có (mục 3), thêm vào nếu biển có thật.

## 6. Kaggle GPU (08/11/2026)

Notebook riêng tư `ngvminhnhthcmutnqpn/verdict-subset-run` (T4) đọc hai dataset riêng tư: `verdict-code` (code + checkpoint E1, không có `kaggle.json`) và `verdict-subset-for-test` (24 clip + nhãn gốc). Kết quả tải về `results/kaggle_subset_run/out/`.

**Pipeline tới gói bằng chứng:** 24/24 clip chạy hết các bước detect_track → … → packet, cấu hình `smoke_roadbuddy` (ảnh 1920 px, mỗi 3 frame, `s` là giá trị tạm theo tốc độ không đổi). Detector mất trung bình 16,7 s mỗi clip trên T4. Cùng clip đó chạy CPU mất 349 s, tức GPU nhanh khoảng 20 lần.

**Detector theo cỡ ảnh** (so với mã biển của nhãn gốc):

| Cỡ ảnh | Recall | P.127 thấy | Đọc đúng số tốc độ (so với số đã kiểm bằng mắt) |
| --- | --- | --- | --- |
| 640 | 29/30 | 6/6 | tối đa 1/6 |
| 1280 | 29/30 | 6/6 | – |
| 1920 | 29/30 | 6/6 | tối đa 1/6 |

- Trên GPU, detector **thấy đủ 6 biển P.127, nhưng gần như đọc sai số**. Số đúng: 341c6494 = 70, 508ebad7 = 5, 5913f9d3 = 70 (cột gần còn có biển 60), 68586eba = 60, 688c7015 = 80 (Sonnet đọc, chưa kiểm), 7129cec7 = 80/60. Detector đọc 60, 40/50, 60/40, 40, 40, 40. Chỉ có thể tính là đúng ở 5913f9d3, nếu số 60 là của cột gần. Vậy **giá trị tốc độ không lấy được từ tên lớp của detector**: phải có bước đọc số riêng (OCR hoặc VLM trên ảnh cắt). Đây cũng là lý do mạnh cho bước 3 và bước 7.
- Ảnh 1920 px thấy biển sớm hơn (ví dụ P.127 ở 5913f9d3 từ f62 thay vì f256), nhưng không tăng recall trên subset này.
- Cùng ảnh 640 px, CPU trên máy cá nhân cho 26/30 còn GPU cho 29/30. Nguyên nhân có thể là khác phiên bản ultralytics (máy cá nhân 8.3.183, Kaggle cài bản mới nhất) và khác độ chính xác số học giữa CPU và GPU. Khi so model cần khóa phiên bản thư viện.

## 7. Bản nhãn đề xuất v2 (`data/subset_for_test_v2/`)

Ba agent Sonnet đề xuất lại nhãn cho 24 clip theo đúng định nghĩa của đặc tả (hướng dẫn: `scratchpad/labeling/INSTRUCTIONS.md`). File gốc không bị sửa. Mỗi quy định có `confidence` và ghi chú bắt đầu bằng `[sonnet]`, kèm frame làm căn cứ. Importer: 42 quy định, 14 sự kiện, 0 lỗi.

| Thay đổi so với nhãn gốc | Số lượng |
| --- | --- |
| Frame bắt đầu đổi thành frame xe đi ngang biển | 30/30 |
| Bỏ điểm kết thúc của Gemini | 6/7 (giữ 53ac2ab9, dời f90 → f84) |
| Xe chưa qua biển khi clip hết (`[not_passed]`) | 8 |
| Điền tốc độ P.127 | 6/6 |
| Thêm biển bị thiếu | 12 (P.130 ×6, P.125 ×3, P.127 ×2, P.131a ×1) |
| Độ tự tin của Sonnet | 13 cao, 19 vừa, 10 thấp |

Claude kiểm lại 7 chỗ khó bằng ảnh phóng to:
- Sonnet đúng: 508ebad7 là 5 km/h; 68586eba là 60 km/h kèm P.125; 7129cec7 có giàn biển 80/60 kèm biển phụ loại xe, P.130 và P.125; 54aebd1b chỉ có biển cấm rẽ kèm biển phụ 6:00–22:00, không thấy P.130 (mã gốc cần người xác nhận lại).
- Sonnet sót: 5913f9d3 có P.130 kèm biển 60 ở cột gần bên phải, xe qua cột khoảng f220 (**đã sửa** trong file); 175ba98d có P.130 nhỏ bên phải ở f40, khớp với detector (**đã ghi chú**).
- Kiểu lỗi: Sonnet đọc số tốt hơn detector nhưng sót biển nhỏ, ở xa. Hai nguồn bổ sung cho nhau, nhưng 10 quy định độ tự tin thấp vẫn cần người xem.

**Hệ quả cho bài toán:** sau khi sửa, gần như không còn vùng hiệu lực nào kết thúc trong clip (chỉ 1/42). Clip RoadBuddy quá ngắn: nhiều clip hết trước khi xe qua biển. RoadBuddy dùng được để chấm nhận dạng biển, mốc bắt đầu và tốc độ; muốn chấm điểm kết thúc thì phải dùng video dài.

## 8. Telemetry từ dải chữ trên video (bước 1)

`scripts/read_telemetry.py`: RapidOCR (bản ONNX của PP-OCR, CPU) đọc 12% dưới cùng của frame, 2 lần mỗi giây; tách giờ, tốc độ, GPS; lọc giá trị vô lý; tính `s_speed` = tích phân tốc độ theo thời gian video. GPS in trên hình chỉ dùng làm đáp án. Kết quả: `results/telemetry/subset_for_test/report.md`.

- **Sai số quãng đường so với GPS: trung vị 8%, sai lệch trung bình +4%** (17 clip có quãng đường GPS ≥ 20 m, so trong cùng khoảng thời gian có GPS). Clip lệch nhiều nhất là 6f92f25e (+57%), chỉ đọc được 6/18 điểm GPS.
- Tỉ lệ đọc được thay đổi nhiều theo clip. 3 clip gần như không đọc được (1bb43332, 54aebd1b, 56ea57b3): dải chữ bị làm mờ hoặc quá nhỏ. Chữ O hay bị đọc thành số 0 và ngược lại; script đã sửa trong ngữ cảnh số.
- Việc còn lại: tìm vị trí dải chữ bằng phương sai từng pixel thay vì cắt cố định, và thử PP-OCRv6 / VLM nhỏ theo đặc tả.

## 9. VLM trên gói bằng chứng (Qwen3.5-4B, Kaggle T4)

Notebook `verdict-vlm-run`: vLLM với `Qwen/Qwen3.5-4B` (fp16, tắt thinking, giới hạn 16k token) chạy được trên T4. Pipeline tới ASP chạy trên 24 clip; chấm bằng `scripts/eval_subset_zones.py` so với bản nhãn v2. Một ứng viên là một track của detector; kết quả gộp theo (clip, mã biển).

| Cấu hình | Ứng viên | Tìm đúng biển (xe đã qua biển) | Tìm đúng biển (chưa qua) | Quyết định kết thúc đúng | Kết thúc nhầm | Biển thừa |
| --- | --- | --- | --- | --- | --- | --- |
| I4 (gói đầy đủ + luật ontology) | 110 | 22/30 (73%) | 8/11 | 21/22 (95%) | 0 | 32 |
| I4, bỏ track không có mã ontology | 82 | 22/30 (73%) | 8/11 | 21/22 (95%) | 0 | 18 |

Phát hiện:
1. **VLM chép số tốc độ từ phần chữ của gói, không đọc ảnh.** Ở cả 6 clip VLM trả về P.127, số `speed_kmh` trùng hoàn toàn với số detector đưa vào gói (`sign_group.main.params`): 40 ở cả 6 clip, riêng 2c55aef7 có thêm 60 đúng như gói. Ảnh cắt trong cùng gói cho thấy 60 hoặc 80 (theo bản nhãn v2). Đây là bằng chứng thật đầu tiên cho **giả thuyết 2 (chữ lấn át ảnh)**. Cấu hình I1 (chỉ ảnh cắt, không chữ) đang chạy để kiểm VLM có tự đọc được số không.
2. **Track không phải biển quy định vẫn được tạo gói, và VLM bịa mã cho nó.** Với đèn xanh hay biển "Turn Right Only", VLM ghi R.420 hoặc P.101. Validator chỉ cảnh báo (`sign_not_in_candidates`), nên mã bịa lọt vào ASP. Đã sửa: bước packet bỏ các track không có mã ontology nào trong top-k (`packet.skip_unmapped`, mặc định bật). Mô phỏng trên kết quả cũ: recall giữ nguyên, biển thừa giảm từ 32 xuống 18, hết các lần validator phải chặn. 18 biển thừa còn lại là biển có trong ontology nhưng ngoài phạm vi 9 mã của nhãn (P.106a, P.123a, P.117...), không hẳn là lỗi.
3. **ASP bắt được 6 lần VLM chọn "còn mở" trong khi có điểm kết thúc hợp lệ** (`open_but_valid_end_observed`). Điểm kết thúc lấy từ biển phát hiện được trên timeline. Cần xem 6 ca này bằng mắt để biết ASP hay VLM đúng.
4. Gần như mọi vùng đều để mở, khớp với nhãn (mục 7), nên chỉ số "quyết định kết thúc đúng" ở đây chủ yếu đo việc VLM không bịa ra điểm kết thúc. Muốn đo điểm kết thúc thật cần video dài.
5. Lượt I0 đầu tiên lỗi vì 8 frame nguyên cỡ 2560×1440 vượt 16k token. Đã sửa: frame I0 thu về tối đa 1280 px (`packet.i0_max_width`).

### 9.1 VLM một mình so với pipeline (cùng Qwen3.5-4B, notebook v2)

| Cấu hình | Đầu vào | Câu trả lời dùng được (đúng schema) | Có nhắc mã QCVN nào | Biển đã gán nhãn được nhắc tới |
| --- | --- | --- | --- | --- |
| I0 | 8 frame thô, không schema, không ontology | 0/110 | 0/110 | 0/41 |
| I1 | ảnh cắt biển, không chữ, không schema | 0/110 | 0/110 | 0/41 |
| I4 | gói đầy đủ + luật ontology + schema | 110/110 | 110/110 | 30/41 |

- **VLM một mình không cho ra câu trả lời dùng được.** Không có schema và ontology, Qwen3.5-4B tự đặt cấu trúc JSON riêng, không dùng mã QCVN, và bịa nội dung luật. Ví dụ, ở clip có P.130 và P.102 nó viết về "biển cấm rẽ trái"; ở I1 nó tạo một "điều khoản 4.2.1" lặp chữ liên tục. Có 4 câu trả lời I0 và 1 câu I1 bị lặp chữ.
- Bảng này so "mô hình một mình không ràng buộc" với "pipeline". Ma trận đầy đủ trong đặc tả còn một ô **I0 có schema**, chưa chạy. Cần chạy ô này để tách phần đóng góp của schema khỏi phần của gói bằng chứng.
- **Đọc số tốc độ:** ở 68586eba, khi chỉ có ảnh cắt (I1), mô hình đọc đúng "60 km/h" (nhãn: 60). Cùng clip đó ở I4, nó chép số 40 từ phần chữ của detector. Đây là bằng chứng thứ hai cho giả thuyết 2, nhưng mới là 1 ca: ở các ứng viên P.127 khác trong I1, mô hình không nhắc tới số nào. Điều khoản mô hình trích ("Điều 10, Khoản 1") là bịa.
- Hệ quả cho thiết kế: phải giữ schema và ontology. Số tốc độ nên lấy từ bước đọc ảnh cắt (OCR hoặc VLM chỉ xem ảnh), không đưa số đoán từ tên lớp detector vào gói, hoặc nếu đưa thì phải kèm độ tin cậy thấp.

## 10. Lệnh

```bash
# nhập nhãn (máy nào cũng chạy được)
python scripts/import_annotations.py data/subset_for_test/rbv_*.json --name subset_for_test \
    --clips-root data/subset_for_test/videos

# bảng ảnh kiểm nhãn (cần opencv)
python scripts/subset_review_sheets.py data/subset_for_test --out results/subset_for_test/sheets

# mã biển của detector E1 (cần ultralytics; CPU khoảng 45 s mỗi clip, GPU vài giây)
python scripts/eval_subset_signs.py data/subset_for_test --out results/subset_for_test --device cpu

# server: pipeline tới gói bằng chứng
verdict-run --clips-dir data/subset_for_test/videos --preset packets
```
