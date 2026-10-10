# Khảo sát: đưa kết quả perception vào VLM bằng chữ hay bằng embedding

Ngày 10/10/2026. Khảo sát tài liệu cho câu hỏi: gói bằng chứng của VERDICT nên đưa vào VLM như thế nào để tốt nhất và nhanh nhất, và nên thiết kế ablation "đưa bằng chữ" so với "đưa bằng embedding" ra sao.

**Về độ tin cậy:** mọi bài báo ở đây đã được đối chiếu tên, tác giả đầu, năm và arXiv ID (hoặc trang hội nghị). Các con số được trích từ bản HTML/PDF qua công cụ đọc tự động. **Trước khi đưa con số nào lên slide hay báo cáo, cần mở PDF kiểm lại**, nhất là MapDR (Bảng 2), TOKEN (Bảng 1) và ViP-Bench (Bảng 5). Ghi chú *(suy luận)* là nhận định của nhóm, không phải kết quả đã công bố.

---

## 1. Tóm tắt kết luận

1. **Với loại thông tin của VERDICT (rời rạc, ít, câu trả lời là chọn ID), các bằng chứng có kiểm soát đều nghiêng về chữ có cấu trúc + fine-tune nhẹ (LoRA).** Embedding thắng rõ trong ba điều kiện:
   - dữ liệu là chuỗi hình học dài (MapDR, đường tâm làn);
   - LLM bị đóng băng và chỉ so với prompting chưa huấn luyện (GNP, GraphToken);
   - có giai đoạn căn chỉnh với 10⁵–10⁶ mẫu (TOKEN, LayTextLLM, DocVLM).
2. **Embedding tốn dữ liệu.** Mọi hệ thống chạy tốt bằng embedding đều có một giai đoạn căn chỉnh riêng, và bỏ giai đoạn này thì kết quả tụt rõ. Với khoảng 300 episode thật, nhánh embedding gần như phải học trên dữ liệu tổng hợp, nên có rủi ro lệch miền.
3. **Embedding không tự nhiên nhanh hơn.** Phần chữ của gói chỉ vài trăm token; phần tốn là token ảnh. Muốn nhanh thì đòn bẩy chính là giới hạn độ phân giải và số crop, không phải đổi chữ thành embedding. MM1 cũng cho thấy loại projector ít quan trọng so với số token ảnh.
4. **Cách lai (giữ chữ, thêm embedding) thường tốt nhất.** G-Retriever: chữ + LoRA đạt 0,786, chữ + 1 token embedding + LoRA đạt 0,868.
5. **OCR biển phụ nên luôn đưa vào dạng chữ, kèm crop ảnh.** Chuỗi phi ngữ nghĩa như "6:00-22:00" hay "300 m" là điểm yếu của MLLM khi tự đọc (OCRBench). Thêm chữ OCR vào prompt giúp từ 8 tới 20 điểm trên bài đọc chữ trong cảnh (Rang et al.).
6. **Khoảng trống nghiên cứu, có thể là đóng góp của VERDICT:** chưa bài nào so trực tiếp chữ với embedding cho thông tin perception dạng ký hiệu (mã biển, top-k, OCR, sự kiện) trên VLM 3–8B, khi chỉ có vài trăm mẫu thật và đáp án là chọn ID. Cũng chưa bài nào ablation việc ghi độ tin cậy của detector vào prompt.

---

## 2. Các cách đưa thông tin vào mô hình

| Loại | Cách làm | Ví dụ tiêu biểu | Cần huấn luyện? |
| --- | --- | --- | --- |
| A. Chữ / JSON | Ghi kết quả perception thành câu hoặc JSON trong prompt | GPT-Driver, Agent-Driver, DriveVLM-Dual, Talk2BEV, SceneGPT, Jiao et al. (detector + OCR thành chữ) | Không; fine-tune giúp thêm |
| B. Số dạng chữ | Toạ độ, khoảng cách viết bằng số | Shikra (`[x1,y1,x2,y2]`), Qwen2.5-VL (pixel tuyệt đối, xuất JSON) | Không |
| C. Token đặc biệt | Thêm từ vựng mới cho vị trí hoặc vùng | Kosmos-2 (`<loc_i>`), Groma (`<r_i>`), ELM (lưới 1 m) | Có, cần rất nhiều dữ liệu |
| D. Vẽ lên ảnh | Đánh số, vẽ khung lên frame; mô hình trả lời bằng số | Set-of-Mark, ViP-LLaVA, MPDrive, MapDR VisualPrompt | Không bắt buộc; mô hình nhỏ cần huấn luyện để hưởng lợi |
| E. Đặc trưng vùng | Pool đặc trưng ảnh của vùng, chiếu vào LLM | GPT4RoI, RegionGPT, Osprey, Ferret (lai: toạ độ chữ + 1 đặc trưng) | Có, cần giai đoạn căn chỉnh |
| F. Token đối tượng / vector | Mỗi đối tượng thành 1 vài vector qua MLP/encoder rồi vào LLM | Wayve "Driving with LLMs", TOKEN (1 token/đối tượng), Atlas, NuGrounding, MapDR RuleVLM (encoder làn) | Có, thường 10⁵+ mẫu căn chỉnh |
| G. Soft prompt / token đồ thị | Encoder (GNN) cho ra vài token đặt trước prompt | GraphToken, GNP, GraphLLM, G-Retriever, LLaGA, GraphGPT | Có |
| H. Embedding layout | Cộng embedding vị trí vào token chữ, hoặc 1 token cho mỗi box | LayoutLMv3, DocLLM, LayTextLLM ("1 box = 1 token"), DocVLM (nén OCR thành 64 query) | Có |
| I. Nén token ảnh | Bớt token ảnh để chạy nhanh | FastV, LLaVA-PruMerge, giới hạn `max_pixels` của Qwen2.5-VL | Tuỳ cách |

---

## 3. Bằng chứng so sánh trực tiếp

| Bài | Thiết lập | Kết quả | Đọc thế nào cho VERDICT |
| --- | --- | --- | --- |
| **MapDR / RuleVLM** (Chang, CVPR 2025, 2410.23780) | Cùng Qwen-VL-Chat 9,6B, cùng LoRA, cùng dữ liệu; chỉ đổi cách đưa đường tâm làn | Toạ độ dạng chữ F1 **0,083**; vẽ làn + số lên ảnh **0,392**; encoder vector + adapter **0,642** | So sánh có kiểm soát duy nhất trong mảng lái xe. Nhưng đây là **chuỗi toạ độ dài**; tác giả cho rằng chữ thua vì chuỗi quá dài. Không áp dụng thẳng cho mã biển hay thứ tự sự kiện |
| **Shikra** (Chen, 2306.15195) | Cùng model 7B và dữ liệu; toạ độ số dạng chữ vs token từ vựng mới | Số dạng chữ thắng cả 8 tập con RefCOCO (ví dụ RefCOCOg val 75,7 vs 72,8) | Ghi vị trí/khoảng cách bằng số trong chữ là đúng hướng |
| **ViP-Bench** (Cai, CVPR 2024, 2312.00784) | Cùng model gốc; box dạng chữ vs vẽ lên ảnh | LLaVA-1.5-7B: chữ 44,8 vs vẽ 41,6; Qwen-VL-Chat: 45,3 vs 39,2. Chỉ ViP-LLaVA, huấn luyện trên 520 nghìn mẫu vẽ, mới đạt 48,4 | Vẽ ID lên ảnh chỉ có lợi khi mô hình đã được huấn luyện cho việc đó |
| **G-Retriever** (He, NeurIPS 2024, 2402.07630) | Hỏi đáp trên scene graph, Llama-2-7B | Đồ thị dạng chữ + LoRA: 0,786; chữ + token GNN + LoRA: **0,868**; chỉ token GNN, LLM đóng băng: 0,490 | Hai kênh bổ sung nhau; riêng chữ + LoRA đã là baseline mạnh |
| **GNP** (Tian, AAAI 2024, 2309.15427) | FLAN-T5 3B/11B, knowledge graph | LLM đóng băng: graph prompt học được 77,8 vs đưa triple dạng chữ 58,9–64,4. Có LoRA thì graph prompt chỉ hơn 1,2–1,4 điểm | Khi đã fine-tune, lợi ích của embedding nhỏ đi nhiều |
| **GraphLLM** (Chai, 2310.05845) | Cùng 2 nghìn mẫu/bài, Llama-2-7B; chữ + LoRA vs prefix đồ thị | Prefix đồ thị 98,2% vs chữ 47,4%; 40 vs 1.300 token; nhanh hơn 3,4 lần | Bài toán cần tính toàn cục (đếm, đường đi ngắn nhất), khác bài toán chọn ID cục bộ của VERDICT |
| **GraphICL** (Sun, 2501.15755) | Prompting chữ vs các graph LLM có projector | Ít nhãn hoặc khác miền: chữ thắng (Cora khác miền 83,6 vs GraphGPT 41,1). Đủ nhãn: LLaGA thắng | Embedding chuyển giao kém khi khác miền |
| **LayTextLLM** (Lu, ACL Findings 2025, 2407.01976) | 1 token cho mỗi box qua MLP 2 lớp | Ngắn hơn khoảng 6 lần (664 vs 4.086 token trên DocVQA); bỏ projector mất 4,1 điểm VQA và 17,7 điểm KIE. Baseline chữ không được fine-tune nên chưa công bằng | Ứng viên rẻ nhất nếu cần embedding cho box |
| **DocVLM** (Nacson, CVPR 2025, 2412.08746) | Chữ OCR trong prompt vs OCR mã hoá học được, VLM đóng băng | Không OCR 56,0 → chữ OCR 84,4 → mã hoá học được 89,2 (InternVL2, DocVQA) | Chữ OCR luôn giúp; mã hoá học được giúp thêm và ít token hơn, nhưng cần huấn luyện |
| **Rang et al.** (2401.00028) | Qwen-VL-Chat, thêm token OCR vào prompt, không huấn luyện | STVQA 50,3 → 70,3; TextVQA 61,5 → 69,6 | Bằng chứng trực tiếp cho việc đưa chữ OCR biển phụ vào prompt |
| **Jiao et al.** (2401.17981) | Kết quả detector + OCR dạng chữ vào LLaVA-1.5 | Không huấn luyện: 7B tăng 2,3%, 13B giảm 3,4% (nhiễu). Fine-tune có chữ detector: tăng 3–4% | Gần với gói bằng chứng của VERDICT nhất. Chữ nhiễu có thể hại nếu không fine-tune |
| **Visual Evidence Prompting** (Li, ACL 2025) | Nhãn detector dạng chữ | LLaVA-1.5-7B POPE 80,2 → 87,4; độ chính xác của detector quan trọng hơn độ phủ | Cần cân nhắc số dự đoán top-k đưa vào |
| **TOKEN** (Tian, CoRL 2024, 2407.00959) | Cùng đặc trưng; token đối tượng vs token BEV dày | L2 0,68 vs 0,96; bỏ giai đoạn căn chỉnh: 0,78 → 1,06 | Token theo đối tượng hơn đặc trưng dày, nhưng cần 150 nghìn QA căn chỉnh |
| **PerceptionGPT** (Pi, CVPR 2024, 2311.06612) | Box là **đầu ra**, LoRA | LoRA r=8: số dạng chữ 0,79 vs embedding 69,7 | Mô hình học *sinh ra* số rất khó khi ít dữ liệu. VERDICT chủ yếu *đọc* số, còn đầu ra là ID |
| **GPT-Driver / Agent-Driver** (2310.01415, 2311.10813) | Perception dạng chữ, fine-tune | Vẫn dùng được với 1–10% dữ liệu; JSON hợp lệ sau khoảng 230 mẫu; nhồi hết vào chữ làm va chạm tăng 0,23 → 0,40% | Chữ hiệu quả khi ít dữ liệu, với điều kiện đã lọc gọn |
| **PlanAgent** (2406.01587) | Chữ gọn vs ảnh BEV vẽ sẵn vs cả hai | 70,97 / 71,23 / **72,51** | Chữ và ảnh tương đương; kết hợp là tốt nhất |
| **DriveLM** (Sima, ECCV 2024) | Thêm ngữ cảnh chữ từ các câu hỏi trước | Trong miền: hại (61,45 → 57,49); zero-shot sang Waymo: có lợi | Thêm chữ không tự động có lợi |

---

## 4. Áp vào từng loại thông tin của VERDICT

| Thông tin trong gói | Bằng chứng | Khuyến nghị |
| --- | --- | --- |
| Mã biển, top-k của detector | Chưa bài nào ablation việc ghi độ tin cậy vào prompt. Chữ nhiễu có hại khi không fine-tune (Jiao); độ chính xác quan trọng hơn độ phủ (Visual Evidence Prompting) | Tự làm ablation: chỉ top-1 trên ngưỡng / top-3 không xác suất / top-3 có xác suất. Đây có thể là một đóng góp |
| Chữ OCR biển phụ | OCR chữ luôn giúp (Rang, DocVLM); MLLM yếu với chuỗi phi ngữ nghĩa (OCRBench) | Luôn đưa cả chữ OCR đã chuẩn hoá lẫn crop biển phụ, để mô hình sửa được khi OCR sai |
| Vị trí, khoảng cách dọc đường | Số dạng chữ hơn token mới (Shikra); định dạng số ảnh hưởng độ chính xác (Singh & Strouse, NumeroLogic) | Số nguyên, có đơn vị, định dạng cố định. Tính sẵn quan hệ ("E3 cách biển 42 m, sau J2") thay vì để mô hình tự so toạ độ |
| Danh sách sự kiện (đồ thị nhỏ) | Định dạng chữ làm đổi độ chính xác 1–7 điểm (Table Meets LLM), có khi hơn (Talk like a Graph); LLM đọc cấu trúc như đoạn văn (Huang et al.) | Xếp theo thứ tự dọc đường, ID ngắn, chỉ giữ sự kiện liên quan. Thử JSON so với dạng gần ngôn ngữ thường |
| Crop ảnh | Quá nhiều token ảnh làm model 7B sụp (Senna: hơn 512 token/ảnh); VLM hay trả lời theo chữ mà bỏ qua ảnh (DriveBench) | Ít crop, crop nhỏ, giới hạn `max_pixels`. Kiểm tra bằng cách làm hỏng hoặc bỏ crop xem đáp án có đổi không |
| Ảnh toàn cảnh có đánh số | Mô hình chưa huấn luyện không hưởng lợi (ViP-Bench); MapDR VisualPrompt có lợi sau fine-tune | Một nhánh ablation rẻ, không cần tham số mới |

---

## 5. Đề xuất cho VERDICT

### 5.1 Việc làm ngay (không cần huấn luyện thêm)

Cải tiến gói chữ hiện tại: xếp sự kiện theo thứ tự dọc đường, dùng ID ngắn, số nguyên có đơn vị, tính sẵn quan hệ, lọc bớt sự kiện không liên quan, và giới hạn `max_pixels` cho crop. Đây là các thay đổi rẻ mà tài liệu cho thấy có tác dụng.

### 5.2 Các nhánh ablation (mở rộng X3)

| Nhánh | Đưa vào | Huấn luyện | Vai trò |
| --- | --- | --- | --- |
| T0 | Gói chữ I4 | Không (zero-shot) | Mốc tham chiếu |
| T1 | Gói chữ I4 | LoRA | Nhánh chữ chính, so với E1 |
| M1 | Gói chữ + đánh số ID lên ảnh/crop | LoRA | Nhánh rẻ ở giữa (MapDR VisualPrompt, MPDrive) |
| E1 | ID dạng chữ + 2 token embedding cho mỗi đối tượng (MLP), ít chữ | Căn chỉnh projector, rồi projector + LoRA | Nhánh embedding |
| H1 | Gói chữ đầy đủ + token embedding | Như E1 | Nhánh lai (G-Retriever) |
| E0 | Như E1 nhưng LLM đóng băng, chỉ huấn luyện projector | Projector | Kiểm tra phụ |

- **So sánh chính:** T1 với E1 và H1.
- **Giữ cố định giữa các nhánh:** checkpoint gốc, rank LoRA, module, learning rate, số bước, thứ tự dữ liệu, ảnh và `max_pixels`, system prompt, khuôn JSON, cách decode, seed (ít nhất 3 seed/nhánh). Hai gói cùng lấy từ một kết quả perception, cùng độ chính xác số.
- **Metric chất lượng:**
  - JSON hợp lệ (có và không có grammar);
  - độ đúng từng trường;
  - độ đúng ID sự kiện kết thúc;
  - tỉ lệ bị ASP bác;
  - ZoneIoU và risk–coverage.

  Báo cáo riêng cho tập tổng hợp và tập thật, và theo độ khó (số đối tượng, có xung đột).
- **Metric tốc độ:**
  - số token prefill;
  - thời gian tới token đầu (TTFT);
  - độ trễ ở batch 1 và ở batch lớn;
  - VRAM đỉnh.
- **Thống kê:** khoảng 150 episode test thật, nên dùng McNemar cho exact match và bootstrap ghép cặp cho khoảng tin cậy. Không kết luận thắng nếu nằm trong khoảng nhiễu.
- **Đo riêng chi phí của ràng buộc JSON** (Tam et al., "Let Me Speak Freely?"): so decode tự do với decode có grammar trong từng nhánh. Nếu có trường lý do thì đặt nó trước các trường kết luận.

### 5.3 Công thức cho nhánh embedding (máy RTX 3090, 24 GB)

- **Model gốc:** Qwen2.5-VL-3B làm chính, 7B để kiểm tra theo kích thước. Hidden size là 2048 (3B) và 3584 (7B).
- **Encoder cho mỗi đối tượng:** không thêm backbone ảnh mới. Ghép các thành phần sau thành một vector:
  - đặc trưng crop (pool từ detector hoặc SigLIP, đóng băng);
  - vector xác suất lớp;
  - box và vị trí s (mã hoá Fourier hoặc MLP nhỏ);
  - độ tin cậy.
- **Projector:** MLP 2 lớp cho mỗi đối tượng, ra 1–4 token. Không dùng Q-Former chung, vì nó trộn các đối tượng và làm hỏng việc gắn ID. Chuẩn hoá về đúng độ lớn của embedding token.
- **Prompt:** `[E3] <perc_0><perc_1> class=P.130 ...`. Thay giá trị bằng cách giống Qwen thay token ảnh (`masked_scatter`), qua hook trên `embed_tokens`. Phải giữ `input_ids` vì M-RoPE cần nó.
- **Huấn luyện hai giai đoạn:**
  1. *Căn chỉnh:* chỉ huấn luyện projector, với bài "mô tả [Ek]" (mô hình đọc lại lớp, vị trí, độ tin cậy từ embedding), 20–50 nghìn mẫu tổng hợp.
  2. *Bài chính:* projector + LoRA r=16–64, 10–30 nghìn episode tổng hợp cộng tập train thật (thật chiếm 10–20% mỗi batch), 2–3 epoch.

  Tỉ lệ trộn là *(suy luận)*; chưa tìm thấy nghiên cứu nào cho đúng thiết lập này.
- **Bộ nhớ:**
  - 3B bf16 + LoRA: khoảng 8–10 GB trọng số, chạy thoải mái với gradient checkpointing.
  - 7B: nên dùng QLoRA 4-bit (theo bảng ước lượng của LLaMA-Factory).
- **Chạy suy luận:**
  - vLLM có `--enable-prompt-embeds`, nhưng **chưa có tài liệu xác nhận nó chạy cùng ảnh trên Qwen2.5-VL**. Nhánh embedding có thể phải chạy bằng Hugging Face `generate`; đo độ trễ ở cả hai runtime.
  - JSON ràng buộc dùng xgrammar trong vLLM; chi phí gần bằng 0 theo bài XGrammar.

### 5.4 Dữ liệu: bộ sinh episode tổng hợp

Ontology và ASP sinh được dữ liệu có nhãn miễn phí. Bộ sinh lấy mẫu một dòng thời gian gồm biển, biển phụ, nút giao, ngõ hẻm và biển hết cấm, thêm nhiễu perception theo nguyên tắc domain randomization (Tobin et al.):
- nhiễu độ tin cậy;
- bỏ sót và báo nhầm;
- lệch vị trí;
- thêm đối tượng gây nhiễu.

Sau đó ASP tính đáp án đúng. Bộ sinh này phục vụ cả T1 lẫn E1, nên nên làm trước.

### 5.5 Rủi ro và cách phát hiện

| Rủi ro | Cách phát hiện |
| --- | --- |
| Mô hình bỏ qua token embedding, trả lời theo chữ hoặc theo hiểu biết sẵn | Đổi chỗ embedding của hai đối tượng, xoá hoặc làm nhiễu một đối tượng, xáo trộn embedding so với ID, rồi xem đáp án có đổi không; đo attention lên vị trí `<perc>` |
| Gắn nhầm ID (đặc trưng của E3 bị hiểu là của E4) | Chạy bài "mô tả [Ek]" trên dữ liệu thật; lập ma trận nhầm ID |
| Học thuộc bộ sinh tổng hợp | Khoảng cách lớn giữa tập tổng hợp và tập thật; điểm thật giảm trong khi điểm tổng hợp tăng; dừng sớm theo tập validation thật |
| Adapter học trên ít dữ liệu thua chữ | Đã có tiền lệ (xRAG, prompt tuning). Nhánh lai H1 là phương án dự phòng |
| VLM bỏ qua ảnh khi chữ quá mạnh (DriveBench) | Làm hỏng hoặc bỏ crop xem đáp án có đổi không |
| Quên kiến thức chung / ảo giác sau fine-tune (Zhai et al.) | Theo dõi một tập kiểm tra định dạng và QA chung nhỏ trong lúc huấn luyện |
| Kết luận quá tay với khoảng 150 mẫu test | Báo khoảng tin cậy, kiểm định ghép cặp |

### 5.6 Thời gian (đề xuất)

- Tuần 4–5: cải tiến gói chữ (mục 5.1), bộ sinh episode tổng hợp, chạy T0.
- Tuần 6: T1, M1; căn chỉnh projector cho E1.
- Tuần 7: E1, H1; bảng so sánh cả chất lượng lẫn tốc độ.

Việc này thay đổi quyết định ngày 26/09 ("không dùng encoder học được trong M1"), nên cần cả nhóm đồng ý. Đề xuất giữ đường chữ làm hệ thống chính của M1, còn nhánh embedding là thí nghiệm X3b.

---

## 6. Nguồn

**Lái xe và luật giao thông**
- MapDR / RuleVLM, Chang et al., CVPR 2025, arXiv 2410.23780
- Reasoning to Regulate, Luo et al., arXiv 2607.24199 (technical report)
- Driving with LLMs (Wayve), Chen et al., arXiv 2310.01957
- TOKEN, Tian et al., CoRL 2024, arXiv 2407.00959
- OmniDrive, Wang et al., CVPR 2025, arXiv 2405.01533
- DriveVLM, Tian et al., CoRL 2024, arXiv 2402.12289
- Talk2BEV, Choudhary et al., ICRA 2024, arXiv 2310.02251
- DriveLM, Sima et al., ECCV 2024, arXiv 2312.14150
- GPT-Driver, Mao et al., arXiv 2310.01415
- Agent-Driver, Mao et al., COLM 2024, arXiv 2311.10813
- LanguageMPC, Sha et al., arXiv 2310.03026
- LMDrive, Shao et al., CVPR 2024, arXiv 2312.07488
- ELM, Zhou et al., ECCV 2024, arXiv 2403.04593
- Senna, Jiang et al., arXiv 2410.22313
- BEV-InMLLM, Ding et al., arXiv 2401.00988
- MPDrive, Zhang et al., CVPR 2025, arXiv 2504.00379
- Atlas, Bai et al., arXiv 2405.18361
- NuGrounding, Li et al., arXiv 2503.22436
- PlanAgent, Zheng et al., arXiv 2406.01587
- DriveBench, Xie et al., arXiv 2501.04003
- DriveQA, Wei et al., ICCV 2025, arXiv 2508.21824
- VLSP 2025 MLQA-TSR (hỏi đáp pháp lý biển báo tiếng Việt), Luu et al., arXiv 2510.20381

**Vùng ảnh, OCR, layout**
- Kosmos-2, Peng et al., arXiv 2306.14824
- Shikra, Chen et al., arXiv 2306.15195
- GPT4RoI, Zhang et al., arXiv 2307.03601
- Ferret, You et al., ICLR 2024, arXiv 2310.07704
- Groma, Ma et al., arXiv 2404.13013
- Osprey, Yuan et al., CVPR 2024, arXiv 2312.10032
- Set-of-Mark, Yang et al., arXiv 2310.11441
- ViP-LLaVA / ViP-Bench, Cai et al., CVPR 2024, arXiv 2312.00784
- LLaVAR, Zhang et al., arXiv 2306.17107
- OCRBench, Liu et al., arXiv 2305.07895
- LayoutLMv3, Huang et al., ACM MM 2022, arXiv 2204.08387
- DocLLM, Wang et al., arXiv 2401.00908
- LayTextLLM, Lu et al., ACL Findings 2025, arXiv 2407.01976
- LayoutLLM, Luo et al., CVPR 2024, arXiv 2404.05225
- DocVLM, Nacson et al., CVPR 2025, arXiv 2412.08746
- Rang et al., Empirical Study of Scaling Law for OCR, arXiv 2401.00028
- Jiao et al., MLLMs' Understanding of Detection Information, arXiv 2401.17981
- Visual Evidence Prompting, Li et al., ACL 2025
- PerceptionGPT, Pi et al., CVPR 2024, arXiv 2311.06612

**Đồ thị, bảng, số**
- Talk like a Graph, Fatemi et al., ICLR 2024, arXiv 2310.04560
- GraphToken, Perozzi et al., arXiv 2402.05862
- GraphLLM, Chai et al., arXiv 2310.05845
- GraphGPT, Tang et al., SIGIR 2024, arXiv 2310.13023
- LLaGA, Chen et al., ICML 2024, arXiv 2402.08170
- G-Retriever, He et al., NeurIPS 2024, arXiv 2402.07630
- GNP, Tian et al., AAAI 2024, arXiv 2309.15427
- GraphICL, Sun et al., arXiv 2501.15755
- GLBench, Li et al., arXiv 2407.07457
- Huang et al., Can LLMs Leverage Graph Structural Information, TMLR, arXiv 2309.16595
- 3DGraphLLM, Zemskova & Yudin, arXiv 2412.18450
- SceneGPT, Chandhok, arXiv 2408.06926
- Table Meets LLM, Sui et al., WSDM 2024, arXiv 2305.13062
- Time-LLM, Jin et al., ICLR 2024, arXiv 2310.01728
- Tan et al., Are Language Models Actually Useful for Time Series Forecasting?, NeurIPS 2024, arXiv 2406.16964
- xVal, Golkar et al., arXiv 2310.02989
- Tokenization counts, Singh & Strouse, arXiv 2402.14903
- NumeroLogic, Schwartz et al., arXiv 2404.00459

**Huấn luyện, projector, suy luận**
- LLaVA-1.5, Liu et al., CVPR 2024, arXiv 2310.03744
- BLIP-2, Li et al., arXiv 2301.12597
- Flamingo, Alayrac et al., NeurIPS 2022, arXiv 2204.14198
- Honeybee, Cha et al., CVPR 2024, arXiv 2312.06742
- MM1, McKinzie et al., arXiv 2403.09611
- Cambrian-1, Tong et al., NeurIPS 2024, arXiv 2406.16860
- xRAG, Cheng et al., NeurIPS 2024, arXiv 2405.13792
- Prompt tuning, Lester et al., EMNLP 2021, arXiv 2104.08691
- P-Tuning v2, Liu et al., ACL 2022, arXiv 2110.07602
- QLoRA, Dettmers et al., arXiv 2305.14314
- FastV, Chen et al., ECCV 2024, arXiv 2403.06764
- LLaVA-PruMerge, Shang et al., arXiv 2403.15388
- Qwen2.5-VL Technical Report, Bai et al., arXiv 2502.13923
- InternVL3, Zhu et al., arXiv 2504.10479
- XGrammar, Dong et al., MLSys 2025, arXiv 2411.15100
- Let Me Speak Freely?, Tam et al., arXiv 2408.02442
- Domain randomization, Tobin et al., arXiv 1703.06907
- Catastrophic forgetting in MLLMs, Zhai et al., arXiv 2309.10313
- Tài liệu vLLM (prompt embeds, multimodal inputs, structured outputs, prefix caching) và README của LLaMA-Factory
