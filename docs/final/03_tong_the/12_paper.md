<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 12). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="paper" class="section tab" hidden="">

## Outline paper

Tên làm việc: *VERDICT: Regulatory Zones in Mixed Traffic from Dashcam Video via a Latent Evidence Hub*.

<div class="tbl">

| Mục | Nội dung | Bằng chứng |
|----|----|----|
| 1\. Introduction | Ví dụ: biển P.130 trước một ngõ hẻm và một nút giao; một giàn P.127c đặt bên đường; xe máy đỗ bị xe khác che. Ba thách thức: luật quyết định vùng, làn / loại xe, giao thông hỗn hợp. Đóng góp C1–C4 | Hình 1 (khung hình có vùng, làn, xe) |
| 2\. Related work | TSR; luật và làn (MapDR); VLM cho lái xe và benchmark; đưa perception vào LLM (chữ, token, Q-Former; MapDR RuleVLM, TOKEN, G-Retriever); logic luật giao thông; theo dõi trong giao thông hỗn hợp, xe hai bánh (DashCop) | Bảng so sánh tính năng |
| 3\. Problem formulation | Mục 2.1–2.4: vùng, Term, censoring, biển đi vào, quy định theo làn, K3 và từ chối; Mệnh đề 1, 6 | — |
| 4\. Ontology và dataset | Ontology QCVN; quy trình gán nhãn; thống kê; độ đồng thuận | Bảng thống kê |
| 5\. Method | 5.1 Perception và hệ quy chiếu (P1–P10); 5.2 phân loại fact D / H / I; 5.3 Latent Evidence Hub (tap, encoder, neo đường, mixer, chứng nhận thông tin, cầu nối, chèn); 5.4 huấn luyện S0–S2, counterfactual; 5.5 validator + ASP | Hình 2 (kiến trúc), Hình 3 (hub) |
| 6\. Experiments | 6.1 thiết lập, metric; 6.2 vùng so với Z0, Z1, MapDR-style, I0, B0; 6.3 latent (Tu, H, L, Probe) trên Q1–Q7; 6.4 ablation A0–A16; 6.5 vi phạm, tách xe máy / ô tô; 6.6 tracker; 6.7 coverage–risk | Bảng chính; bảng ablation; đường coverage–risk |
| 7\. Analysis | Chứng nhận thông tin (CE hub so với probe); evidence sensitivity; lỗi điển hình; VLM tin chữ hơn ảnh (E6) | Hình phân tích |
| 8\. Limitations | Depth một ảnh; không có tốc độ; tập nhỏ; quy ước bố trí biển | — |
| 9\. Conclusion | — | — |

</div>

</div>
