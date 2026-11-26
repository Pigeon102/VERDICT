# VERDICT: vùng hiệu lực của biển báo theo luật Việt Nam từ video dashcam

*Bản nháp sườn, tiếng Việt, để nhóm viết thêm dần. Thẻ trạng thái: **[CÓ SỐ]** đã có kết quả đo, **[CHỜ SỐ]** đã rõ cách đo nhưng chưa chạy, **[CẦN VIẾT]** chưa có nội dung. Mọi con số trong file này lấy từ `docs/final/` của repo hoặc từ dữ liệu của bộ streetview; không có số nào được bịa để điền chỗ trống.*

---

## 0. Luận điểm chính (main point)

Nhận diện biển báo thì đã có nhiều công trình. Điều chưa ai làm là trả lời: **biển này có hiệu lực ở đâu trên đường, tới đâu thì hết, với làn nào và loại xe nào, theo đúng luật Việt Nam**. Điều đó cần luật, không chỉ cần thị giác: điểm kết thúc, các ngoại lệ (ngõ hẻm không kết thúc vùng, biển cấm đi vào không có vùng) và biển phụ đều do văn bản QCVN 41:2024 quy định.

Chúng tôi đưa ra:

1. **Phương pháp** kết hợp perception và VLM cho luật Việt Nam: các mô hình perception tạo bằng chứng có ID, VLM chỉ điền một biểu mẫu từ bằng chứng đó, ontology kiểm câu trả lời và ASP quyết định vùng hiệu lực, từ chối khi thiếu căn cứ.
2. **Ontology** QCVN 41:2024 ở dạng máy đọc được, có kiểu vùng, sự kiện kết thúc, biển phụ và các ngoại lệ.
3. **Bộ dữ liệu** dashcam Việt Nam có nhãn vùng hiệu lực.
4. **Baseline và benchmark** để các phương pháp sau so sánh được.

Thông điệp không phải "VLM giải quyết được", mà là ngược lại và có bằng chứng: VLM một mình trích bằng chứng không tồn tại (**[CÓ SỐ]** 1/30 vùng đúng), cần perception và luật bao quanh nó mới dùng được (20/30), và vẫn chưa hơn detector ở mã biển. Giá trị còn lại của VLM phải được chứng minh ở những dữ kiện detector không cho được (biển phụ, nút giao so với ngõ hẻm, biển có áp cho đường của mình không). Đó là chỗ benchmark của chúng tôi hướng tới.

## 1. Bảng đóng góp và bằng chứng (dùng để theo dõi tiến độ)

| # | Đóng góp | Bằng chứng đã có | Còn thiếu | Nhãn / việc cần để có |
| --- | --- | --- | --- | --- |
| C1 | Ontology QCVN 41:2024 với kiểu vùng, kết thúc, ngoại lệ | 53 biển + 7 biển phụ; 48 test ASP **[CÓ SỐ]** | Mục `verified: false` của biển theo làn; đối chiếu văn bản gốc | Nhân tra văn bản (K3, K4 trong `04_du_lieu_can_gan.md`) |
| C2 | Bộ dữ liệu có nhãn vùng hiệu lực | Streetview: 45 clip × 3 phút, 135,6 phút, 7 chuỗi liền, 75 quy định (mã + frame) **[CÓ SỐ]**; 24 clip RoadBuddy nhãn v2 | Điểm kết thúc, làn, biển phụ, frame xe đi ngang biển; độ đồng thuận hai người | Lượt 1 của kế hoạch gán nhãn; gán lặp 20% |
| C3 | Phương pháp perception + VLM + ASP | E3, E4, E6 trên 24 clip **[CÓ SỐ]** (xem mục 6, có lưu ý) | Chạy trên tập giữ riêng; benchmark VLM trên dữ kiện loại I | Nhãn Q1–Q7 |
| C4 | Baseline và benchmark | Z0, Z1, I0–I4, B0 đã định nghĩa; một phần đã chạy trên 24 clip | Chạy trên bộ streetview; kiểu MapDR; VLM lớn cho I0 | Cùng nhãn lượt 1 |

## 2. Tóm tắt (bản nháp)

Biển báo giao thông quy định không chỉ ở nơi camera nhìn thấy chúng: hiệu lực kéo dài sau khi biển khuất và chấm dứt tại những điểm do luật định, tùy loại biển. Chúng tôi giới thiệu bài toán xác định *vùng hiệu lực* của biển báo theo QCVN 41:2024 từ video dashcam một camera trong giao thông hỗn hợp Việt Nam. Chúng tôi đề xuất một phương pháp mà perception tạo bằng chứng có ID, mô hình ngôn ngữ-thị giác chỉ điền biểu mẫu từ bằng chứng đó, còn ontology và ASP kiểm chứng và quyết định, từ chối kết luận khi thiếu căn cứ. Chúng tôi công bố ontology QCVN 41:2024 (53 biển, 7 biển phụ), một bộ dữ liệu dashcam [X] clip, [Y] phút với nhãn vùng hiệu lực, và các baseline. Trên bộ dữ liệu này, [KẾT QUẢ CHÍNH: CHỜ SỐ]. VLM đứng một mình chỉ đạt 1/30 vùng đúng trên thử nghiệm sơ bộ, trong khi cùng VLM đặt trong khung bằng chứng và luật đạt 20/30.

## 3. Giới thiệu **[CẦN VIẾT]**

Ý chính các đoạn (viết khi có hình):

- Ví dụ mở đầu: P.131a (cấm đỗ xe) vẫn còn hiệu lực sau khi biển đã khuất khỏi khung hình, và chỉ kết thúc ở nút giao kế tiếp; một biển cấm đi vào (P.102) cắm ở đầu dải phân cách thì có áp cho đường của xe mình hay không. Một hệ thống chỉ nhìn khung hình sẽ sai ở cả hai.
- Ba thách thức: (i) luật quyết định vùng, không phải thị giác; (ii) quy định theo làn và loại xe, kể cả biển đặt bên đường; (iii) giao thông hỗn hợp nhiều xe máy, biển bị che.
- Khoảng trống so với MapDR (gán luật với làn trên bản đồ HD, không xác định hiệu lực tới đâu), benchmark VLM của arXiv 2503.21505 (hỏi trên từng ảnh) và DashCop (vi phạm xe hai bánh, không xét biển).
- Đóng góp C1–C4 theo mục 0.
- Hình 1: một khung hình dashcam có vùng hiệu lực vẽ lên mặt đường (đã có sẵn demo `results/zone_videos/VERDICT_demo_full.mp4`).

## 4. Công trình liên quan **[CẦN VIẾT]**

Nhóm: nhận diện biển báo; luật và làn (MapDR); VLM cho lái xe và benchmark (DriveLM, DDL, arXiv 2503.21505); đưa perception vào LLM (chữ, token, Q-Former); logic luật giao thông; theo dõi và vi phạm trong giao thông hỗn hợp (DashCop). Một bảng so sánh tính năng: hiệu lực theo thời gian / có suy luận luật / giao thông hỗn hợp / một camera. Danh sách nguồn có sẵn ở cuối `docs/final/03_tong_the/13_rui-ro.md`.

## 5. Bài toán

**Đầu vào:** video từ một camera dashcam, chỉ RGB. **Đầu ra:** với mỗi quy định `r = (code, θ)`: điểm xe đi ngang biển, điểm kết thúc và lý do, làn và loại xe áp dụng; hoặc cờ `open` nếu video hết trước khi vùng kết thúc (censoring); cùng với kết luận `Violation / Compliant / Abstain` kèm bằng chứng cho các vi phạm trong phạm vi.

Định nghĩa hình thức của vùng, tập kết thúc `Term(code)` và kết luận ba giá trị nằm ở `docs/final/03_tong_the/02_ly-thuyet.md` (2.1–2.4). Điểm cần nêu trong bài:

- Vùng bắt đầu ở nơi xe đi ngang biển, không phải nơi camera thấy biển lần đầu.
- Ngõ hẻm không thuộc `Term` (Điều 26.9); P.101 / P.102 không có vùng mà chỉ có ràng buộc tại điểm đi vào (Điều 26.3). Ngoại lệ ngõ hẻm có trong ontology và luật, nhưng việc tự động phân biệt ngõ hẻm với nút giao và đo nó **hoãn sang công việc sau** (chốt 27/11, xem mục 11).
- Kết luận từ chối an toàn: nếu mọi fact được khẳng định đều đúng thì mọi kết luận đưa ra đều đúng; cận trên của xác suất sai là tổng xác suất sai của các tiền đề được khẳng định (Mệnh đề 1 trong tài liệu; giả thiết: các ngưỡng đã hiệu chỉnh trên tập hiệu chỉnh và phân phối test tương đương).

Phạm vi mã (chốt 25/10): P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a; thêm P.127b/c và R.412 cho luật theo làn và loại xe. Tốc độ vi phạm nằm ngoài phạm vi (không có nguồn tốc độ đáng tin).

## 6. Ontology **[CÓ SỐ một phần]**

- Nguồn: QCVN 41:2024/BGTVT. Mỗi biển là một entry YAML (`ontology/entries/*.yaml`), build thành bảng ánh xạ lớp detector (`ontology/build/class_map.csv`).
- Nội dung mỗi entry: mã, tên, kiểu vùng (`extent kind`: segment, road_entry, marker, ...), sự kiện kết thúc cho phép, biển phụ cho phép, điều khoản gốc.
- Quy mô: 53 biển + 7 biển phụ; bộ luật ASP có 48 test. Hai trường mới cho biển theo làn: `panels` (ô thứ i áp cho làn i) và `reserved_for` (loại xe được đi). Các entry biển theo làn còn `verified: false`.
- Ngoại lệ được mã hóa: Điều 26.3 (biển đi vào) và Điều 26.9 (ngõ hẻm).
- **[CẦN VIẾT]** bảng ví dụ một entry đầy đủ; thống kê theo nhóm biển; quy trình kiểm chứng với văn bản gốc.

## 7. Bộ dữ liệu

### 7.1 Nguồn

| Bộ | Mô tả | Dùng cho |
| --- | --- | --- |
| RoadBuddy | Clip ngắn 4–12 s (24 clip có nhãn v2) | Phát triển perception; kiểm tra khoảng cách (có GPS) |
| Streetview (mới) | Dashcam tự quay ở TP.HCM, 09/09/2026, 11:45–14:45, 1280×720, ~24,9 fps | Đánh giá vùng hiệu lực trên video dài |
| 315 video vòng 2, YouTube | Chưa có trong repo local; bổ sung ban đêm, biển phụ, biển hết | **[CẦN VIẾT]** |

Lý do cần video dài: 24 clip RoadBuddy chỉ có một vùng kết thúc *bên trong* clip trên 42 vùng (theo `01_proposal.md`), nên không đo được điểm kết thúc.

### 7.2 Streetview **[CÓ SỐ]**

- 45 clip × 3 phút = 135,6 phút, tạo thành 7 chuỗi liền (30, 3, 15, 27, 6, 33, 21 phút); các khoảng hở là 16 clip không có biển trong phạm vi và 5 clip trong hầm, đã bị loại.
- 75 quy định đã gán: P.102 27, P.131a 24, P.130 19, P.127 5.
- Quy trình gán nhãn (để viết trong bài): bước 1, detector biển chạy 4 fps, ngưỡng 0,35, tự sinh bản nháp (frame detect đầu tiên làm `sign_frame`); bước 2, người xem từng crop và loại biển sai hoặc trùng (114 → 83 quy định); bước 3, 37 crop quá mờ được người chọn tay lại từ các frame phóng to (8 bị xóa, 8 đổi mã); bước 4, `sign_frame` được dời sang frame biển to nhất trong 3 giây sau đó. Kết quả: 46 quy định khớp rõ, 29 chọn tay từ crop mờ.
- Giới hạn cần nêu trong mục Limitations: một camera, một ngày, ban ngày; chỉ 4 mã biển; chỉ có mã + frame (chưa có điểm kết thúc, làn, biển phụ).

### 7.3 Nhãn còn phải gán **[CHỜ SỐ]**

Theo `docs/final/04_du_lieu_can_gan.md`: lượt 1 (frame xe đi ngang biển, điểm kết thúc và lý do, biển có áp cho đường mình không, biển phụ, ô↔làn); gán lặp 20% để đo độ đồng thuận. **Thay đổi 27/11:** không gán mọi chỗ mở dọc đường trên cả bộ (mục 3 của danh sách nhãn thiếu). Thay vào đó, người gán điểm kết thúc dùng một quy tắc thô (nút giao = có đường cắt ngang đủ rộng cho ô tô đi qua; còn lại là ngõ hoặc lối vào nhà) và chỉ gắn cờ "ngõ" ở các chỗ mở nằm bên trong vùng. Mục này của bài sẽ cập nhật khi từng loại nhãn xong. Bảng thống kê cuối cùng: số quy định theo mã, số kết thúc trong clip so với `open`, số biển theo làn, số biển phụ, kappa giữa hai người.

## 8. Phương pháp

Luồng: video → perception (bằng chứng có ID) → VLM điền biểu mẫu → validator theo ontology → ASP → vùng hiệu lực và kết luận.

1. **Perception tạo bằng chứng.** YOLO26-M cho biển (E1: mAP50:95 0,86, 36 ms/ảnh) cộng ByteTrack; OCR cho số trên biển; luật gộp biển trùng; vị trí xe đi ngang biển trên trục quãng đường `s`; sự kiện dọc đường. Mỗi dữ kiện là một mục có ID để truy ngược.
2. **VLM điền biểu mẫu.** Với mỗi biển ứng viên, VLM chỉ trả về JSON (mã, tham số, sự kiện kết thúc, ID bằng chứng); chỉ trả lời các câu hỏi loại I mà code và model chuyên biệt không giải quyết được (Q1–Q7 trong `02_luong_he_thong.md`).
3. **Validator và ASP.** Validator kiểm theo thứ tự: mã có trong ontology; biển phụ hợp lệ; sự kiện kết thúc hợp lệ với loại biển; ID bằng chứng có thật. ASP (clingo) suy ra vùng, áp ngoại lệ, và đưa ra `Abstain` kèm lý do khi thiếu tiền đề. Trong thí nghiệm sơ bộ, cả 14 lần VLM đổi mã của detector đều sai và đều bị validator chặn.
4. **Phân loại fact D / H / I** (tất định / có head chuyên biệt / cần VLM): cơ sở để quyết định VLM được phép quyết định cái gì.
5. **Mở rộng (không nằm trong luận điểm chính, ghi như hướng đi):** kênh latent đưa bằng chứng từ các model chuyên biệt thẳng vào VLM. Chỉ đưa vào bài như một thí nghiệm nếu có kết quả; nếu không thì mục này thành future work.

**[CẦN VIẾT]** hình kiến trúc; một ví dụ chạy từ đầu đến cuối trên một clip streetview (ví dụ MOVI1598: ngõ hẻm có P.131a).

## 9. Thí nghiệm

### 9.1 Baseline (đủ cho bài đầu tiên)

| Mã | Phương pháp | Trả lời câu hỏi |
| --- | --- | --- |
| Z0 | Vùng = các frame thấy biển | Mức thấp nhất |
| Z1 | Biển → chỗ mở kế tiếp, không phân biệt ngõ hẻm, không biết biển hết | Giá trị của luật QCVN |
| I0 | VLM nhìn frame thô, không perception | Có cần perception không |
| B0 | Perception + luật, fact loại I lấy mặc định hoặc từ chối | Có cần VLM không |
| VERDICT | Perception + VLM + validator + ASP | Phương pháp đề xuất |
| MapDR-style | Trích luật + gán làn, không suy luận vùng theo thời gian | So với công trình gần nhất (dựng lại theo bài báo) |
| I0-lớn **(đề xuất)** | VLM lớn (Gemini hoặc ≥ 30B) cho I0 | Chống phản bác "baseline VLM yếu" khi chỉ có Qwen3.5-4B |

### 9.2 Metric

Đúng quy định (mã và tham số); trạng thái kết thúc (`open` / khớp nhãn); kết thúc nhầm; sai số điểm bắt đầu / kết thúc; Zone IoU; đường coverage–risk cho từ chối. **Lưu ý:** streetview không có GPS hay tốc độ, nên sai số tính bằng mét chỉ báo trên RoadBuddy; trên streetview báo theo frame / giây.

### 9.3 Kết quả đã có (24 clip RoadBuddy) **[CÓ SỐ, có lưu ý]**

| Thí nghiệm | Kết quả |
| --- | --- |
| E3 perception | Tìm đúng biển 22 → 27/30; số tốc độ 0 → 6/8; kết thúc nhầm 1 → 0 |
| E4 vùng end-to-end | 27/30 vùng đúng; quyết định kết thúc 26/27 (trục `s` là tốc độ hằng số 8 m/s) |
| E5 telemetry | Quãng đường lệch 8% (trung vị) so với GPS trên 17 clip |
| E6 VLM | I0 1/30, I1 6/30, I4 20/30 vùng đúng; B0 (perception mới) 27/30 |

**Lưu ý bắt buộc khi đưa vào bài:** các ngưỡng của E3 (ngưỡng 0,15, "biển cùng họ cách ≥ 3 s") được chỉnh trên chính 24 clip này, và nhãn v2 chưa được người xác nhận hết. Phải đo lại trên tập giữ riêng trước khi báo như kết quả chính.

### 9.4 Kết quả chờ **[CHỜ SỐ]**

- Bảng chính: Z0 / Z1 / I0 / B0 / VERDICT trên streetview (và RoadBuddy giữ riêng), theo từng mã biển.
- Benchmark VLM trên dữ kiện loại I (biển phụ, nút giao so với ngõ hẻm, áp cho đường mình không).
- Ablation: bỏ perception, bỏ VLM, bỏ validator, bỏ ASP, bỏ từ chối.
- Coverage–risk.

## 10. Phân tích **[CẦN VIẾT]**

Lỗi điển hình (đã có ví dụ thật từ rà nhãn: 5/7 điểm kết thúc nằm ở nút giao *trước* chỗ xe đi ngang biển); VLM tin chữ hơn ảnh (E6); nhầm P.130 và P.131a ở ảnh mờ (VLM hay chọn P.130); P.102 trên đầu dải phân cách có thật sự áp cho đường của xe mình hay không.

## 11. Hạn chế

Chưa có bộ phát hiện nút giao / ngõ hẻm tự động (P8) và chưa đo riêng phần ngõ hẻm; nhãn ngõ chỉ gắn cờ bên trong vùng nên số mẫu nhỏ (future work). Một camera, một ngày, chỉ ban ngày; 4 mã biển trong bộ mới; chưa có tốc độ hay GPS cho streetview; nhãn kết thúc và làn còn đang gán; 29/75 nhãn mã biển chọn tay từ crop mờ; baseline VLM nhỏ; kết quả sơ bộ đo trên tập đã dùng để chỉnh ngưỡng.

## 12. Kết luận **[CẦN VIẾT]**

## Cần chốt trước khi viết tiếp

0. **Đã chốt 27/11:** hoãn phần ngõ hẻm (detector P8, câu Q5, gán mọi chỗ mở). Z1 giữ làm baseline "mọi chỗ mở đều kết thúc vùng"; lợi thế so với Z1 chỉ báo trên các chỗ mở trong vùng đã gắn cờ.

1. **Thống nhất số liệu 24 clip.** `01_proposal.md` ghi chỉ 1/42 vùng kết thúc trong clip; bản nhãn của bộ `subset_for_test` bên mình có 7/30 vùng có điểm kết thúc. Hai con số thuộc hai phiên bản nhãn khác nhau; cần chọn một và ghi rõ nguồn.
2. **P.101 / P.102:** chấm như ràng buộc tại điểm đi vào, hay đưa ra ngoài phạm vi vùng (câu hỏi mở trong `13_rui-ro.md`). Ảnh hưởng 27/75 quy định của streetview.
3. **Nơi đăng và ngôn ngữ cuối cùng** (báo cáo môn học hay hội nghị / tạp chí); bản nháp này viết tiếng Việt để nhóm sửa nhanh.
4. **Có thêm VLM lớn cho I0 hay không** (đề xuất: có, vì rẻ và chặn phản bác baseline yếu).
