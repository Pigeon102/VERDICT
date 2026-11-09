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

### 9.1 VLM một mình so với pipeline: lượt chạy công bằng (notebook v4, 09/11/2026)

Lượt đầu (v2) chưa công bằng: I0/I1 không có schema và không có bảng tra mã, còn I0 đưa cùng một bộ frame cho mọi ứng viên trong clip. Lượt v3 thêm schema cho tất cả, nhưng thiếu bảng tra mã, nên I0/I1 chọn bừa những mã đầu danh sách (DP.133–135). Lượt v4 dưới đây là lượt dùng để báo cáo.

**Thiết lập** (`configs/experiments/x3_fair.yaml`):
- **Câu hỏi:** mỗi ứng viên biển (một track của detector) là một câu hỏi: "trả về MỘT quy định dạng JSON: mã QCVN, tham số, sự kiện kết thúc vùng hoặc 'open', các ID bằng chứng".
- **Tập câu hỏi:** 24 clip, 82 ứng viên (track có mã thuộc ontology), giống nhau ở mọi dòng. Câu hỏi nằm ở `results/kaggle_vlm_run_v4/out/results/work_*/<clip>/packets/`, câu trả lời ở `ir_raw.jsonl`.
- **Công bằng:** mọi dòng dùng cùng schema đầu ra (giải mã có ràng buộc), cùng bảng tra mã và tên biển (`mllm.code_glossary`), cùng mô hình Qwen3.5-4B, cùng temperature 0. I0 nhận các frame quanh lúc track của ứng viên xuất hiện.
- **Đáp án:** bản nhãn v2, 41 quy định (31 nếu bỏ nhãn độ tin cậy thấp).
- **Các dòng:**
  - B0: không có mô hình; mã top-1 của detector, tham số suy từ tên lớp, điểm kết thúc là sự kiện hợp lệ đầu tiên (`scripts/baseline_rules_only.py`).
  - I0: mô hình chỉ xem frame.
  - I1: mô hình chỉ xem ảnh cắt biển.
  - I4: mô hình xem gói bằng chứng đầy đủ.

  Câu trả lời của cả bốn dòng đều đi qua cùng validator và ASP.

| Dòng | Biển được nêu đúng mã (nội dung câu trả lời) | Vùng được chấp nhận đúng mã (biển xe đã qua) | Quyết định kết thúc đúng | Biển thừa | Số tốc độ đúng (P.127) |
| --- | --- | --- | --- | --- | --- |
| B0 không mô hình | 30/41 (73%) | 22/30 (73%) | 20/22 | 18 | 0/8 |
| I0 chỉ frame | 15/41 (37%) | 1/30 (3%) | 1/1 | 2 | 0/8 |
| I1 chỉ ảnh cắt | 10/41 (24%) | 6/30 (20%) | 6/6 | 31 | 0/8 |
| I4 pipeline | 28/41 (68%) | 20/30 (67%) | 19/20 | 13 | 1/8 |

Bỏ các nhãn độ tin cậy thấp: nêu đúng mã B0 26/31, I0 11/31, I1 8/31, I4 25/31; vùng đúng B0 19/23, I0 1/23, I1 5/23, I4 18/23. Chi tiết: `results/subset_for_test/zones_report_fair_v4_{all,skiplow}.md`.

Kết luận:
1. **Mô hình chạy một mình nhận ra được một phần biển (15/41) nhưng câu trả lời không kiểm chứng được.** Nó trích ID bằng chứng không tồn tại (86 lần) và không xác định được điểm kết thúc (56 lần `end_unknown`), nên chỉ 1/30 vùng qua được. Vì vậy phải giữ thiết kế: bằng chứng có ID, biểu mẫu cố định, luật ASP. M2 dùng lại thiết kế này với track xe và đa giác vùng thay cho frame thô.
2. **Trong pipeline, mô hình chỉ ngang chứ không hơn detector + luật (B0).** Mô hình đổi mã của detector 14 lần, cả 14 lần đều sai (P.127 thành DP.134, P.106a thành DP.133), và validator chặn hết. Với mã biển, detector là đủ; validator phải giữ làm lưới an toàn.
3. **Số tốc độ chưa có ai đọc được:** B0 đúng 0/8, I4 đúng 1/8. Cần một bước đọc riêng trên ảnh cắt.
4. **Giá trị của mô hình phải được chứng minh ở những dữ kiện detector không cung cấp được:** chữ và hình trên biển phụ, số tốc độ, nút giao hay ngõ hẻm, biển có áp dụng cho đường của xe không, và trong M2 là hành vi xe (dừng, đỗ, đi trong làn nào). Subset hiện tại không có các dữ kiện này. Benchmark tiếp theo phải xây quanh chúng, và kết quả sẽ quyết định với từng loại dữ kiện: dùng mô hình hay bộ đọc riêng, đưa gì vào gói bằng chứng, chọn mô hình nào (≤13B), và ngưỡng từ chối trả lời.

Giới hạn: nhãn v2 là đề xuất của Sonnet, mới kiểm một phần, nên phải chấm lại khi Nhân xác nhận. Mới thử một mô hình (Qwen3.5-4B) trên 24 clip ngắn.

## 10. Đặt vùng hiệu lực lên mặt đường (nền cho M2)

Mục tiêu: vùng hiệu lực phải là một vùng gắn với mặt đường, phủ mọi làn của phần đường cùng chiều đi, bám đường cong và cố định giữa các frame, để M2 kiểm tra được xe khác có nằm trong vùng hay không. Hai bản đầu đều sai cách biểu diễn: bản 1 dùng phép chiếu mặt phẳng với tiêu cự giả định; bản 2 chỉ tô làn của xe mình ±1,75 m, tính lại từng frame. Bản 3 dưới đây là bản dùng.

**Phương pháp** (`src/verdict/geometry/zone_map.py`, notebook Kaggle `verdict-geo-maps`, `scripts/render_zone_video.py --geo`):
1. **Thông số camera và depth:** MoGe-2 cho thông số camera và depth theo mét ở từng frame (cứ 3 frame lấy 1). Tiêu cự ước lượng khoảng 0,69 × chiều rộng ảnh, trong khi bản cũ giả định 0,42.
2. **Quỹ đạo xe:** ORB + essential matrix, chỉ dùng điểm trên vật đứng yên (theo Mask2Former Mapillary), cho hướng và góc quay. Độ dài mỗi bước lấy từ tốc độ đọc trên dashcam, nên trục quãng đường khớp với trục của M1.
3. **Vị trí dọc theo đường:** mỗi pixel mặt đường được chiếu ra tọa độ thế giới bằng depth, thông số camera và vị trí camera, rồi tính (s, độ lệch ngang) so với quỹ đạo.
4. **Phần đường cùng chiều đi:** mặt đường nối với vị trí xe mình, ở mỗi hàng pixel bị chặn bởi dải phân cách, rào chắn, lề đường hoặc vỉa hè. Xe và người trên đường không làm cắt phần đường này.
5. **Vùng trong một frame:** các pixel mặt đường thuộc phần đường cùng chiều đi có s ∈ [s bắt đầu, s kết thúc). Biển cấm đi vào (`road_entry`, Điều 26.3) không có vùng, chỉ vẽ một vạch tại điểm đi vào.
6. **Tách chiều xe chạy:** phần đường cùng chiều đi được cắt ở bên trái theo thứ tự tin cậy:
   - có biển "One way street" thì không cắt;
   - có xe chạy ngược chiều (tốc độ dọc theo đường < −1,5 m/s) mà điểm tiếp đất nằm trên cùng mặt đường với mình, tức đường hai chiều không phân cách, thì cắt cách chiếc xe ngược chiều gần nhất nửa làn;
   - có vạch tim màu vàng thì cắt tại vạch. Dấu hiệu này bị bỏ qua khi chính mặt đường cũng ngả vàng (đèn natri ban đêm);
   - còn lại thì dải phân cách và rào chắn đã giới hạn sẵn, không cắt thêm.

   Trên 24 clip (`results/zone_geometry/direction_cues.md`): 33% frame dùng xe ngược chiều, 1% dùng vạch vàng, 5% là đường một chiều, 61% đã có phân cách hoặc chỉ một chiều.
7. **Xe khác:** YOLO bản COCO + ByteTrack. Lấy điểm tiếp đất của xe (depth ở dải dưới của ô) ra tọa độ thế giới. Xe "trong vùng" khi s nằm trong vùng và điểm tiếp đất thuộc phần đường cùng chiều đi. Xe "đứng yên" khi tốc độ theo tọa độ thế giới dưới 1 m/s trong ít nhất 2 giây. Xe đứng yên trong vùng P.130/P.131 được đánh dấu đỏ.

**Độ chính xác của quỹ đạo** (`scripts/eval_trajectory.py`, `results/zone_geometry/trajectory_report.md`): so quỹ đạo từ visual odometry với GPS in trên dashcam ở cùng các frame, khớp bằng phép xoay + tịnh tiến, không co giãn. **Sai số hình dạng có trung vị 2,7 m, tối đa 5,2 m, trên 14 clip** có ít nhất 4 điểm GPS và quãng đường GPS từ 20 m trở lên. Hai clip (44790612, 4169b9fc) có hướng lệch 30–45° do visual odometry trôi. Độ phân giải của GPS khoảng 1 m.

**Giới hạn:**
- Đường hai chiều không phân cách mà trong khung hình không có xe ngược chiều lẫn vạch vàng thì chưa tách được. Cần nhớ ranh giới từ các đoạn trước trên cùng con đường, hoặc dùng mô hình tìm làn chuyên dụng.
- Trong nút giao lớn, xe đi ngang hoặc rẽ có thể bị coi là xe ngược chiều (ví dụ clip 5913f9d3). Thường thì vùng hiệu lực kết thúc ngay ở nút giao nên ảnh hưởng ít, nhưng cần lọc theo hướng chuyển động.
- Depth và thông số camera đến từ một mô hình ảnh đơn, nên vị trí chỉ chính xác ở mức vài mét. Điều này đủ để biết xe có trong vùng hay không, nhưng chưa đủ để xác định từng làn.
- Luật "đứng yên trong vùng cấm dừng đỗ" chưa có ngoại lệ: xe buýt ở trạm, xe dừng chờ đèn hoặc vì kẹt xe vẫn bị đánh dấu. Phần này là luật của M2, phải đưa vào ASP.
- Chưa có nhãn để chấm "xe X có trong vùng không". Cần gán tay khoảng 200 trường hợp để đo precision và recall.

### 10.1 Bỏ sót biển nhỏ và đọc số tốc độ

Clip 341c6494 không có vùng 70 km/h vì pipeline không tạo được track cho biển này: biển nhỏ, nằm cao bên phải, chỉ thấy rõ trong vài frame, mà detector chỉ chạy mỗi 3 frame với ngưỡng 0,25. Detector có lớp "Speed limit 70", nhưng dữ liệu huấn luyện chủ yếu là biển ở giữa ảnh (biểu đồ nhãn của E1). Detector đọc số tốc độ sai ở cả 8/8 nhãn P.127.

Ba thay đổi, chấm bằng baseline không mô hình B0 trên cùng 24 clip và cùng đáp án (`results/subset_for_test/zones_report_smallsign_final.md`):
1. `configs/experiments/x1_smallsign.yaml`: detector chạy trên mọi frame, ngưỡng 0,15 (notebook Kaggle `verdict-small-signs`).
2. `events.from_tracks`: chỉ sinh `same_family_sign` khi biển sau thật sự là biển khác, tức bắt đầu sau biển trước ít nhất 3 giây và có số khác nếu đã đọc được số. Track trùng của cùng một biển và các biển cùng giàn không còn làm kết thúc vùng của nhau.
3. `scripts/read_speed_crops.py`: RapidOCR đọc số trên ảnh cắt phóng to (phần trong viền đỏ), bỏ phiếu giữa các ảnh cắt. Số này thay cho số đoán từ tên lớp; đọc không được thì để trống.

| | Cấu hình cũ | Cấu hình mới |
| --- | --- | --- |
| Tìm đúng biển (biển xe đã qua) | 22/30 | 27/30 |
| Quyết định kết thúc đúng | 20/22 | 26/27 |
| Kết thúc nhầm | 1 | 0 |
| Số tốc độ đúng (P.127) | 0/8 | 6/8 |
| Biển thừa (phần lớn là biển ngoài phạm vi 9 mã) | 18 | 39 |

Hai ca tốc độ còn sai (688c7015, 7129cec7) là giàn biển có 80 và 60 cho hai loại xe: hệ thống ra cả hai số, còn nhãn chỉ ghi 80. Muốn đúng phải đọc biển phụ loại xe và gán số cho đúng loại xe hoặc làn, tức phần biển theo làn / theo loại xe. Số track tăng từ 82 lên 166 vì một biển bị tách thành nhiều track; việc này chưa làm sai kết quả nhờ thay đổi 2, nhưng nên gộp track ngay trong tracker.

## 11. Lệnh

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
