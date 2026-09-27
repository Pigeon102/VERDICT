Mình đã rà lại literature theo đúng hướng VERDICT và có một kết luận khá rõ: **bây giờ literature gần bài của mình nhất không còn nằm ở “traffic sign recognition”, mà nằm ở giao điểm của 5 dòng nghiên cứu: traffic-sign perception, temporal video localization, road/lane-centric spatial grounding, traffic-rule understanding, và formal/defeasible reasoning**.

Đặc biệt có **ba paper phải đọc trước tiên** vì chúng gần proposal nhất: **MapDR (CVPR 2025)**, **Reasoning to Regulate (2026)** và **PAMR (AAAI 2026)**. Ba paper này làm thay đổi đáng kể cách mình nên claim novelty của VERDICT. ([CVF Open Access][1])

> **Ghi chú mức đã đọc** (thêm ngày 25/09/2026, áp dụng cho các bài bổ sung): *đọc HTML* = đã mở bản đầy đủ và đọc các phần phương pháp/dữ liệu liên quan; *abstract* = mới đọc abstract; *tìm kiếm* = mới xác nhận bài tồn tại và nội dung đại ý qua kết quả tìm kiếm, chưa mở bài. Các bài có sẵn từ trước không gắn nhãn.

---

# 1. Ba paper gần VERDICT nhất

## 1.1. Driving by the Rules: A Benchmark for Integrating Traffic Sign Regulations into Vectorized HD Map — CVPR 2025

Đây là paper **quan trọng nhất để đối chiếu với proposal hiện tại**.

MapDR xây dựng hơn **10.000 video scene segments, 18.000 driving rules và khoảng 400.000 images**, tập trung vào việc đọc quy tắc từ traffic signs và **liên kết quy tắc với lane/centerline trong local vectorized HD map**. Dataset encode rule dưới dạng structured properties và tạo correspondence giữa rule với lane centerlines. ([CVF Open Access][1])

Bài toán của họ chia thành hai subtask:

$$
\text{traffic sign}
\rightarrow
\text{structured rule}
$$

và

$$
\text{rule}
\rightarrow
\text{governed lane}
$$

Họ có cả modular VLE-MEE và end-to-end RuleVLM. ([miv-xjtu.github.io][2])

### Tại sao nó cực kỳ gần VERDICT?

Vì nó đã giải một phần mà trước đây mình định gọi là:

> “Regulatory Applicability / lane scope.”

Nói cách khác, **“sign → rule → lane applicability” không còn có thể dùng làm novelty chính**.

### Nhưng MapDR vẫn khác VERDICT ở điểm rất quan trọng

MapDR tập trung vào:

$$
\text{rule} \leftrightarrow \text{lane}
$$

trong local HD map.

VERDICT đang muốn đi thêm:

$$
\text{rule}
\rightarrow
\boxed{\text{spatial extent / regulatory zone}}
\rightarrow
\text{vehicle trajectory}
\rightarrow
\text{compliance}
$$

Tức câu hỏi của VERDICT là **“regulation active ở đoạn đường nào và trong bao lâu?”**, chứ không chỉ “lane nào chịu rule”.

Đây là khác biệt mình sẽ giữ.

### Chi tiết kỹ thuật cần biết (*đọc HTML*) ([arXiv][37])

| Thành phần | MapDR lấy từ đâu |
| --- | --- |
| Biển báo | Tra từ **database nội bộ có toạ độ GPS của biển** (text + image retrieval); vị trí 3D cho sẵn bằng 4 điểm |
| Chữ trên biển | OCR, paper không nêu model; OCR được nhóm lại làm đầu vào text |
| Làn | Đường tâm làn dạng chuỗi điểm 3D, sinh bằng thuật toán nội bộ "tương tự MapTRv2", chỉ từ camera trước |
| Pose | Xe thu dữ liệu ghi camera params + pose; ảnh 1920×1240, 1 frame mỗi 2 m, mỗi đoạn trong vùng 100 m × 100 m |
| RuleVLM | ViT (ảnh 256×256, đóng băng) + OCR qua VLE + đường tâm làn qua MEE và adapter → LoRA trên Qwen, 20 epoch; đầu ra là JSON 8 thuộc tính + đồ thị rule↔làn |
| Metric | Precision/recall cho rút rule, cho quan hệ rule↔làn, và F1 tổng |

Điểm quan trọng: **mọi thí nghiệm của MapDR dùng thành phần cho sẵn**, không có thí nghiệm nào chạy với biển hay làn do model dự đoán. VERDICT chạy từ video RGB thô, không có pose, nên cần một setting "gói bằng chứng oracle" để so ngang hàng với MapDR.

---

## 1.2. Reasoning to Regulate: Chain-of-Thought for Traffic Rule Understanding — 2026

Paper này còn mới hơn và phải đọc kỹ.

Nó tiếp tục trên MapDR, nhận ra rằng traffic-rule understanding không chỉ là sequence prediction: có một bước suy luận giữa **sign semantics và spatial lane context**. Tác giả xây dựng CoT curation pipeline, sau đó SFT + GRPO cho VLM để cải thiện rule understanding. ([arXiv][3])

Điểm đáng chú ý:

$$
\text{sign}
+
\text{scene}
+
\text{lane}
\rightarrow
\text{rule reasoning}
$$

đã được đặt thành một bài toán reasoning-based.

### Ý nghĩa với VERDICT

Điều này làm mình **không muốn lấy “VLM reasoning” làm contribution**.

VLM trong VERDICT nên bị hạ xuống thành:

$$
\boxed{\text{semantic parser}}
$$

tức:

$$
image
\rightarrow
structured\ regulatory\ facts
$$

Còn phần quyết định cuối cùng mới giao cho symbolic verifier.

Đây là chỗ ASP trở nên quan trọng hơn.

---

## 1.3. PAMR: Persistent Autoregressive Mapping with Traffic Rules — AAAI 2026 (*đọc HTML*)

Đây là **đối thủ gần nhất cho câu hỏi "quy định hiệu lực tới đâu"**, gần hơn cả MapDR. ([arXiv][36])

PAMR nhận chuỗi ảnh camera trước **kèm quỹ đạo xe**, dùng một MLLM duy nhất (Qwen2-VL-2B) sinh cùng lúc vector làn và rule gắn với từng làn, theo kiểu tự hồi quy. Không có detector hay OCR riêng; toạ độ làn được lượng tử hoá thành token. Để rule còn hiệu lực sau khi biển đã khuất, PAMR dùng **Map-Rule Cache**: lấy các điểm vector gần biên đoạn trước làm trạng thái khởi tạo cho đoạn sau (chồng lấn 10%). Paper giới thiệu MapDRv2 và metric HMA (F1 gộp cho vector + rule).

### Khác VERDICT ở đâu

| | PAMR | VERDICT |
| --- | --- | --- |
| Rule kéo dài | Giữ ngầm qua cache, **không mô hình hoá rule dừng ở đâu** | Điểm kết thúc là một sự kiện cụ thể (nút giao, biển hết cấm…) được chọn và kiểm chứng theo luật |
| Đầu vào | Ảnh + quỹ đạo xe | Chỉ video RGB |
| Kiến trúc | Một MLLM làm hết | Perception riêng → gói bằng chứng → MLLM → ASP |
| Giải thích | Không có trace | Trace chỉ về bằng chứng + luật trong ontology |

PAMR là baseline tự nhiên cho phương án "một MLLM làm hết" (tương ứng biến thể I0 trong kế hoạch).

---

# 2. Nhánh “traffic regulation reasoning”

## 2.1. Driving with Regulation: Trustworthy and Interpretable Decision-Making for Autonomous Driving with Retrieval-Augmented Reasoning — AAAI 2026

DriveReg đưa traffic regulation vào autonomous-driving decision making bằng một **Traffic Regulation Retrieval agent + LLM reasoning agent**, và giới thiệu DriveReg Scenarios Dataset gồm 500 scenarios từ Boston, Singapore và Los Angeles. Họ tách compliance và safety, đồng thời sinh reasoning trace có reference tới rule. ([AAAI Publications][4])

### Đây là đối thủ conceptual của VERDICT

Họ đang làm:

$$
scenario
\rightarrow
retrieve\ rule
\rightarrow
LLM
\rightarrow
decision
$$

VERDICT của mình sẽ là:

$$
video
\rightarrow
grounded\ regulatory\ state
\rightarrow
ASP
\rightarrow
verified\ verdict
$$

### Điểm khác

DriveReg mạnh ở **retrieval + LLM reasoning**, nhưng không giải bài toán visual grounding của **zone boundary**.

Vì vậy:

> “regulation-aware reasoning” không còn mới tự thân; **visual grounding → formal compliance verification** mới là hướng nên giữ.

---

## 2.2. Traffic Scenario Logic: A Spatial-Temporal Logic for Modeling and Reasoning of Urban Traffic Scenarios — AAAI 2025

Đây là paper rất quan trọng cho nhánh ASP/logic.

TSL xây dựng một **spatial-temporal logic** để mô hình hóa traffic scenarios và triển khai reasoning bằng **Telingo**, tức temporal logic programming dựa trên Answer Set Programming. Paper xử lý road network và traffic scenarios dưới dạng formal representation. ([AAAI Publications][5])

### Nó chứng minh điều gì?

$$
\boxed{\text{ASP/temporal logic là plausible cho traffic-world reasoning}}
$$

nhưng task của họ là:

> scenario modeling / generation / verification

chứ không phải:

> visual regulatory grounding → vehicle compliance.

Đây là một nền tảng rất tốt cho ASP component của VERDICT.

---

## 2.3. Traffic Rules Encoding using Defeasible Deontic Logic — 2020

Bhuiyan et al. formalize traffic rules bằng **Defeasible Deontic Logic (DDL)** để xử lý exception và conflict trong rules, phục vụ automated driving behaviour assessment. ([Monash University][6])

Đây là paper nền tảng cho luận điểm:

$$
\text{traffic rule}
\neq
\text{simple if-else}
$$

mà cần:

* obligation;
* prohibition;
* permission;
* exceptions;
* conflicts.

---

## 2.4. Traffic Rule Formalization for Autonomous Vehicle — 2022

Paper tiếp theo của cùng hướng xây dựng một machine-computable representation cho traffic rules, đặc biệt giải quyết:

* vagueness/open texture;
* exceptions;
* machine reasoning.

([InK at SMU][7])

Nó hữu ích cho **legal ontology + rule encoding**, dù không phải perception paper.

---

## 2.5. Traffic Rules Compliance Checking of Automated Vehicle Maneuvers — Artificial Intelligence and Law, 2024

Đây là paper nên đọc nếu muốn thiết kế M2.

Họ dùng DDL để formalize rules và kiểm tra vehicle maneuver compliance; framework đánh giá 40 experiments trên 8 realistic traffic scenarios. ([Monash University][8])

Nó rất gần với phần:

$$
VehicleState + Rule
\rightarrow
Compliance
$$

nhưng vẫn khác VERDICT ở chỗ visual grounding không phải trọng tâm.

---

## 2.6. Driving Decision Making of Autonomous Vehicle According to Queensland Overtaking Traffic Rules — 2023

Paper này formalize một nhóm traffic rules bằng DDL, bổ sung ontology cho vehicle behaviour/environment và xử lý exceptions/open-texture terms. ([Springer][9])

Nó cho mình một precedent rất tốt cho:

$$
\text{regulatory ontology}
+
\text{vehicle/environment ontology}
+
\text{defeasible reasoning}
$$

---

## 2.7. Defeasible Systems in Legal Reasoning: A Comparative Assessment — 2026

Paper này mới và rất hữu ích cho phần methodology justification. Nó so sánh nhiều formalism:

* Defeasible Logic;
* ASP;
* ABA+;
* ASPIC+;
* DeLP.

([Sage Journals][10])

Mình sẽ dùng paper này để trả lời câu hỏi:

> **“Tại sao phải ASP, tại sao không DDL/ASPIC+/DeLP?”**

Đây là câu hỏi reviewer chắc chắn có thể hỏi.

---

## 2.8. LLM + ASP (neuro-symbolic)

Hai bài làm tiền lệ cho lập luận "MLLM chỉ sinh fact, ASP quyết định":

* **Leveraging Large Language Models to Generate Answer Set Programs — KR 2023** (*tìm kiếm*): LLM dịch mô tả ngôn ngữ tự nhiên sang ASP, ASP đảm nhận suy luận. Lập luận của tác giả: LLM suy luận nông, còn logic hình thức mạnh nhưng khó viết tay. ([arXiv][50])
* **Visual Graph Question Answering with ASP and LLMs for Language Parsing — 2025** (*tìm kiếm*): ghép thị giác, LLM và ASP trong một pipeline trả lời câu hỏi trên đồ thị thị giác, cấu trúc gần VERDICT. ([arXiv][51])

---

# 3. Nhánh traffic-sign perception

Các paper này **không phải novelty core**, nhưng cần đọc để xây M1 đúng cách.

## 3.1. The Mapillary Traffic Sign Dataset for Detection and Classification on a Global Scale — ECCV 2020

Dataset 105K street-level images, khoảng 400 fine-grained traffic sign classes, 52K fully annotated và hơn 53K partially annotated images. Paper cũng cho thấy diversity của dataset có thể hỗ trợ transfer learning. ([arXiv][11])

Đây là dataset benchmark quan trọng hơn nhiều so với các dataset traffic-sign nhỏ.

---

## 3.2. German Traffic Sign Detection Benchmark — GTSDB

GTSDB là một benchmark kinh điển cho real-world traffic sign detection, được xây dựng để có evaluation protocol tương đối chuẩn hóa cho detection trong ảnh giao thông thực. ([DOI][12])

Không dùng để claim VN performance, nhưng phù hợp làm historical baseline.

---

## 3.3. Computational Methods for Automatic Traffic Signs Recognition in Autonomous Driving on Road: A Systematic Review — 2024

Đây là một systematic review gần đây về TSR/TSD, tổng hợp các dòng:

* classical;
* deep learning;
* detection;
* segmentation;
* hybrid approaches.

([ScienceDirect][13])

Nó hữu ích để viết phần background, nhưng **không nên dùng làm nền tảng novelty**.

---

## 3.4. Recent Advances in Traffic Sign Recognition: Approaches and Datasets — Sensors 2023

Một review khác tập trung vào thuật toán và benchmark datasets cho TSR, đồng thời chỉ ra những limitation về lighting, weather, scale và generalization. ([MDPI][14])

---

## 3.5. The Road Ahead: A Comprehensive Review of Recent Advances in Traffic Sign and Lane Line Recognition — 2025

Review mới hơn tập trung đồng thời vào **traffic sign + lane-line recognition**, khá hữu ích cho phần road-centric geometry. ([ResearchGate][15])

---

## 3.6. Chữ trên biển và biển phụ

Nhóm này phục vụ nhánh biển phụ + OCR của VERDICT.

| Bài | Nội dung | Dùng cho VERDICT | Mức đã đọc |
| --- | --- | --- | --- |
| **Traffic Sign Interpretation in Real Road Scene (TSI-CN)** ([arXiv][46]) | Một mạng segmentation dự đoán mask cho chữ, ký hiệu và bảng chỉ dẫn cùng lúc; bộ nhận dạng ký tự transformer; gom biển theo quan hệ vị trí rồi sinh mô tả bằng khối GLM. 2.682 ảnh 4K | Tiền lệ cho việc hiểu biển chính và biển phụ cùng nhau | *đọc HTML* |
| **TS-1M** (2026) ([arXiv][47]) | Hơn 1 triệu ảnh, 454 lớp, có thiết lập đánh giá riêng cho hiểu chữ trên biển, so model thị giác thuần với VLM | Benchmark tham chiếu; kết luận "semantic alignment giúp nhận biển hiếm" | *tìm kiếm* |
| **RoadText-1K** ([arXiv][48]) | Detect + nhận dạng chữ trong video lái xe | Cùng điều kiện với biển phụ trên dashcam | *tìm kiếm* |
| **VinText — Dictionary-guided Scene Text Recognition, CVPR 2021** ([CVF][49]) | Dataset chữ tiếng Việt trong cảnh; dùng từ điển khi train và suy luận để xử lý dấu | Đánh giá hoặc fine-tune VietOCR | *tìm kiếm* |

---

# 4. Nhánh Vietnamese traffic-sign datasets/papers

Đây là nhóm quan trọng vì **M1 phải làm trên Việt Nam**.

## 4.1. Vietnamese Traffic Sign Recognition Using Deep Learning — 2024

Paper này giới thiệu dataset **46 classes** và benchmark các detection/recognition models trên dữ liệu Việt Nam. ([ResearchGate][16])

---

## 4.2. Towards Real-Time Vietnamese Traffic Sign Recognition on Embedded Systems — 2024

Paper giới thiệu **VTSDB100**, mở rộng VTSDB46 lên **100 classes**, với dữ liệu thu thập tại nhiều địa điểm ở TP.HCM, và benchmark object detection models. ([ScholarX][17])

Đây là paper mình đánh giá **rất đáng đọc cho M1** vì nó vừa có Vietnamese data vừa có object detection.

---

## 4.3. A Model for Real-Time Traffic Signs Recognition Based on YOLO — 2019

Paper thu thập khoảng 5.700 traffic signs từ video/camera tại Cần Thơ và xây detection/recognition model cho Vietnamese signs. ([QLDiem][18])

Đây là precedent đáng chú ý cho ý tưởng:

$$
\text{raw driving video}
\rightarrow
\text{frame extraction}
\rightarrow
\text{sign annotation}
$$

Tức quy trình data creation của mình không phải hoàn toàn chưa từng làm ở VN, nhưng **nobody here is doing regulatory-zone annotation** trong các nguồn mình tìm được.

---

# 5. Nhánh VLM và fine-grained traffic-sign understanding

## 5.1. Mapillary Vistas Validation for Fine-Grained Traffic Signs: A Benchmark Revealing Vision-Language Model Limitations — ICCV Workshop 2025

Paper này đặc biệt quan trọng đối với observation của bạn về LocateAnything/VLM.

Họ xây validation set fine-grained từ Mapillary và benchmark VLMs với DINOv2. Kết quả được báo cáo là **DINOv2 vượt các VLM được thử nghiệm** trên fine-grained traffic-sign recognition cũng như một số dense semantic matching tasks; tác giả dùng điều này để chỉ ra limitation của VLM đối với fine-grained visual understanding. ([CVF Open Access][19])

Điều này rất phù hợp với empirical finding của bạn:

> “LocateAnything có accuracy nhưng không đủ để label tất cả.”

Nó cho mình một literature-backed reason để **không biến open-vocabulary VLM/grounding thành ground-truth engine**.

---

## 5.2. Perception trước, rồi đưa kết quả vào MLLM

Đây là họ phương pháp mà bước cốt lõi của VERDICT thuộc về. Kết luận quan trọng: **"làm perception trước rồi inject vào MLLM" đã có nhiều tiền lệ**, nên bản thân ý tưởng này không phải novelty. Novelty của VERDICT phải nằm ở **nội dung được inject** (timeline sự kiện dọc trục s + ứng viên ontology) và ở việc **đầu ra được ASP kiểm chứng**.

| Bài | Inject cái gì | Lấy perception từ đâu | Lợi ích báo cáo | Mức đã đọc |
| --- | --- | --- | --- | --- |
| **DriveLM** (ECCV 2024) ([arXiv][38]) | Tag vật thể `<c, CAM, x, y>` trong câu hỏi, QA nhiều bước perception → prediction → planning | Box ground truth của nuScenes/OpenLane-V2; paper không nói rõ lúc test lấy tag từ đâu | Graph VQA làm benchmark; lợi thế khi zero-shot sang cấu hình sensor mới | *đọc HTML* (phần dữ liệu) |
| **Talk2BEV** (ICRA 2024) ([arXiv][39]) | Bản đồ BEV có kèm crop và caption của từng vật thể | Model BEV + VLM sinh caption | Không cần train riêng cho BEV; trả lời câu hỏi mở về cảnh | *tìm kiếm* |
| **TOKEN** (CoRL 2024) ([arXiv][40]) | Token mức vật thể thay vì token ảnh thô | Một model driving end-to-end truyền thống | Giảm 27% sai số L2 quỹ đạo, giảm 39% va chạm ở tình huống long-tail | *abstract* |
| **Agent-Driver** ([arXiv][41]) | Kết quả perception qua thư viện tool (function call) | Các module perception sẵn có | Cải thiện hơn 30% về va chạm trên nuScenes; dễ giải thích, học few-shot tốt | *tìm kiếm* |
| **Semantic-Drive** (2025) ([arXiv][42]) | Danh sách vật thể từ detector open-vocabulary (YOLOE) làm "neo chú ý" cho VLM; VLM kiểm tra lại danh sách với ảnh | YOLOE | Recall 0,966 so với 0,475 của CLIP; giảm 40% sai số đánh giá rủi ro | *abstract* |
| **Set-of-Mark** ([arXiv][43]) | Đánh dấu vùng (số, mask, box) từ SAM/SEEM lên ảnh | SAM/SEEM | GPT-4V zero-shot vượt model fine-tune đầy đủ trên RefCOCOg | *tìm kiếm* |
| **M4C** (CVPR 2020) ([arXiv][44]) | Token OCR + vật thể từ detector vào transformer đa phương thức; con trỏ copy token OCR vào câu trả lời | OCR và detector ngoài | Đặt nền cho cách đưa OCR vào mô hình trả lời câu hỏi về chữ trong ảnh | *tìm kiếm* |

### Lợi ích của cách làm này, và bằng chứng

1. **Giảm ảo giác, buộc trả lời có căn cứ.** DriveBench (ICCV 2025) cho thấy VLM thường sinh câu trả lời nghe hợp lý từ kiến thức chung hoặc gợi ý trong câu hỏi, kể cả khi ảnh bị hỏng hoặc không có ảnh ([arXiv][45], *abstract*). Semantic-Drive dùng kết quả detector làm neo và tăng recall rõ rệt.
2. **Bù điểm yếu nhận diện chi tiết của VLM.** MVV (mục 5.1) cho thấy DINOv2 vượt các VLM ở nhận diện biển chi tiết. Để detector chuyên dụng nhận biển, MLLM chỉ làm phần suy luận.
3. **Đầu vào gọn giúp suy luận tốt hơn.** TOKEN cho thấy token mức vật thể giúp MLLM lập kế hoạch tốt hơn ở tình huống hiếm; Agent-Driver cũng báo cáo cải thiện lớn.
4. **Zero-shot hiệu quả.** Set-of-Mark và Talk2BEV đạt kết quả tốt mà không fine-tune model lớn, hợp với ngân sách compute của VERDICT.
5. **Thay module perception không phải train lại MLLM**, vì giao diện là dữ liệu có cấu trúc.
6. **Truy vết được.** Khi đầu vào là danh sách bằng chứng có id, đầu ra trỏ ngược được về bằng chứng. Đây là điều kiện để ASP kiểm chứng và để VERDICT abstain có lý do.

### Hệ quả cho VERDICT

* Không claim "inject perception vào MLLM" là mới; trích DriveLM, TOKEN, Semantic-Drive làm tiền lệ.
* Ablation I0–I4 phải cho thấy **timeline trục s (I3) và ontology + ASP (I4)** thêm được giá trị so với mức inject thông thường (I2, tương đương MapDR và các bài trên).
* Cần thêm thí nghiệm **gói bằng chứng oracle** (dựng từ nhãn đúng) để tách lỗi perception khỏi lỗi suy luận, như cách DriveLM và MapDR đánh giá trên thành phần cho sẵn.

---

# 6. Nhánh open-vocabulary / auto-labeling

## 6.1. Grounding DINO — 2023

Grounding DINO là open-set detector nhận text/category query và dự đoán object locations, mục tiêu là bridge giữa language và open-set detection. ([arXiv][20])

Nó là precedent cho:

$$
text\ prompt
\rightarrow
candidate\ box
$$

Nhưng không phải ground-truth oracle.

---

## 6.2. SAM 2 — ICLR 2025

SAM 2 mở rộng promptable segmentation sang video, dùng streaming memory và một model-in-the-loop data engine; paper nhấn mạnh khả năng dùng ít tương tác hơn cho video segmentation. ([arXiv][21])

Đây là nền tảng rất phù hợp với proposed:

$$
sparse\ annotation
\rightarrow
video\ propagation
\rightarrow
human\ correction
$$

của M1.

---

## 6.3. SAM 3 — 2025/2026 ecosystem

SAM 3 bổ sung khả năng detect/segment/track object categories trong image/video từ text hoặc examples. ([AI Meta][22])

Mình coi nó là **engineering tool cho annotation/propagation**, không phải contribution.

---

# 7. Nhánh temporal localization

Đây là literature cho proposed temporal sign/event localization.

## 7.1. TadTR — TIP 2022

TadTR biến temporal action detection thành end-to-end Transformer, dự đoán trực tiếp temporal segments và boundaries, giảm phụ thuộc vào proposal generation/anchor design. ([arXiv][23])

---

## 7.2. ActionFormer — ECCV 2022

ActionFormer là temporal localization model rất quan trọng: multiscale temporal features + local self-attention + boundary regression, dự đoán action intervals trực tiếp. ([ECVA][24])

Mình nghĩ **ActionFormer là baseline rất hợp cho M1 temporal localization**.

Không cần tự phát minh temporal model từ đầu.

---

## 7.3. TriDet — CVPR 2023

TriDet tập trung vào **boundary localization**, sử dụng relative boundary modeling để xử lý vấn đề temporal boundary ambiguity. ([CVF Open Access][25])

Nó đặc biệt relevant vì bài toán của mình cũng có:

$$
t_{sign,start}, t_{sign,end}
$$

và sau đó:

$$
s_{zone,start},s_{zone,end}.
$$

---

## 7.4. TemporalMaxer — 2023

TemporalMaxer đi theo hướng tối giản hơn, cho rằng video features đã chứa đủ nhiều temporal information và sử dụng max-pooling để aggregate local temporal context, giảm complexity. ([arXiv][26])

Nó phù hợp làm lightweight baseline.

---

# 8. Nhánh BEV / road-centric spatial representation

## 8.1. BEVFormer — ECCV 2022 / TPAMI 2024

BEVFormer dùng spatial + temporal attention để học unified BEV representations cho camera-based autonomous driving perception. ([arXiv][27])

Đây là paper phải đọc để hiểu:

> “Nếu dùng BEV thì BEV thực sự mang thêm information gì?”

---

## 8.2. BEVDepth — AAAI 2023

BEVDepth chỉ ra rằng **depth quality** rất quan trọng đối với camera-based BEV detection, đưa explicit depth supervision và camera-aware depth estimation vào framework. ([AAAI Publications][28])

Rất relevant với câu hỏi của mình:

$$
RGB \rightarrow depth \rightarrow road\ geometry
$$

---

## 8.3. Depth Anything 3 — ICLR 2026

DA3 hiện là paper geometry mới và đáng dùng thay cho Depth Anything V2 trong proposal cũ. Nó học spatially consistent geometry từ arbitrary visual inputs, hỗ trợ camera pose và depth; paper báo cáo cải thiện đáng kể trên visual-geometry benchmarks so với trước đó. ([ICLR Proceedings][29])

Điểm mình rút ra cho VERDICT:

> **Không nhất thiết phải có full BEV.**

Có thể chỉ cần:

$$
RGB
\rightarrow
road-centric\ geometry
\rightarrow
(s,l)
$$

và BEV trở thành ablation.

---

# 9. Nhánh detector hiện đại cho M1

## 9.1. RF-DETR — 2025

RF-DETR dùng **weight-sharing neural architecture search** để tìm accuracy-latency tradeoff trên target dataset; paper báo cáo strong transfer và real-time performance, đồng thời nhấn mạnh specialist detector có thể thích nghi với target domain tốt hơn open-vocabulary detectors trong một số setting. ([arXiv][30])

Rất phù hợp với strategy:

$$
public\ VN\ sign\ data
\rightarrow
domain\ fine\text{-}tuning
\rightarrow
dashcam
$$

---

## 9.2. RT-DETRv4 — 2025

RT-DETRv4 đưa vision foundation model vào distillation framework với Deep Semantic Injector và Gradient-guided Adaptive Modulation; paper báo cáo 49.7/53.5/55.4/57.0 AP ở các model sizes với tốc độ tương ứng rất cao trên COCO. ([arXiv][31])

Đây là lý do mình đồng ý với bạn:

> **RF-DETR và RT-DETRv4 nên là detector benchmark chính của M1.**

---

# 10. Nhánh abstention/reject option

Cái này cho M2, chưa phải M1 core.

## 10.1. Selective Classification for Deep Neural Networks — 2017

Formalize reject option:

$$
prediction
\quad\text{or}\quad
reject
$$

với target là kiểm soát risk ở mức coverage mong muốn. ([arXiv][32])

---

## 10.2. SelectiveNet — ICML 2019

Tích hợp reject option trực tiếp vào model và tối ưu classification + rejection cùng nhau; đánh giá bằng risk-coverage tradeoff. ([Proceedings of Machine Learning Research][33])

---

## 10.3. Selective “Selective Prediction” — ACL 2024

Paper này trực tiếp đi vào VLM: khi model uncertain thì thay vì trả lời ngay, nó tìm thêm evidence và chỉ trả lời khi đủ evidence; tác giả báo cáo có thể trả lời thêm tới 20% câu hỏi mà không tăng error trong các benchmark được thử nghiệm. ([ACL Anthology][34])

Điểm này rất hợp với ý tưởng:

$$
\text{weak evidence}
\rightarrow
\text{Abstain}
$$

của VERDICT.

---

## 10.4. Know Your Limits: A Survey of Abstention in LLMs — TACL 2025

Survey hệ thống hóa abstention theo query/model/human-value perspectives và tổng hợp methods, benchmarks, metrics. ([ACL Anthology][35])

---

# 11. Literature map của VERDICT hiện giờ

Mình sẽ vẽ landscape như thế này:

```mermaid
flowchart TB

    A["Traffic Sign Perception"]
    B["Temporal Localization"]
    C["Road-centric / BEV"]
    D["Traffic Rule Understanding"]
    E["Formal / Defeasible Reasoning"]
    F["Abstention"]
    G["Auto-label / Foundation Models"]

    A1["Mapillary Traffic Sign Dataset"]
    A2["VTSDB / Vietnamese TSR"]
    A3["RF-DETR"]
    A4["RT-DETRv4"]

    B1["TadTR"]
    B2["ActionFormer"]
    B3["TriDet"]
    B4["TemporalMaxer"]

    C1["BEVFormer"]
    C2["BEVDepth"]
    C3["Depth Anything 3"]

    D1["MapDR"]
    D2["Reasoning to Regulate"]
    D3["DriveReg"]
    D4["PAMR"]

    E1["DDL traffic rule papers"]
    E2["Traffic Scenario Logic"]
    E3["Defeasible systems in legal reasoning"]
    E4["LLM + ASP"]

    H["Perception → MLLM"]
    H1["DriveLM"]
    H2["TOKEN"]
    H3["Semantic-Drive"]
    H4["Set-of-Mark"]

    T["Sign text / OCR"]
    T1["TSI-CN"]
    T2["VinText"]

    F1["SelectiveNet"]
    F2["ReCoVERR"]
    F3["Abstention survey"]

    G1["Grounding DINO"]
    G2["SAM 2"]
    G3["SAM 3"]
    G4["MVV"]

    A --> A1
    A --> A2
    A --> A3
    A --> A4

    B --> B1
    B --> B2
    B --> B3
    B --> B4

    C --> C1
    C --> C2
    C --> C3

    D --> D1
    D --> D2
    D --> D3
    D --> D4

    E --> E1
    E --> E2
    E --> E3
    E --> E4

    H --> H1
    H --> H2
    H --> H3
    H --> H4

    T --> T1
    T --> T2

    F --> F1
    F --> F2
    F --> F3

    G --> G1
    G --> G2
    G --> G3
    G --> G4

    A --> V["VERDICT"]
    B --> V
    C --> V
    D --> V
    E --> V
    F --> V
    G --> V
    H --> V
    T --> V

    V --> V1["M1: Regulatory Zone Grounding"]
    V --> V2["M2: Visual-to-Symbolic Compliance"]
```

---

# 12. Nếu chia theo “paper cần đọc kỹ” và “paper chỉ dùng làm citation”

## Nhóm A — **Must-read, ảnh hưởng trực tiếp đến proposal**

| Paper                                 | Tại sao phải đọc                           |
| ------------------------------------- | ------------------------------------------ |
| **MapDR, CVPR 2025**                  | gần nhất với sign → rule → lane            |
| **PAMR, AAAI 2026**                   | gần nhất với "rule hiệu lực tới đâu"        |
| **Reasoning to Regulate, 2026**       | mới nhất về reasoning trên traffic rules   |
| **DriveLM, ECCV 2024**                | tiền lệ inject perception có cấu trúc vào VLM |
| **TOKEN, CoRL 2024 / Semantic-Drive** | bằng chứng lợi ích của perception → MLLM   |
| **DriveBench, ICCV 2025**             | VLM trả lời thiếu căn cứ thị giác          |
| **LLM → ASP, KR 2023**                | tiền lệ LLM sinh fact, ASP suy luận        |
| **DriveReg, AAAI 2026**               | regulation-aware decision making           |
| **Traffic Scenario Logic, AAAI 2025** | spatial-temporal logic + ASP               |
| **DDL traffic-rule papers**           | exception/conflict formalization           |
| **MVV, ICCV 2025**                    | VLM limitation ở fine-grained traffic sign |
| **RF-DETR**                           | detector candidate                         |
| **RT-DETRv4**                         | detector candidate                         |
| **ActionFormer**                      | temporal localization baseline             |
| **Depth Anything 3**                  | RGB geometry                               |
| **BEVFormer / BEVDepth**              | quyết định có cần BEV hay không            |

---

# 13. Và đây là điểm literature khiến mình muốn sửa proposal thêm một chút

Sau khi nhìn toàn bộ literature này, mình **không còn muốn gọi contribution M1 đơn giản là “Regulatory Zone Detection”**.

MapDR đã làm:

$$
Sign
\rightarrow
Rule
\rightarrow
Lane
$$

Reasoning to Regulate đã làm:

$$
Sign + Lane + Scene
\rightarrow
Reasoned\ Rule
$$

DriveReg đã làm:

$$
Scenario
\rightarrow
Retrieved\ Rule
\rightarrow
LLM\ Compliance
$$

PAMR đã làm (ngầm, qua cache, không có điểm dừng):

$$
Rule\ Persistence\ across\ Segments
$$

DriveLM, TOKEN, Semantic-Drive đã làm:

$$
Perception
\rightarrow
Structured\ Input
\rightarrow
MLLM
$$

DDL/ASP literature đã làm:

$$
Formalized\ Rule + VehicleState
\rightarrow
Decision
$$

Cái còn thiếu mà VERDICT có thể tập trung là:

$$
\boxed{
RGB\ Dashcam
\rightarrow
Spatial\ Regulatory\ Extent
\rightarrow
Regulatory\ State
\rightarrow
Formal\ Verification
}
$$

Đặc biệt M1:

$$
\boxed{
\text{Where does the regulation hold?}
}
$$

chứ không phải:

$$
\text{What rule does this sign mean?}
$$

---

# 14. Novelty map sơ bộ mình sẽ dùng

```mermaid
quadrantChart
    title Research positioning of VERDICT
    x-axis "Visual grounding" --> "Formal reasoning"
    y-axis "Static / local" --> "Continuous spatio-temporal"
    quadrant-1 "Closest to VERDICT"
    quadrant-2 "Spatial grounding"
    quadrant-3 "Perception"
    quadrant-4 "Formal reasoning"

    Mapillary: [0.15, 0.25]
    MapDR: [0.55, 0.55]
    ReasoningToRegulate: [0.67, 0.60]
    DriveReg: [0.88, 0.35]
    TSL: [0.91, 0.76]
    DDL traffic rules: [0.94, 0.58]
```

Đây không phải ranking chất lượng; chỉ là **positioning theo hai trục nghiên cứu**.

---

# 15. Kết luận literature review ở thời điểm hiện tại

Mình sẽ chốt **6 nhận định**:

### 1. Traffic sign detection tự nó không còn là novelty

Có quá nhiều benchmark, detector và survey. Mapillary đã rất lớn; RF-DETR/RT-DETRv4 hiện đã rất mạnh. ([arXiv][11])

### 2. “Sign → rule → lane” đã có paper rất gần

MapDR phải được coi là **primary related work / competitor**. ([CVF Open Access][1])

### 3. “VLM reasoning about traffic rules” cũng đã xuất hiện

Reasoning to Regulate 2026 tiếp tục MapDR bằng CoT + SFT + GRPO. ([arXiv][3])

### 4. Formal traffic-rule reasoning đã có nền tảng vững

DDL và ASP/temporal logic đã được dùng để model conflicts, exceptions và traffic scenarios. ([AAAI Publications][5])

### 5. "Rule còn hiệu lực sau khi biển khuất" và "inject perception vào MLLM" đều đã có tiền lệ

PAMR (AAAI 2026) giữ rule qua các đoạn bằng cache nhưng không mô hình hoá rule dừng ở đâu ([arXiv][36]). DriveLM, TOKEN, Semantic-Drive đều làm perception trước rồi đưa kết quả có cấu trúc vào MLLM ([arXiv][38]). Vì vậy novelty của VERDICT phải nằm ở **điểm kết thúc zone có căn cứ luật** và **nội dung gói bằng chứng + kiểm chứng bằng ASP**, không nằm ở bản thân việc inject.

### 6. Khoảng trống phù hợp nhất với VERDICT nằm ở **visual grounding của regulatory extent**, sau đó nối sang formal verification

Đây là điểm mình thấy đáng giữ nhất sau literature pass này:

$$
\boxed{
\text{Sign semantics}
\neq
\text{Regulatory extent}
}
$$

và:

$$
\boxed{
\text{Regulatory extent}
+
\text{trajectory}
\rightarrow
\text{formal compliance}
}
$$

Trong các nguồn mình đã rà, mình **chưa thấy một benchmark/pipeline trực tiếp ghép cả ba: frontal dashcam → continuous spatial regulatory zone → formal symbolic compliance verification**. Đây là nhận định về phạm vi tìm kiếm hiện tại, không phải khẳng định rằng không tồn tại bất kỳ công trình nào như vậy.

---

## Thứ tự mình khuyên đọc

Mình sẽ đọc theo thứ tự:

**MapDR → PAMR → Reasoning to Regulate → DriveLM/TOKEN/DriveBench → Traffic Scenario Logic → DDL traffic-rule papers → LLM→ASP → DriveReg → MVV → TSI-CN → ActionFormer/TriDet → BEVFormer/BEVDepth/DA3 → RF-DETR/RT-DETRv4 → SAM2/grounding papers → abstention.**

Làm như vậy sẽ giúp mình **chốt novelty trước**, rồi mới quay lại M1 data/model. Đặc biệt **MapDR + Reasoning to Regulate là hai paper có khả năng buộc chúng ta phải chỉnh proposal mạnh nhất**, nên mình nghĩ nên đọc kỹ hai paper này trước khi tiếp tục thiết kế dataset.

[1]: https://openaccess.thecvf.com/content/CVPR2025/html/Chang_Driving_by_the_Rules_A_Benchmark_for_Integrating_Traffic_Sign_CVPR_2025_paper.html?utm_source=chatgpt.com "CVPR 2025 Open Access Repository"
[2]: https://miv-xjtu.github.io/MapDR/?utm_source=chatgpt.com "Driving by the Rules: A Benchmark for Integrating Traffic Sign Regulations into Vectorized HD Map"
[3]: https://arxiv.org/abs/2607.24199?utm_source=chatgpt.com "Reasoning to Regulate: Chain-of-Thought for Traffic Rule Understanding"
[4]: https://ojs.aaai.org/index.php/AAAI/article/view/41168?utm_source=chatgpt.com "Driving with Regulation: Trustworthy and Interpretable Decision-Making for Autonomous Driving with Retrieval-Augmented Reasoning | Proceedings of the AAAI Conference on Artificial Intelligence"
[5]: https://ojs.aaai.org/index.php/AAAI/article/view/33667?utm_source=chatgpt.com "Traffic Scenario Logic: A Spatial-Temporal Logic for Modeling and Reasoning of Urban Traffic Scenarios | Proceedings of the AAAI Conference on Artificial Intelligence"
[6]: https://research.monash.edu/en/publications/traffic-rules-encoding-sing-defeasible-deontic-logic/?utm_source=chatgpt.com "Traffic rules encoding sing defeasible deontic logic - Monash University"
[7]: https://ink.library.smu.edu.sg/cclaw/9/?utm_source=chatgpt.com "\"Traffic rule formalization for autonomous vehicle\" by Hanif BHUIYAN, Guido GOVERNATORI et al."
[8]: https://research.monash.edu/en/publications/traffic-rules-compliance-checking-of-automated-vehicle-maneuvers/?utm_source=chatgpt.com "Traffic rules compliance checking of automated vehicle maneuvers - Monash University"
[9]: https://link.springer.com/article/10.1007/s12626-023-00147-x?utm_source=chatgpt.com "Driving Decision Making of Autonomous Vehicle According to Queensland Overtaking Traffic Rules | The Review of Socionetwork Strategies | Springer Nature Link"
[10]: https://journals.sagepub.com/doi/10.3233/FAIA190320?utm_source=chatgpt.com "Defeasible Systems in Legal Reasoning: A Comparative Assessment, 2026"
[11]: https://arxiv.org/abs/1909.04422?utm_source=chatgpt.com "The Mapillary Traffic Sign Dataset for Detection and Classification on a Global Scale"
[12]: https://doi.org/10.1109/ijcnn.2013.6706807?utm_source=chatgpt.com "Detection of traffic signs in real-world images: The German traffic sign detection benchmark"
[13]: https://www.sciencedirect.com/science/article/pii/S2590123024017961?utm_source=chatgpt.com "Computational methods for automatic traffic signs recognition in autonomous driving on road: A systematic review - ScienceDirect"
[14]: https://www.mdpi.com/1424-8220/23/10/4674?utm_source=chatgpt.com "Recent Advances in Traffic Sign Recognition: Approaches and Datasets"
[15]: https://www.researchgate.net/publication/397819805_The_Road_Ahead_A_Comprehensive_Review_of_Recent_Advances_in_Traffic_Sign_and_Lane_Line_Recognition_for_Autonomous_Systems?utm_source=chatgpt.com "(PDF) The Road Ahead: A Comprehensive Review of Recent Advances in Traffic Sign and Lane Line Recognition for Autonomous Systems"
[16]: https://www.researchgate.net/publication/381226652_Vietnamese_Traffic_Sign_Recognition_Using_Deep_Learning?utm_source=chatgpt.com "Vietnamese Traffic Sign Recognition Using Deep Learning | Request PDF"
[17]: https://scholarx.skku.edu/item/2919151a-fd57-4cfb-9871-2712022ea056?utm_source=chatgpt.com "Towards Real-Time Vietnamese Traffic Sign Recognition on Embedded Systems"
[18]: https://qldiem.ctu.edu.vn/ql/docgia/tapchiquocte-2019/baibao-72396.html?utm_source=chatgpt.com "A Model for Real-Time Traffic Signs Recognition Based on the YOLO Algorithm – A Case Study Using Vietnamese Traffic Signs :: Xuất bản - Tạp chí - Đại Học Cần Thơ"
[19]: https://openaccess.thecvf.com/content/ICCV2025W/DataCV/html/Garg_Mapillary_Vistas_Validation_for_Fine-Grained_Traffic_Signs_A_Benchmark_Revealing_ICCVW_2025_paper.html?utm_source=chatgpt.com "ICCV 2025 Open Access Repository"
[20]: https://arxiv.org/abs/2303.05499?utm_source=chatgpt.com "Grounding DINO: Marrying DINO with Grounded Pre-Training for Open-Set Object Detection"
[21]: https://arxiv.org/abs/2408.00714?utm_source=chatgpt.com "SAM 2: Segment Anything in Images and Videos"
[22]: https://ai.meta.com/research/sam3/?utm_source=chatgpt.com "SAM 3"
[23]: https://arxiv.org/abs/2106.10271?utm_source=chatgpt.com "End-to-end Temporal Action Detection with Transformer"
[24]: https://www.ecva.net/papers/eccv_2022/papers_ECCV/html/7278_ECCV_2022_paper.php?utm_source=chatgpt.com "ECVA | European Computer Vision Association"
[25]: https://openaccess.thecvf.com/content/CVPR2023/papers/Shi_TriDet_Temporal_Action_Detection_With_Relative_Boundary_Modeling_CVPR_2023_paper.pdf?utm_source=chatgpt.com "TriDet: Temporal Action Detection With Relative Boundary Modeling"
[26]: https://arxiv.org/abs/2303.09055?utm_source=chatgpt.com "TemporalMaxer: Maximize Temporal Context with only Max Pooling for Temporal Action Localization"
[27]: https://arxiv.org/abs/2203.17270?utm_source=chatgpt.com "BEVFormer: Learning Bird's-Eye-View Representation from Multi-Camera Images via Spatiotemporal Transformers"
[28]: https://ojs.aaai.org/index.php/AAAI/article/view/25233?utm_source=chatgpt.com "BEVDepth: Acquisition of Reliable Depth for Multi-View 3D Object Detection | Proceedings of the AAAI Conference on Artificial Intelligence"
[29]: https://proceedings.iclr.cc/paper_files/paper/2026/hash/e4cd50120b6d7e8daff1749d6bbaa889-Abstract-Conference.html?utm_source=chatgpt.com "Depth Anything 3: Recovering the Visual Space from Any Views"
[30]: https://arxiv.org/abs/2511.09554?utm_source=chatgpt.com "RF-DETR: Neural Architecture Search for Real-Time Detection Transformers"
[31]: https://arxiv.org/abs/2510.25257?utm_source=chatgpt.com "RT-DETRv4: Painlessly Furthering Real-Time Object Detection with Vision Foundation Models"
[32]: https://arxiv.org/abs/1705.08500?utm_source=chatgpt.com "Selective Classification for Deep Neural Networks"
[33]: https://proceedings.mlr.press/v97/geifman19a?utm_source=chatgpt.com "SelectiveNet: A Deep Neural Network with an Integrated Reject Option"
[34]: https://aclanthology.org/2024.findings-acl.767/?utm_source=chatgpt.com "Selective “Selective Prediction”: Reducing Unnecessary Abstention in Vision-Language Reasoning - ACL Anthology"
[35]: https://aclanthology.org/2025.tacl-1.26/?utm_source=chatgpt.com "Know Your Limits: A Survey of Abstention in Large Language Models - ACL Anthology"
[36]: https://arxiv.org/abs/2509.22756 "Persistent Autoregressive Mapping with Traffic Rules for Autonomous Driving (PAMR, AAAI 2026)"
[37]: https://arxiv.org/html/2410.23780v2 "Driving by the Rules: A Benchmark for Integrating Traffic Sign Regulations into Vectorized HD Map (bản HTML)"
[38]: https://arxiv.org/abs/2312.14150 "DriveLM: Driving with Graph Visual Question Answering (ECCV 2024)"
[39]: https://arxiv.org/abs/2310.02251 "Talk2BEV: Language-enhanced Bird's-eye View Maps for Autonomous Driving (ICRA 2024)"
[40]: https://arxiv.org/abs/2407.00959 "Tokenize the World into Object-level Knowledge to Address Long-tail Events in Autonomous Driving (TOKEN, CoRL 2024)"
[41]: https://arxiv.org/abs/2311.10813 "A Language Agent for Autonomous Driving (Agent-Driver)"
[42]: https://arxiv.org/abs/2512.12012 "Semantic-Drive: Democratizing Long-Tail Data Curation via Open-Vocabulary Grounding and Neuro-Symbolic VLM Consensus"
[43]: https://arxiv.org/abs/2310.11441 "Set-of-Mark Prompting Unleashes Extraordinary Visual Grounding in GPT-4V"
[44]: https://arxiv.org/abs/1911.06258 "Iterative Answer Prediction with Pointer-Augmented Multimodal Transformers for TextVQA (M4C, CVPR 2020)"
[45]: https://arxiv.org/abs/2501.04003 "Are VLMs Ready for Autonomous Driving? An Empirical Study from the Reliability, Data, and Metric Perspectives (DriveBench, ICCV 2025)"
[46]: https://arxiv.org/abs/2311.10793 "Traffic Sign Interpretation in Real Road Scene"
[47]: https://arxiv.org/abs/2603.23034 "Traffic Sign Recognition in Autonomous Driving: Dataset, Benchmark, and Field Experiment (TS-1M)"
[48]: https://arxiv.org/abs/2005.09496 "RoadText-1K: Text Detection & Recognition Dataset for Driving Videos"
[49]: https://openaccess.thecvf.com/content/CVPR2021/html/Nguyen_Dictionary-Guided_Scene_Text_Recognition_CVPR_2021_paper.html "Dictionary-guided Scene Text Recognition (VinText, CVPR 2021)"
[50]: https://arxiv.org/abs/2307.07699 "Leveraging Large Language Models to Generate Answer Set Programs (KR 2023)"
[51]: https://arxiv.org/abs/2502.09211 "Visual Graph Question Answering with ASP and LLMs for Language Parsing"
