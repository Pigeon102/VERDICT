# Script thuyết trình: báo cáo tiến độ tháng 10 (toàn bộ deck)

Lời nói cho từng slide của file `docs/slides/VERDICT_progress_oct_v3.pptx` (21 slide). Tiêu đề slide giữ nguyên tiếng Anh như trên slide.

Cách đọc tài liệu này:
- Phần trong khung trích dẫn là lời nói.
- Ghi chú *in nghiêng* là chỉ dẫn: chỉ vào đâu trên slide, chỗ nào nói chậm, thiếu giờ thì bỏ gì.
- Slide có dấu **[rút gọn]** là phần giữ lại khi chỉ có khoảng 7 phút.
- Cuối tài liệu có các câu hỏi dễ gặp.

Thời lượng đầy đủ: khoảng 15 phút.

---

## Phần 1. Mục tiêu và những gì đã xong

### Slide 1. Title (khoảng 15 giây) [rút gọn]

> Em chào thầy. Nhóm 6 gồm Nguyễn Thiện Nhân và Đặng Võ Minh Nhựt xin báo cáo tiến độ đề tài VERDICT. Hôm nay nhóm trình bày hai phần: những việc đã hoàn thành, và kiến trúc chi tiết từng bước mà nhóm đề xuất chốt cho Milestone 1.

### Slide 2. Goal (khoảng 1 phút) [rút gọn]

> Mục tiêu của đề tài nằm trong câu đầu tiên trên slide: từ một video camera hành trình, xác định những luật giao thông nào đang có hiệu lực trên từng đoạn đường, và mỗi kết luận đều dẫn được về điều khoản trong quy chuẩn.
>
> Bài toán này khó ở chỗ biển báo không chỉ có hiệu lực tại chỗ cắm biển. Ví dụ, biển cấm dừng đỗ vẫn còn hiệu lực sau khi xe đi qua biển, cho đến nút giao tiếp theo hoặc đến biển hết cấm. Muốn biết xe có vi phạm hay không, trước hết phải biết luật đang áp dụng tới đâu. Nhóm gọi đoạn đường đó là vùng hiệu lực của biển.
>
> *Chỉ vào chuỗi ba ô.* Đầu vào chỉ có video dashcam, không có GPS hay bản đồ. Hệ thống nhìn biển báo và con đường, rồi suy luận theo luật. Đầu ra cho mỗi biển là: luật bắt đầu ở đâu, kết thúc ở đâu, vì sao kết thúc, và theo điều khoản nào.
>
> Đề tài có ba đóng góp: ontology, tức quy chuẩn QCVN 41:2024 viết thành dữ liệu máy đọc được; bộ dữ liệu video dashcam Việt Nam có gán vùng hiệu lực; và pipeline kết hợp nhận diện hình ảnh, mô hình ngôn ngữ thị giác và luật logic, trong đó mọi câu trả lời đều được kiểm tra và giải thích được.

*Nếu thầy hỏi về vi phạm: Milestone 1 dừng ở vùng hiệu lực; kiểm hành vi của xe trong vùng là Milestone 2.*

### Slide 3. Progress at a Glance (khoảng 40 giây) [rút gọn]

> Tóm tắt nhanh, nhóm đã xong ba việc.
>
> Dataset: có 377 clip chứa ít nhất một biển trong phạm vi 9 biển nhóm đã thống nhất, sẵn sàng để gán nhãn.
>
> Ontology: 37 biển, viết từ QCVN 41:2024, mỗi biển gắn với điều khoản và số trang gốc.
>
> Kế hoạch: pipeline gồm 10 bước, mỗi bước đã có phương pháp, danh sách model để so sánh, và cách đo.
>
> Phạm vi gồm 9 biển cấm và biển hết cấm: giới hạn tốc độ, cấm vượt, cấm dừng đỗ, cấm đi vào, và các biển hết cấm tương ứng.

### Slide 4. Done: Dataset Collection (khoảng 1 phút)

> Đây là số clip tìm được cho từng biển trong phạm vi, từ hai nguồn: bộ RoadBuddy và mẫu video dashcam trên YouTube. Màu xanh là RoadBuddy, màu cam là YouTube.
>
> *Chỉ vào khung bốn biển trên cùng.* Bốn biển có nhiều dữ liệu nhất: cấm dừng đỗ P.130 với 245 clip, giới hạn tốc độ P.127 với 152 clip, cấm đỗ P.131a với 118 clip, và P.102 với 75 clip.
>
> *Chỉ vào phần dưới.* Phía dưới là những chỗ còn thiếu, nhóm nói rõ luôn. DP.134 chỉ có 5 clip. DP.135 và P.125 chưa tìm thấy clip nào ở cả hai nguồn. DP.133 và P.101 chưa có lớp trong detector hiện tại nên chưa đếm được. Với các biển này, nhóm sẽ tìm thêm từ video YouTube dài.
>
> Lưu ý: đây là dữ liệu đã thu thập và lọc theo phạm vi, chưa phải tập đã gán nhãn vùng hiệu lực. Gán nhãn là việc của các tuần tới.

### Slide 5. Done: Sign Detector Comparison (khoảng 1 phút)

> Nhóm đã so ba detector biển báo trên cùng một bộ dữ liệu: YOLO26-M, RF-DETR-M và RT-DETRv4-M.
>
> YOLO26-M cho kết quả tốt nhất về tổng thể: mAP50-95 đạt 0,86, cao hơn hai model còn lại. Recall với biển nhỏ đạt 0,82, cũng cao nhất. Đây là điểm quan trọng vì trên dashcam, biển thường xuất hiện nhỏ và ở xa. YOLO26-M cũng nhanh nhất, khoảng 36 mili giây mỗi ảnh, gần 28 khung hình mỗi giây, và dùng ít bộ nhớ.
>
> *Chỉ vào hàng ảnh bên dưới.* Hàng ảnh này so kết quả của từng model với nhãn đúng trên cùng một khung hình.
>
> Cần nói rõ: RF-DETR dừng sớm ở epoch 22 và RT-DETRv4 bị dừng tay ở epoch 16, nên so sánh chưa hoàn toàn cân bằng. Nhóm chọn YOLO26-M làm mặc định vì vừa chính xác vừa nhanh, nhưng vẫn giữ hai model kia trong benchmark.

### Slide 6. Done: Ontology (khoảng 1 phút 15 giây) [rút gọn]

> Việc thứ ba đã xong là ontology. Đây là một mục trong công cụ duyệt ontology của nhóm, lấy ví dụ biển P.130, cấm dừng và đỗ xe.
>
> *Chỉ vào hình bên trái.* Bên trái là vị trí của biển trong cây phân loại và các quan hệ của nó: loại vùng hiệu lực là theo đoạn đường; vùng có thể kết thúc ở bốn chỗ là nút giao, biển DP.135 hết tất cả lệnh cấm, vị trí quy định dừng đỗ, hoặc hết độ dài ghi trên biển phụ; biển này nhận sáu loại biển phụ như độ dài, khoảng cách, hướng, loại xe, thời gian; và nó được viết ra từ Điều 26.8 và Phụ lục B.30.
>
> *Chỉ vào hình bên phải.* Bên phải là định nghĩa và đoạn văn gốc trong QCVN mà mục này được viết từ đó. Mỗi thông tin trong ontology đều trích được về điều khoản và số trang.
>
> Cả 37 biển đều được viết theo cùng một cách. Sau đó ontology được dịch thành các fact cho phần luật logic, và phần này đã có 48 bài kiểm thử.

*Nhấn mạnh: mọi thứ trong ontology đều dẫn về văn bản gốc, không phải nhóm tự đặt ra.*

### Slide 7. Remaining Tasks (khoảng 45 giây)

> Đây là các việc còn lại theo thứ tự.
>
> Đầu tiên là chạy toàn bộ pipeline trên clip thật để có vùng hiệu lực đầu tiên từ video. Tiếp theo là huấn luyện detector chung cho biển chính và biển phụ, mô hình tìm nút giao, đồng thời gán nhãn dữ liệu. Sau đó đánh giá phần nhận diện và chọn 2 đến 3 mô hình ngôn ngữ thị giác. Bước thứ tư là so sánh các mô hình và kiểm chứng hai giả thuyết nghiên cứu. Rồi đóng băng tập kiểm tra và so pipeline đầy đủ với các baseline. Cuối cùng là đánh giá cuối và viết báo cáo.

---

## Phần 2. Kiến trúc từng bước

### Slide 8. Pipeline Overview (khoảng 1 phút) [rút gọn]

> Đây là toàn bộ luồng xử lý, gồm 10 bước chia làm hai nhóm.
>
> *Chỉ vào hàng trên.* Hàng trên là phần nhận diện, từ bước 1 đến bước 4: tiền xử lý video và đọc tốc độ, phát hiện biển chính và biển phụ, đọc nội dung biển phụ, và tìm những chỗ có thể làm hết hiệu lực như nút giao hay biển hết cấm.
>
> *Chỉ vào hàng dưới.* Hàng dưới là phần suy luận, từ bước 5 đến bước 9: gom mọi thứ vào một scene graph, dựng gói bằng chứng cho từng biển, cho mô hình ngôn ngữ thị giác điền vào một biểu mẫu cố định, kiểm câu trả lời theo ontology, và cuối cùng luật logic viết bằng ASP quyết định vùng hiệu lực. Bước 10 là chấm điểm.
>
> Ý chính của kiến trúc nằm ở dòng cuối slide: mô hình đọc bằng chứng và quyết định sự thật, ví dụ đây là biển gì, nút giao này có thật không; còn luật lấy từ quy chuẩn kiểm câu trả lời và quyết định vùng hiệu lực. Mô hình không tự quyết định luật.

*Đây là slide quan trọng nhất phần 2, nói chậm câu cuối.*

### Slide 9. Step 1. Pre-processing and Telemetry (khoảng 50 giây)

> Bước 1 làm hai việc. Thứ nhất là cắt video YouTube tại những chỗ đã bị dựng lại, vì vùng hiệu lực không được kéo qua chỗ cắt.
>
> Thứ hai là đọc thông tin in trên hình. *Chỉ vào dải chữ phóng to.* Nhiều dashcam in tốc độ, tọa độ và giờ ở cạnh dưới khung hình. Nhóm tìm dải chữ này vì nó đứng yên qua các frame, đọc bằng OCR vài lần mỗi giây, lọc bỏ các giá trị vô lý, rồi cộng tốc độ nhân thời gian để ra quãng đường.
>
> *Chỉ vào khung Output.* Kết quả cho mỗi frame gồm tốc độ, quãng đường và giờ. Nguyên tắc ở đây là: không có dải chữ thì quãng đường và giờ để trống, không đoán, và những kết luận cần tới chúng sẽ được báo là chưa xác định.
>
> Nhóm so Tesseract, PP-OCRv6 và một mô hình thị giác nhỏ, đo bằng sai số tốc độ và sai số quãng đường trên đoạn 200 mét đến 1 km.

### Slide 10. Step 2. Sign and Plate Detection (khoảng 50 giây)

> Bước 2 dùng một detector duy nhất để phát hiện cùng lúc biển chính và biển phụ. Biển phụ được chia lớp theo loại nội dung: chữ, mũi tên hay hình loại xe. Nhờ vậy bước sau biết phải đọc biển phụ bằng cách nào.
>
> Một tracker theo dõi từng biển qua các frame. Biển phụ được ghép với biển chính nằm ngay phía trên nó, và việc ghép được bỏ phiếu qua nhiều frame cho chắc.
>
> *Chỉ vào khung Output.* Với mỗi biển, detector giữ lại vài mã có khả năng nhất kèm xác suất, ví dụ P.130 với 0,92 và P.131a với 0,05, chứ không chỉ một đáp án. Điều này quan trọng cho giả thuyết nghiên cứu ở phần sau.
>
> Nhóm so YOLO26, RF-DETR và RT-DETRv4; tracker là TrackTrack và BoT-SORT. Đo bằng mAP, recall với biển phụ nhỏ, và tỉ lệ ghép đúng biển phụ với biển chính.

### Slide 11. Step 3. Reading Supplementary Plates (khoảng 50 giây)

> Bước 3 đọc nội dung biển phụ. Loại biển phụ từ bước 2 quyết định cách đọc. *Chỉ vào bảng.*
>
> Biển chữ như khoảng cách hay thời gian được đọc bằng OCR, rồi một bộ ngữ pháp nhỏ chuyển chữ thành giá trị có kiểu: "6h-22h" thành khung giờ từ 6 giờ đến 22 giờ. Mũi tên và hình loại xe là tập đóng trong QCVN, nên một bộ phân loại ảnh nhỏ là đủ. Mô hình ngôn ngữ thị giác chỉ được dùng cho biển nhiều tầng hoặc khó đọc.
>
> *Chỉ vào khung Output.* Kết quả giữ cả chuỗi gốc đọc được, độ tin cậy, và giá trị đã chuẩn hóa.
>
> Nhóm không mặc định là OCR tốt hơn mô hình ngôn ngữ thị giác. Vì vậy phương án cho mô hình đọc toàn bộ biển phụ cũng được đưa vào so sánh, bên cạnh PP-OCRv6, VietOCR và PaddleOCR-VL. Đo bằng tỉ lệ đọc đúng hoàn toàn giá trị.

### Slide 12. Step 4. End Events (khoảng 1 phút) [rút gọn]

> Bước 4 tìm những chỗ có thể làm vùng hiệu lực kết thúc. Theo Điều 26, vùng kết thúc tại nút giao, tại biển hết cấm như DP.135, tại vị trí quy định dừng đỗ đối với biển cấm đỗ, hoặc khi hết độ dài ghi trên biển phụ.
>
> *Chỉ vào dòng tô xanh.* Dòng tô xanh là điểm đáng chú ý nhất. Theo Điều 26.9, chỗ giao với ngõ, hẻm hay lối vào cơ quan không làm hết hiệu lực. Nếu hệ thống nhầm một con hẻm thành nút giao, nó sẽ cắt vùng hiệu lực quá sớm. Vì vậy ngõ hẻm được phát hiện như một lớp riêng, chính là để không bị tính là nút giao.
>
> Mô hình tìm nút giao dùng đặc trưng ảnh từ C-RADIOv4 lấy vài lần mỗi giây, cộng một mô hình nhỏ theo thời gian, huấn luyện trước trên bộ Honda Scenes. Nhóm so với các bộ mã hóa ảnh khác và với việc hỏi mô hình ngôn ngữ thị giác trên khung hình chính. Đo bằng tỉ lệ tìm đúng sự kiện trong sai số 1 giây, và số nút giao báo nhầm trên mỗi km.

### Slide 13. Step 5. Scene Graph Schema (khoảng 45 giây)

> Bước 5 gom kết quả của bốn bước trước vào một bản ghi duy nhất cho mỗi đoạn video, gọi là scene graph. *Chỉ vào khung schema.* Trong đó có thông tin xe theo từng frame, các biển, các biển phụ, các sự kiện, và quan hệ giữa chúng, ví dụ biển phụ SUB1 thuộc biển S1.
>
> Có bốn quy tắc. Mọi đối tượng đều có ID, khoảng frame, độ tin cậy và tên model đã tạo ra nó. Giá trị không đo được thì để null, không bịa. Vị trí chính là số frame; quãng đường bằng mét chỉ có khi đọc được tốc độ. Và đây là đầu vào duy nhất của phần suy luận; phần sau không nhìn gì ngoài bản ghi này và video gốc.

### Slide 14. Step 6. Evidence Packet (khoảng 50 giây)

> Bước 6 dựng gói bằng chứng cho từng biển, tức là những gì mô hình ngôn ngữ thị giác được xem.
>
> *Chỉ vào chuỗi ô.* Nhóm thêm thông tin vào gói từng lớp một: chỉ có frame, rồi thêm ảnh cắt của biển và biển phụ, rồi thêm dự đoán của detector và chữ trên biển phụ, rồi thêm các sự kiện dọc đường theo thứ tự, cuối cùng thêm luật của biển đó lấy từ ontology. Thêm từng lớp như vậy để đo được mỗi lớp đóng góp bao nhiêu.
>
> *Chỉ vào khung gói đầy đủ.* Đây là gói đầy đủ cho biển S1: mã biển kèm xác suất, biển phụ, các sự kiện sau biển kèm thời gian, một fact tính sẵn là J2 là nút giao đầu tiên sau S1, và luật của P.130.
>
> Ngoài nội dung, nhóm còn so cách viết gói: viết thành câu, viết dạng JSON, hay vẽ ID trực tiếp lên khung hình.

### Slide 15. Research Hypotheses (khoảng 1 phút 15 giây) [rút gọn]

> Phần nghiên cứu chính của đề tài nằm ở hai giả thuyết này.
>
> Giả thuyết 1 về độ tin cậy. Phần nhận diện luôn cho biết nó chắc chắn tới đâu, ví dụ 92%. Nhóm cho rằng mô hình chưa được huấn luyện sẽ bỏ qua những con số này, và chỉ thật sự dùng chúng sau khi được huấn luyện trên dữ liệu tổng hợp có nhiễu. Nhóm cũng so với một cách đơn giản hơn: đặt ngưỡng ngay trong luật logic. Nếu cách đơn giản đó tốt bằng thì giả thuyết bị bác.
>
> Giả thuyết 2 về chữ sai. Khi chữ trong gói bằng chứng bị sai, ví dụ OCR đọc nhầm biển phụ, mô hình có tin chữ hơn tin hình ảnh không. Các nghiên cứu trước cho thấy mô hình thường theo chữ, nhưng chưa ai đo trong bối cảnh này.
>
> Mỗi giả thuyết đều có một kết quả cụ thể mà nếu xảy ra thì nhóm sai. Lý do hai câu hỏi này đáng làm là chưa có nghiên cứu nào kiểm tra chúng một cách có kiểm soát cho chuỗi từ nhận diện sang mô hình ngôn ngữ.

*Đây là chỗ nên hỏi ý kiến thầy: hai giả thuyết này có đủ làm đóng góp chính không.*

### Slide 16. Step 7. VLM Answer Form (khoảng 1 phút)

> Bước 7 là mô hình ngôn ngữ thị giác, viết tắt VLM. *Chỉ vào khung bên trái.* Mô hình không viết câu trả lời tự do mà chỉ điền vào biểu mẫu cố định này: biển là mã gì, biển phụ có nghĩa gì, sự kiện nào là thật, và sự kiện nào làm vùng hiệu lực kết thúc. Mọi chỗ đều trỏ về ID trong gói bằng chứng.
>
> Biểu mẫu được sinh từ ontology và quá trình sinh chữ bị ràng buộc, nên câu trả lời luôn đúng định dạng. Mô hình chỉ quyết định sự thật, không quyết định luật, và không tự viết lời giải thích.
>
> *Chỉ vào bảng.* Nhóm sẽ benchmark các model mới, tất cả từ 13 tỉ tham số trở xuống để chạy được trên một card RTX 3090: Qwen3.5, Qwen-Drive là bản tinh chỉnh cho lái xe, Gemma 4, LLaVA-OneVision-2, Molmo2, MiniCPM-V, Vintern cho tiếng Việt, và Qwen2.5-VL làm mốc cũ.
>
> Mỗi model chạy hai cách: một mình trên frame thô, và nằm trong pipeline đầy đủ. Như vậy đo được pipeline giúp mỗi model bao nhiêu.

### Slide 17. Step 8. Validator (khoảng 45 giây)

> Bước 8 kiểm câu trả lời của mô hình theo ontology trước khi đưa vào suy luận. *Chỉ vào bảng, đọc vài dòng.*
>
> Biển phải là loại có vùng hiệu lực; ví dụ biển cấm đi vào P.101 theo Điều 26.3 không có vùng. Mọi ID mô hình trích phải có thật trong bản ghi. Biển phụ phải được phép đi với biển đó. Điểm kết thúc phải hợp lệ với loại biển; ví dụ chọn ngõ hẻm làm điểm kết thúc là sai theo Điều 26.9.
>
> *Chỉ vào ô đỏ.* Chỉ cần sai một điều, biển đó không có vùng hiệu lực và hệ thống báo rõ lý do. Không có câu trả lời sai luật nào đi tiếp được vào bước sau.

### Slide 18. Step 9. Regulatory Zone Model (ASP) (khoảng 1 phút 15 giây) [rút gọn]

> Bước 9 là nơi quyết định vùng hiệu lực, bằng luật logic viết theo Answer Set Programming, gọi tắt là ASP.
>
> Quy tắc chính: vùng bắt đầu khi xe đi qua biển, và kết thúc tại điểm kết thúc hợp lệ đầu tiên sau đó. Lý do là Điều 26 liệt kê các điểm kết thúc nối với nhau bằng chữ "hoặc", nên gặp điểm nào trước thì dừng ở đó.
>
> *Chỉ vào hình.* Ví dụ: biển cấm dừng đỗ ở mét 100, nút giao ở mét 180, biển DP.135 ở mét 250. Vùng đúng là từ 100 đến 180. Giả sử mô hình chọn DP.135 làm điểm kết thúc. Luật logic tự suy ra điểm kết thúc là nút giao, so với lựa chọn của mô hình, thấy mô hình đã bỏ qua một điểm kết thúc hợp lệ sớm hơn, và từ chối câu trả lời kèm lý do đó.
>
> Hệ thống tự kiểm chính nó theo cách này: có hai đường ra cùng một kết quả, một từ mô hình và một từ luật. Khớp thì nhận, lệch thì từ chối.
>
> *Chỉ vào khung Output.* Kết quả gồm điểm bắt đầu, điểm kết thúc, lý do và điều khoản. Lời giải thích được sinh từ chuỗi suy diễn này, không phải do mô hình viết.

### Slide 19. Step 9. Priority and Special Cases (khoảng 50 giây)

> Slide này là các trường hợp đặc biệt mà luật logic xử lý. *Đọc lần lượt từng dòng.*
>
> Biển mới cùng loại, ví dụ một biển tốc độ mới, thay thế hẳn biển cũ. Biển có ưu tiên cao hơn chỉ thắng trong đoạn hai vùng chồng nhau, và có thể chỉ trên một khía cạnh: biển tốc độ trong khu đông dân cư chỉ thay đổi tốc độ, các quy định khác của khu vực vẫn giữ.
>
> Nếu video hết mà chưa thấy điểm kết thúc, vùng được ghi là còn mở, không phải đã kết thúc ở cuối video. Điều kiện về giờ hay loại xe trên biển phụ không làm vùng ngắn lại; nếu không biết giờ thì kết quả là chưa xác định. Và khi hai luật mâu thuẫn mà không có thứ tự ưu tiên, kết quả là mâu thuẫn, hệ thống không tự chọn một bên.

### Slide 20. Step 10. Evaluation Metrics (khoảng 45 giây)

> Bước cuối là chấm điểm. Mỗi bước có cách đo riêng, như trong bảng, để khi kết quả cuối sai thì biết lỗi nằm ở bước nào.
>
> *Chỉ vào dòng tô xanh.* Với vùng hiệu lực cuối cùng, nhóm đo ba thứ: lý do kết thúc có đúng không, kể cả trường hợp còn mở; điểm kết thúc có nằm trong sai số cho phép không; và vùng dự đoán chồng lên vùng đúng bao nhiêu.
>
> Nhóm so pipeline với hai baseline đơn giản: vùng là những frame nhìn thấy biển, và vùng kéo từ biển tới nút giao kế tiếp.

### Slide 21. THE END (khoảng 15 giây) [rút gọn]

> Phần trình bày của nhóm đến đây là hết. Nhóm mong thầy góp ý, nhất là về phạm vi 9 biển, việc dùng video YouTube, và hai giả thuyết nghiên cứu. Em cảm ơn thầy.

---

## Câu hỏi dễ gặp

**Sao không cho mô hình ngôn ngữ trả lời thẳng vùng hiệu lực cho đơn giản?**
> Mô hình có thể trả lời nghe hợp lý nhưng sai luật, và mình không kiểm được. Tách ra thì mô hình chỉ quyết định sự thật nhìn thấy, còn luật do ASP quyết định và kiểm được. Nhóm vẫn chạy mô hình một mình làm baseline để đo phần chênh lệch này.

**Không có dải tốc độ trên video thì sao?**
> Quãng đường và giờ để trống. Thứ tự sự kiện vẫn tính theo frame, nên đa số vùng hiệu lực vẫn xác định được. Chỉ những luật cần mét, như "hết 300 m", hoặc cần giờ mới được báo là chưa xác định.

**Clip RoadBuddy chỉ dài 5 đến 15 giây thì làm sao thấy được điểm kết thúc?**
> Đúng vậy, phần lớn vùng trong clip ngắn sẽ còn mở. Nhóm dùng RoadBuddy để phát triển, còn tập kiểm tra cuối lấy từ video YouTube dài, chỉ gán nhãn những đoạn chứa trọn vùng hiệu lực.

**Biển cấm đi vào P.101, P.102 thì có vùng hiệu lực không?**
> Theo Điều 26.3 thì không. Nhóm kiểm chúng tại điểm đi vào, không tính vùng.

**Sao chọn model dưới 13 tỉ tham số?**
> Để chạy và tinh chỉnh được trên một card RTX 3090, và giữ chi phí benchmark thấp. Một phần câu hỏi của nhóm cũng là: model nhỏ có pipeline có bằng model lớn chạy một mình không.

**Dữ liệu YouTube có vấn đề bản quyền không?**
> Nhóm chỉ dùng cho nghiên cứu, không phát tán lại video. Nếu công bố nhãn thì chỉ công bố ID video và mốc thời gian. Nhóm muốn xin ý kiến thầy về điểm này.
