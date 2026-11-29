# VERDICT: claim nào đứng, claim nào không (29/11)

Tổng hợp từ các bảng sinh tự động; mọi số dưới đây lấy nguyên từ các file đó:

- `RESULTS_TABLES.md` (T1–T6);
- `ABLATION_PERCEPTION.md`;
- `COST_HALLUCINATION.md`;
- `ONTOLOGY_CHECK.md`;
- `latent_g1.json`, `plates_v3.json`, `perception/quality/*.json`.

Quy ước:

- Test: 19 clip, 57,2 phút video, 55 vùng vàng. Paired clip bootstrap 2000 lần; "hiệu [CI95]".
- Ngưỡng P(nút giao) chọn bằng khớp tỉ lệ nền của train, không dùng nhãn val hay test.

## 1. Bảng tóm tắt

| # | Claim (goal.md) | Kết luận | Bằng chứng chính |
| --- | --- | --- | --- |
| C1 | Khái niệm + dataset: luật áp dụng ở đâu, phạm vi nào, quan hệ chồng lấp / bổ sung / bác bỏ | **Có dataset, kèm hạn chế về nhãn** | 61 clip streetview chia liền mạch (52 / 23 / 55 vùng), 59 quan hệ vàng (45 chồng lấp, 14 bổ sung, **0 bác bỏ**). Hạn chế ở mục 3 |
| C2a | Ontology giúp VLM đơn | **Đứng một phần** | IoU tăng ở cả 3 cỡ, có ý nghĩa ở 27B: +0,061 [+0,007; +0,118]; 4B +0,047 [−0,011; +0,117], 9B +0,042 [−0,027; +0,099]. Nhưng tỉ lệ kết thúc sớm cũng tăng: 4B +0,545, 27B +0,444 (CI không chứa 0) |
| C2b | Ontology + ASP đúng và kiểm chứng được | **Đứng** | Kiểm tĩnh 0 lỗi; 642 tình huống theo path đều đúng; ASP trùng bản cài độc lập bằng Python trên 5.000 ca ngẫu nhiên; mutation 27/27. Đã tìm và bỏ 1 mệnh đề chết |
| C2c | ASP làm tăng độ chính xác của pipeline | **Không đứng trên dữ liệu này** | Bỏ ASP (T3, hệ chính): IoU 0,465 so với 0,449. Toàn bộ chênh lệch là 1 biển bị abstain do lệch biên 1 s (AUDIT B8); bản "không ASP" vô tình chọn đúng nút giao kế tiếp, còn với biên 0 s biển đó kết thúc ở nút giao sai (T7). Vai trò của ASP là kiểm tra nhất quán và xử lý P.102 / biển không áp; 0 ca bác bỏ nên quy tắc quan hệ không đổi vùng nào |
| C3a | Perception + VLM nhỏ hơn hẳn VLM đơn (thí nghiệm 2) | **Đứng** | 4B + perception so với 4B đơn: IoU +0,390 [+0,303; +0,492]; kết thúc sớm −0,522; trả lời đúng "áp cho đường mình" +0,475 |
| C3b | Model nhỏ chuyên biệt hơn VLM lớn | **Đứng về độ chính xác** | 4B + perception so với 27B đơn: IoU 0,449 so với 0,093, hiệu +0,355 [+0,250; +0,462]; khoảng 4,3 B so với 27 B tham số |
| C3c | … và rẻ hơn | **Đứng một phần** | Phía VLM rẻ hơn: 534 nghìn so với 1,71 triệu token, 23 s so với 464 s, trọng số 9,3 so với 23,4 GB. Nhưng **tổng thời gian GPU cao hơn**: 703 s so với 218 s (4B đơn) và 464 s (27B đơn), vì perception chạy tuần tự từng ảnh, chưa tối ưu |
| C3d | Mỗi phần cần VLM | **Một phần** | So với "Perception + luật" (không VLM): IoU −0,066 [−0,183; +0,073] (không khác); kết thúc sớm −0,263 [−0,438; −0,130]; trả lời đúng "áp cho đường mình" +0,188 [+0,059; +0,308]. VLM đáng giá ở "áp hay không" và xác nhận nút giao, không ở IoU |
| C4 | Latent hub trao đổi hiệu quả hơn văn bản | **Không đứng** | Không biến thể latent nào hơn văn bản cùng lượng thông tin: MLP, encoder, v3b đều 3 seed; v3b + chưng cất 1 seed. Đối chứng token rỗng: encoder không đổi, v3b rỗng còn tốt hơn. Theo từng bộ: biển (+ biển phụ) không qua G1, nút giao không qua G2 / G3 |
| C5 | Suy luận tất định giảm hallucination | **Đứng về cấu trúc, đo được một phần** | VLM đơn: trong 51 vị trí dự đoán thừa, 5 vị trí bịa hoàn toàn và 27 sai mã. Pipeline: 0 id bịa, 0 trả lời hỏng; VLM không tạo được mốc biển mới; vùng do ASP suy ra. Dự đoán thừa của pipeline (57 / 103) chưa được xem bằng mắt |

## 2. Ablation theo perception (`ABLATION_PERCEPTION.md`, quy tắc cố định PLAN §8)

| Bộ | Kết luận | Vì sao |
| --- | --- | --- |
| P2 phân loại mã | lợi thật | đúng mã +0,185 [+0,018; +0,343], chi phí không tăng |
| P3 điểm đi ngang | lợi thật | IoU +0,033 (độ lệch 36 frame); +0,172 so với bắt đầu lúc thấy biển |
| P4 ứng viên nút giao (segmentation) | lợi thật (chỉ giảm chi phí) | độ chính xác không đổi, gọi VLM ít hơn 3,9 lần, −74,8 % token |
| Gợi ý segmentation trong prompt | lợi thật | IoU +0,033 [+0,002; +0,075]; AUROC 0,834 so với 0,762 |
| P5 biển phụ + OCR (v2 và v3) | không đo được | metric hiện tại không phụ thuộc loại biển phụ |
| P7 giao thông hỗn hợp | không đo được trên test, có hại trên val | luật nối gộp nhầm 4 / 7 lần kiểm được |

## 3. Chất lượng perception (yêu cầu "mỗi bộ được huấn luyện tốt, đảm bảo đúng")

| Bộ | Số đo trên dữ liệu của mình | Đạt? |
| --- | --- | --- |
| P1 detector | recall theo nhóm biển, val 0,87 | đạt |
| P2 phân loại mã | đúng theo biển, val / test 0,80 / 0,80 (detector 0,73 / 0,64) | đạt |
| P3 điểm đi ngang | sai số median 0,2 / 0,4 s | đạt |
| P4 ứng viên nút giao | phủ điểm kết thúc ±3 s: 0,85 / 1,00; trên mẫu 40 frame, recall frame có nút giao 1,00, precision 0,56 | đạt (vai trò gợi ý) |
| P0 segmentation | vạch qua đường: precision 0,90, recall 1,00 (mẫu phân tầng); riêng "mở bên hông" thì yếu (0,46 / 0,43) | đạt cho vạch qua đường |
| P5 biển phụ (v3) | đúng loại streetview test 0,674 (v2: 0,435), có / không 0,826; star092304 0,953 | **gần đạt** (tiêu chí 0,7) |
| P5b OCR | CER 0,56–0,67; ở 720p chỉ 2 / 309 bản nháp đủ tin cậy | không đạt; ghi là hạn chế |
| P7 giao thông | xe máy: recall theo số lượng 0,55, precision 1,00; ô tô 0,88 / 0,90; luật nối biển 3 đúng / 4 nhầm | **không đạt** cho xe máy; luật nối cần sửa |

## 4. Hạn chế phải ghi trong paper

1. **Nhãn:**
   - do LLM đề xuất, người mới duyệt một phần (103 mục chờ Nhân);
   - test có thể thiếu 4–7 biển, chủ yếu P.102;
   - 4 vùng vàng kết thúc ở "biển cùng họ", trái ontology (đang hỏi Nhân);
   - nhãn RoadBuddy chưa ai duyệt (chỉ dùng train).
2. **Quy mô nhỏ:** 55 vùng test, 19 clip. Nhiều CI rộng; ablation trên val (23 vùng) chỉ đọc xu hướng.
3. **Biên 1 s** giữa bộ chọn điểm kết thúc và ASP (AUDIT B8): 1–2 abstain mỗi run VLM, 8 ở Perception + luật. Không sửa sau khi thấy test. Phân tích độ nhạy làm sau khi thấy test (T7): với biên 0 s hết abstain, IoU các run VLM đổi ≤ 0,001, Perception + luật 0,515 → 0,525; kết luận không đổi.
4. **0 ca bác bỏ** trong dữ liệu: quan hệ bác bỏ và biển hết cấm (DP.*) chỉ được kiểm bằng tình huống, không có trên video thật.
5. **Perception chưa tối ưu tốc độ**, nên claim "rẻ hơn" chỉ đúng cho phía VLM.
6. **Đếm thủ công một người:** P7 / P0 được đếm bởi một người (agent) trên 40 frame.

## 5. Còn mở

- Nhân: duyệt nhãn, trả lời 4 vùng trái ontology, đối chiếu điều khoản (O3c), xác nhận danh sách thiếu nhãn.
- Nếu cần claim "rẻ hơn" ở mức toàn hệ:
  - chạy P1 theo lô hoặc bước nhảy lớn hơn;
  - đo lại độ chính xác với cấu hình đó (chưa làm).
- Nếu cần P7 có ích:
  - fine-tune trên xe máy VN (cần box có nhãn);
  - viết lại luật nối.
