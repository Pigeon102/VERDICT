# VERDICT: kế hoạch chung (vùng hiệu lực + kết luận tuân thủ)

Cập nhật 22/11/2026. Thay cho [VERDICT_ke_hoach_M1.md](../VERDICT_ke_hoach_M1.md) và [VERDICT_roadmap_nguoi_B.md](../VERDICT_roadmap_nguoi_B.md); hai file đó giữ lại làm lịch sử.

## 1. Thay đổi

Trước đây dự án chia hai giai đoạn: M1 dựng vùng hiệu lực, M2 kiểm tra phương tiện, làm sau khi M1 xong. Từ nay hai phần làm **cùng lúc, trong một pipeline, trên cùng bộ nhãn**:

- **Đầu ra 1: vùng hiệu lực.** Quy định nào, bắt đầu và kết thúc ở đâu, áp cho làn và loại xe nào, nằm ở đâu trên mặt đường.
- **Đầu ra 2: kết luận tuân thủ.** Với xe mình và từng xe khác: `Violation` / `Compliant` / `Abstain`, kèm lý do.

**Lý do gộp:**
- Đầu ra 2 dùng trực tiếp đầu ra 1.
- Phần lớn hạ tầng của M2 đã có: telemetry, vùng trên mặt đường, làn, xe trong vùng, xe đứng yên.
- Tách giai đoạn khiến phần vi phạm bị dồn về cuối và không có nhãn.
- Paper cần một câu chuyện liền mạch từ video tới kết luận.

Proposal tương ứng: [docs/final/01_proposal.md](01_proposal.md). Các vấn đề V1–V10 nhắc tới dưới đây là các mục trong proposal đó.

## 2. Đích cuối

| # | Kết quả | Chứng minh cho |
| --- | --- | --- |
| 1 | Pipeline chạy từ video tới vùng hiệu lực và kết luận tuân thủ, có trace | Toàn bộ |
| 2 | Tập kiểm tra từ video dài: nhãn vùng (bắt đầu, kết thúc, sự kiện nút giao / ngõ hẻm) và nhãn vi phạm trên cùng đoạn | RQ1, C5 |
| 3 | Bảng so sánh Z0, Z1, I0, kiểu MapDR, B0, VERDICT | RQ2, C2 |
| 4 | Bảng ablation perception (đã có phần lớn) | RQ3, C3 |
| 5 | Bảng vi phạm theo loại vi phạm và loại xe, tách xe máy / ô tô | RQ4, C4 |
| 6 | Đường coverage–accuracy khi bật / tắt từ chối | RQ5 |
| 7 | Paper và slide cuối kỳ | |

## 3. Vi phạm được kiểm tra

Chỉ chọn những vi phạm camera cho đủ bằng chứng (chi tiết ở V8 trong proposal):

| Vi phạm | Xe | Bằng chứng | Còn thiếu |
| --- | --- | --- | --- |
| Đi vào đường cấm (P.101, P.102) | Xe mình | Xe đi qua điểm đi vào | Luật ASP, hướng đi |
| Dừng / đỗ trong vùng cấm (P.130, P.131a) | Xe khác | Xe trong vùng, đứng yên | Ngoại lệ (trạm buýt, đèn đỏ, kẹt xe), luật ASP |
| Sai làn dành riêng (R.412) | Xe khác | Làn của xe, loại xe | Loại xe, đọc biển R.412 |
| Đi sai làn theo loại xe (P.127c) | Xe khác | Ô biển ↔ làn, loại xe theo ô, làn và loại của xe | Phân tích biển ghép, gán ô ↔ làn |

Vi phạm tốc độ là future work (không có nguồn tốc độ đáng tin cậy). Luồng đầy đủ: [design/luong_he_thong.md](02_luong_he_thong.md).

Vì loại xe của xe mình đã biết trước, các vi phạm của xe mình kiểm tra được sớm nhất. Đây là phần nên làm đầu tiên.

## 4. Lịch (tuần 9–12)

Tuần 1 bắt đầu 28/09/2026, nên tuần 9 bắt đầu 23/11. Kế hoạch giả định tuần 12 kết thúc khoảng 20/12; hạn nộp thật chưa xác nhận.

| Tuần | Nhân (dữ liệu + luật) | Nhựt (pipeline + mô hình) | Xong khi |
| --- | --- | --- | --- |
| 9 (23–29/11) | Xác nhận nhãn 24 clip. Chọn 20–30 đoạn YouTube dài vài phút, gán: frame xe đi ngang biển, điểm kết thúc, nút giao / ngõ hẻm | Luật vi phạm đi vào đường cấm (xe mình) trong ASP. Bộ tìm nút giao / ngõ hẻm bản đầu. Chạy pipeline trên đoạn dài | Có kết luận vi phạm đầu tiên cho xe mình; đoạn dài chạy được |
| 10 (30/11–6/12) | Gán nhãn vi phạm trên cùng đoạn dài: xe trong vùng, xe đứng yên, loại xe (xe máy / ô tô), khoảng 200 cặp (xe, frame). Kiểm chứng các entry biển theo làn | Luật dừng / đỗ có ngoại lệ. Phân loại loại xe. Chạy Z0, Z1, kiểu MapDR; chạy lại I0–I4 với perception mới | Đủ nhãn để chấm; bảng so sánh bản đầu |
| 11 (7–13/12) | Gán làn trên một phần đoạn dài (nhãn kiểu CULane). Đo độ đồng thuận nhãn (20% gán hai lần) | Làn: khớp đường cong, so với lane detector có sẵn. Đọc từng ô của giàn biển. Đường coverage–accuracy | Đủ mọi bảng kết quả |
| 12 (14–20/12) | Viết phần dữ liệu và ontology của paper | Viết phần phương pháp và thí nghiệm; video demo cuối | Paper + slide |

Nếu thiếu thời gian, bỏ theo thứ tự sau (bỏ cái đầu tiên trước): đọc từng ô của giàn biển (P.127c), sai làn dành riêng (R.412), so với lane detector có sẵn. **Không bỏ:** tập đoạn dài có nhãn, bảng so sánh Z0 / Z1 / B0 / VERDICT, vi phạm của xe mình, dừng / đỗ của xe khác.

## 5. Phân công theo phần của hệ thống

| Phần | Người | Tài liệu |
| --- | --- | --- |
| Ontology QCVN, luật ASP (vùng và vi phạm), ngoại lệ | Nhân (luật), Nhựt (ghép pipeline) | [05_thiet_ke_ontology.md](../05_thiet_ke_ontology.md), [design/lane_signs_ontology_proposal.md](../design/lane_signs_ontology_proposal.md) |
| Nhãn: vùng, sự kiện, vi phạm, làn | Nhân | [03_du_lieu.md](../03_du_lieu.md), [reports/06_tool_gan_nhan.md](../reports/06_tool_gan_nhan.md) |
| Perception: biển, OCR, telemetry, nút giao | Nhựt | [reports/11_subset_for_test.md](../reports/11_subset_for_test.md) |
| Hình học: vùng trên mặt đường, làn, xe | Nhựt | [reports/11_subset_for_test.md](../reports/11_subset_for_test.md) mục 10 |
| VLM, validator, benchmark | Nhựt | [design/M1_dac_ta.md](../design/M1_dac_ta.md) |
| So sánh, ablation, paper | Cả hai | [design/research_positioning.md](../design/research_positioning.md) |

## 6. Rủi ro

| Rủi ro | Cách giảm |
| --- | --- |
| Gán nhãn đoạn dài không kịp | Bắt đầu với 20 đoạn; nhãn vùng và nhãn vi phạm gán trong một lượt xem |
| Hạn nộp sớm hơn 20/12 | Thứ tự bỏ việc ở mục 4 |
| Vi phạm thật hiếm trong video | Báo cáo cả `Compliant` và `Abstain`; chọn đoạn có xe đỗ trong vùng cấm (rất phổ biến) |
| Sai số vị trí làm kết luận sai | Từ chối khi xe gần ranh giới; báo cáo đường coverage–accuracy |
