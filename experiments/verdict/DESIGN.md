# Thiết kế thực nghiệm VERDICT: dữ liệu, perception, VLM, latent hub

Tài liệu trả lời các mục trong [goal.md](../../goal.md). Ở đây ghi những gì **đã làm hoặc đã chốt**; mỗi mục có trạng thái và đường dẫn tới code hoặc kết quả. Phần chưa làm được ghi rõ là chưa làm.

**Tài liệu liên quan:**
- kế hoạch và trạng thái: [PLAN.md](PLAN.md);
- nhật ký: [LOG.md](LOG.md);
- metric: [METRICS.md](METRICS.md);
- suy luận và chứng minh: [REASONING.md](REASONING.md).

## 1. Dữ liệu: toàn bộ nguồn, số lượng, cách chia

| Nguồn | Nội dung | Số lượng | Nhãn | Dùng cho | Chia | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| **Streetview** (tự quay 09/09/2026, TP.HCM, 1280×720, khoảng 24,9 fps) | 61 clip × 3 phút, 3 chuỗi liên tục | 181,2 phút; 342 quy định đang giữ (mọi mã); **237 trong phạm vi**, **130 vùng**, 82 P.102 | 4 lượt gán (model đề xuất, Nhân duyệt 31 mục và 90 frame đi ngang, kiểm kê lại đủ mọi mã) | Bài toán chính, tất cả thí nghiệm | Theo đoạn liên tiếp (bảng dưới) | Đã khóa split; 103 mục `needs_human` chưa duyệt |
| Biển phụ streetview | Crop biển phụ dưới biển chính | 115 đề xuất, 111 Nhân đã duyệt loại | Loại (giờ / loại xe / chữ / khác); chữ hầu như không đọc được ở 720p | P5 (loại biển phụ) | Theo split streetview | Chưa dùng |
| star092304 detection (HF, CC-BY-4.0) | Ảnh biển giao thông VN có box | 10.157 ảnh (8.125 / 1.016 / 1.016), 82 lớp | Box và lớp | Train detector E1 (trước đây); crop cho P2 | Split gốc của dataset | Đã dùng cho P2 |
| star092304 biển phụ (`labels/supp_star092304`) | Crop vùng dưới biển | 2.772 crop; 35 nội dung tiếng Việt đọc được (theo biển, sau gộp trùng) | Chữ, đọc được hay không, loại | Thí nghiệm đọc chữ biển phụ (perception) | Theo biển, 70/15/15 (dự kiến) | Chưa chạy |
| RoadBuddy public test (CC-BY-NC-4.0) | 24 clip ngắn 4–12 s | 24 clip, nhãn vùng v2 (Sonnet) | Vùng, áp cho đường mình | Thêm vào train cho form biển / nút giao (LoRA, latent hub) | Toàn bộ vào train | Đang tích hợp (29/11) |
| RoadBuddy train (CC-BY-NC-4.0) | 549 clip × 7 frame | 1.490 câu hỏi đáp về làn, hướng, biển chỉ dẫn, tốc độ | Câu trả lời có lập luận | Dữ liệu phụ cho LoRA (đa nhiệm, hiểu luật giao thông VN); QA mô tả cho stage 1 của hub | Toàn bộ vào train | Đã tải QA (`data/00_raw/roadbuddy_train/qa.json`); ảnh chưa tải |

**Cách chia streetview** (`configs/datasets/streetview_splits.yaml`). Chia theo đoạn liên tiếp của chuyến đi, để không có biển hay đoạn đường nào xuất hiện ở hai tập. Chỉ tính các mã trong phạm vi:

| Tập | Clip | Phút | Quy định trong phạm vi | Vùng | P.102 | "Áp cho đường mình" (có / không / không chắc) |
| --- | --- | --- | --- | --- | --- | --- |
| train | MOVI1536–1571 (34) | 99,9 | 109 | 52 | 44 | 52 / 47 / 10 |
| val | MOVI1572–1579 (8) | 24,1 | 41 | 23 | 15 | 23 / 15 / 3 |
| test | MOVI1580–1598 (19) | 57,2 | 87 | 55 | 23 | 56 / 24 / 7 |

**Quy tắc dùng tập:**
- train dùng để học (P2, P3, P4, LoRA, latent hub);
- val dùng để chọn ngưỡng, prompt và checkpoint;
- test chỉ đọc một lần cho mỗi phương pháp đã khóa.

**Giới hạn đã biết:**
- P.127 có 7 vùng ở train, 0 ở val, 1 ở test, nên không chấm riêng P.127 được.
- Quan hệ giữa biển có 59 cặp (45 chồng lấp, 14 bổ sung, 0 bác bỏ); test chỉ có 2 cặp bổ sung.
- Chưa kiểm xem chuyến đi có quay lại cùng con phố ở hai tập khác nhau không.

## 2. Perception: từng bộ, nhiệm vụ, cách cung cấp cho VLM

| Bộ | Nhiệm vụ | Model và cách train | Dữ liệu | Cung cấp cho VLM | Kết quả (val / test) | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| P0. Segmentation | Bản đồ ngữ nghĩa mặt đường (vạch qua đường, lề, vỉa hè, đèn) | Mask2Former Swin-L Mapillary, pretrained, **không train**; mỗi 10 frame, ảnh 320×180 | — | Đầu vào của P4 và đặc trưng của latent hub | — | Đã chạy cho 61 clip (Kaggle) |
| P1. Phát hiện biển | Box và lớp biển mỗi frame | YOLO26-M (E1), train trên star092304; chạy mỗi 2 frame, ngưỡng 0,05 | star092304 | Mốc biển có id (`S12`), crop | Recall quy định theo nhóm: val 0,87 | **Giữ E1, không train lại**: đạt tiêu chí, lỗi chính là nhầm mã nên giao cho P2 |
| P1b. Track | Gom box thành một biển | Liên kết offline theo nhóm biển (`build_tracks`) | — | Track → mốc biển | — | Xong |
| P2. Phân loại mã | P.102 / P.130 / P.131a / P.127 / khác, trên crop | yolo11s-cls (pretrained ImageNet), 30 epoch, imgsz 128, batch 256, seed 0; checkpoint tốt nhất trên crop streetview val | Train: crop star092304 + crop streetview train (11.513 ảnh). Val: 286 crop / 40 biển. Test: 589 crop / 85 biển | Mã của mốc biển (dữ kiện loại H; VLM không được đổi) | Acc theo biển 0,80 / 0,80, so với detector 0,73 / 0,64; macro-F1 0,79 / 0,78, so với 0,68 / 0,73 | Xong |
| P3. Điểm đi ngang | Frame xe đi ngang chân cột | Frame cuối của track + độ lệch; độ lệch = median trên train | 29 frame đi ngang do người gán ở train | `t_pass` của mốc biển | Sai số median 5 / 9 frame (0,2 / 0,4 s) | Xong |
| P4. Ứng viên nút giao | Các thời điểm có thể là nút giao | Heuristic trên P0 (vạch qua đường ≥ 0,02, hoặc mặt đường chạm mép trái/phải ≥ 0,5; gộp 3 s). Đã thử bộ học được (gradient boosting): overfit, thua heuristic | Nhãn tự sinh từ vùng: dương = điểm kết thúc, âm = bên trong vùng | Danh sách ứng viên có id (`J7`), mỗi ứng viên 3 frame và gợi ý ("có vạch qua đường", "khoảng mở bên hông") | Độ phủ điểm kết thúc trong ±3 s: 0,85 / 1,00, với khoảng 9,3 ứng viên mỗi phút | Xong (đổi vai trò 29/11) |
| P5. Biển phụ: loại + OCR nháp | Có / không và loại (S.508 giờ, S.505a loại xe, S.501 khoảng cách, S.503 hướng, S.509 chữ); OCR đọc chữ làm **bản nháp** cho VLM | yolo11s-cls imgsz 160, 40 epoch; OCR VietOCR (pretrained, rồi fine-tune) | star092304: 2.772 crop, chia theo nhóm nội dung; streetview: 111 crop Nhân duyệt (chỉ dùng đánh giá), cắt lại bằng chính hàm của pipeline | Loại kèm xác suất; "OCR đọc: '…' (độ tin cậy)" → VLM xác nhận / sửa; ontology kiểm tra biển phụ có hợp lệ với mã biển | — | Code xong (`perception_plates.py`), chờ GPU |
| P7. Giao thông hỗn hợp | Phát hiện + theo vết xe máy, ô tô, buýt, tải, người | YOLO11-m COCO + ByteTrack, mỗi 2 frame, imgsz 960 (không fine-tune) | — | Nối mốc biển bị xe che; loại xe mà luật áp dụng; bộ perception "giao thông" cho hub | — | Code xong (`perception_vehicles.py`), đã xếp hàng GPU1 |
| P6. Hình học "áp cho đường mình" | Vị trí, quỹ đạo của biển trong ảnh | Tính trực tiếp từ track (không train) | — | Đưa vào latent hub (12 số hình học) | Chưa đo AUC riêng | Một phần |

**Ghi chú về setup train.** goal.md gợi ý học cách setup của unsloth và các paper. Hiện P2 dùng setup mặc định đã kiểm chứng của ultralytics (AdamW tự chọn lr, augmentation mặc định). LoRA của latent hub dùng transformers + peft thay vì unsloth, vì cần hook vào lớp embedding (xem §4). **Chưa** dò siêu tham số.

## 3. VLM xử lý thông tin perception thế nào (kênh văn bản, thí nghiệm 2)

Code: `experiments/verdict/run_vlm_perception.py`, phiên bản v3.

1. **Gói bằng chứng có id.** Mỗi mục perception có id. VLM chỉ được dẫn các id có trong gói; dẫn id lạ bị tính là bằng chứng bịa (`hallucination_rate`).
2. **Chỉ hỏi những gì perception không trả lời được** (dữ kiện loại I), tách thành hai loại form:
   - **form biển** (một form cho mỗi mốc biển): VLM nhận gói JSON (id, mã do perception đề xuất, độ tin cậy, `t_pass`), 2 crop gần (kèm cột và biển phụ) và 1 frame toàn cảnh có box. VLM trả về: có áp cho đường mình không, loại biển phụ, tốc độ (chỉ với P.127), và các id đã dùng.
   - **form nút giao** (một form cho mỗi ứng viên, hỏi một lần): VLM nhận 3 frame (trước 1 s, đúng lúc, sau 1 s) cùng gợi ý của perception, và trả lời một từ: intersection / alley / none. Điểm số là xác suất của "intersection" ở token đầu (logprob), nên chọn được ngưỡng trên val và dùng được cho đường coverage–risk.
3. **VLM không quyết mã biển hay vùng.** Mã lấy từ P2. Vùng do ASP suy ra: kết thúc ở nút giao đầu tiên được xác nhận sau điểm đi ngang, cùng với quan hệ, P.102 và abstain.
4. **Cấu hình sinh:** temperature 0, tắt thinking. Luật trong system prompt được sinh tự động từ ontology (`vlm_window.ontology_rules`), không viết tay.

**Các phiên bản đã thử trên val** (chi tiết trong LOG):

| Phiên bản | Cách hỏi | Kết quả |
| --- | --- | --- |
| v1 | Mỗi biển một form, trong đó phán luôn mọi ứng viên | Các form mâu thuẫn nhau về cùng một ứng viên |
| v2 | Tách form nút giao | VLM quá thận trọng: recall nút giao 0,18 |
| v3 | Thêm logprob và gợi ý perception | Đang chạy |

## 4. Latent hub (kênh latent, thí nghiệm 3)

> **Cập nhật 29/11:** theo yêu cầu dùng encoder thay cho MLP nhỏ, đã tổng hợp tài liệu ở [LATENT_HUB_RESEARCH.md](LATENT_HUB_RESEARCH.md). Thiết kế **v2**: mỗi bộ perception = token phần tử → encoder 2 lớp (d = 256) → K query cross-attention → Linear + LayerNorm + cổng; giữ token MLP tóm tắt của v1. Train 2 stage: căn chỉnh hub, rồi LoRA. Có 9 đối chứng, trong đó quan trọng nhất là "đầu ra perception viết thành chữ" và "xáo đặc trưng". Bảng dưới là **v1** (MLP), giữ lại để so với v2 cùng K.


Code: `experiments/verdict/latent_hub.py`. **Trạng thái:** code xong, chưa build dữ liệu và chưa train; bước build bị dừng khi server sập.

**Ý tưởng.** Thông tin bên trong perception được đưa thẳng vào không gian embedding của VLM dưới dạng soft token, thay vì phải nén thành chữ.

| Thành phần | Chi tiết |
| --- | --- |
| Bộ perception "biển" | Vector 1.300 chiều = xác suất 5 lớp của P2 + embedding lớp áp chót của P2 (1.280, trung bình trên tối đa 4 crop) + 15 số hình học (tâm và kích thước box ở frame đầu, frame rõ nhất, frame cuối; thời lượng track; số box; điểm detector) |
| Bộ perception "nút giao" | Vector 200 chiều = 18 đặc trưng segmentation (tỉ lệ vạch qua đường, tỉ lệ mặt đường và lề ở dải trái/phải tại 3 độ cao, độ rộng đường, đèn, giàn biển) tại 9 frame lân cận + 2 hiệu số, + 2 cờ gợi ý |
| Projector (mỗi bộ một cái) | LayerNorm → Linear(d, 1024) → GELU → Linear(1024, 2560·K); K = 4 token cho biển, 2 cho nút giao (2560 = hidden size của Qwen3.5-4B) |
| Cách chèn | Thêm token đặc biệt `<|perc|>`. Prompt ghi "Perception latent for S12: `<|perc|>` × K". Một forward hook trên lớp embedding thay embedding của các token này bằng đầu ra của projector |
| Chuẩn hóa | Đặc trưng chuẩn hóa theo mean / std của tập train |
| Train | LoRA r = 16, α = 32, dropout 0,05 trên q/k/v/o/gate/up/down của language model; projector train cùng lúc. AdamW lr 1e-4, tích lũy gradient 8, 2 epoch, bf16, gradient checkpointing. Loss chỉ tính trên token của câu trả lời |
| Nhãn train | Form sinh từ đáp án của tập train (`verdict.sv.forms`): "áp cho đường mình" từ nhãn; ứng viên trong ±3 s quanh điểm kết thúc = intersection, bên trong vùng = none |
| **Đối chứng công bằng** | "Text + LoRA": cùng code, cùng dữ liệu, cùng prompt và ảnh, cùng siêu tham số, chỉ khác là không có token `<|perc|>` và projector. So latent với đối chứng này tách được tác dụng của *kênh* khỏi tác dụng của *việc train thêm* |
| Suy luận | Sinh form biển; P(intersection) từ logit; vùng do cùng hàm `assemble()` (ASP) như thí nghiệm 2 |

**Rủi ro đã biết:**
- dữ liệu train nhỏ (train có 52 vùng; số mẫu chính xác có sau bước build), dễ overfit;
- chưa dùng unsloth;
- kết quả kênh latent chỉ đưa vào paper nếu vượt đối chứng text + LoRA trên test, có khoảng tin cậy (claim C4 là claim có điều kiện).

## 5. Thí nghiệm (tên gọi thống nhất)

| Tên | Mô tả | Trạng thái |
| --- | --- | --- |
| Chỉ khi thấy biển | Vùng = khoảng còn thấy biển | Có số trên bộ nhãn cũ |
| Đến nút giao kế | Mọi biển đều có vùng, kết thúc ở sự kiện heuristic kế tiếp | Có số trên bộ nhãn cũ |
| Perception + luật | Perception + ontology + ASP, không VLM | val IoU đầu–cuối 0,49, test 0,51 |
| VLM đơn, không / có ontology | Qwen3.5-4B, Qwen3.5-9B, Qwen3.8-27B | 4B và 9B trên val: recall ≤ 0,13, IoU ≤ 0,03. 27B đang chạy |
| VLM + perception, kênh văn bản | Qwen3.5-4B | v2 trên val: IoU 0,40, BA "áp cho đường mình" 1,00. v3 đang chạy |
| VERDICT, kênh latent, so với text + LoRA | Qwen3.5-4B | Chưa train |
| Ablation VERDICT | Không ASP, không abstain, không quy tắc quan hệ, không điểm đi ngang | Chưa làm |
