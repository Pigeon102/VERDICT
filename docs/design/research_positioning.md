# Định vị nghiên cứu: novelty, contribution và các phép so sánh cần có

Nhựt, 09/11/2026. Tài liệu này trả lời: bài cần chứng minh điều gì, so với ai, bằng thí nghiệm nào, và phần nào đã có số. Bản tổng hợp hiện hành: [final/01_proposal.md](../final/01_proposal.md).

## 1. Khoảng trống

| Công trình | Làm gì | Thiếu gì so với VERDICT |
| --- | --- | --- |
| MapDR, "Driving by the Rules" (CVPR 2025) | Trích luật từ biển và gán luật với làn trên bản đồ HD; hơn 10.000 clip ở Trung Quốc; baseline modular (VLE-MEE) và end-to-end (RuleVLM) | Không xác định luật hiệu lực tới đâu dọc đường (điểm kết thúc theo nút giao, ngõ hẻm, biển hết); không có suy luận luật để kiểm chứng câu trả lời; chủ yếu là ô tô |
| Benchmark VLM chi tiết cho lái xe (arXiv 2503.21505) | Có câu hỏi "biển áp dụng cho làn nào", tốc độ theo làn | Hỏi trên từng ảnh; không có vùng theo thời gian; không có giao thông hỗn hợp |
| DashCop / RideSafe-400 (WACV 2025) | Phát hiện vi phạm xe hai bánh từ dashcam: không đội mũ, chở ba | Không liên quan biển báo và vùng hiệu lực |
| Các bộ dữ liệu giao thông Việt Nam (CCTV Đà Nẵng, đếm xe ở nút giao) | Phát hiện, đếm xe máy | Camera cố định; không có luật, không có vùng |

**Khoảng trống:** chưa có công trình nào xác định **vùng hiệu lực của biển theo luật** (bắt đầu, kết thúc, làn, loại xe) từ **video dashcam đơn**, có **kiểm chứng bằng luật**, trong **giao thông hỗn hợp nhiều xe máy**.

## 2. Contribution đề xuất (mỗi cái có thí nghiệm chứng minh)

| # | Contribution | Chứng minh bằng | Trạng thái |
| --- | --- | --- | --- |
| C1 | Bài toán mới: vùng hiệu lực theo luật (bắt đầu, kết thúc, làn, loại xe) từ video dashcam, với ontology QCVN 41:2024 và các trường hợp đặc biệt (ngõ hẻm không kết thúc vùng, Điều 26.9; biển cấm đi vào không có vùng, Điều 26.3) | Định nghĩa + bộ dữ liệu + metric (đặc tả M1) | Đã có ontology 53 biển + 7 biển phụ, đặc tả, metric |
| C2 | Phương pháp neuro-symbolic: perception tạo bằng chứng có ID, VLM chỉ điền biểu mẫu, ASP quyết định luật và từ chối khi sai luật | So với VLM end-to-end, luật heuristic, kiểu MapDR (mục 3) | Có kết quả đầu (E6), cần dữ liệu dài |
| C3 | Perception có ý nghĩa: mỗi thành phần cải thiện một dữ kiện cụ thể | Ablation từng thành phần (mục 4) | Có 3 bằng chứng: OCR số tốc độ, gộp track, biển nhỏ |
| C4 | Kết luận tuân thủ trong giao thông hỗn hợp: luật theo loại xe và theo làn; xe mình và xe khác (đặc biệt xe máy) trong vùng, đứng yên trong vùng cấm | Thí nghiệm vi phạm (mục 5) | Có hạ tầng (BEV, làn, xe trong vùng), chưa có nhãn |
| C5 | Bộ dữ liệu dashcam Việt Nam có nhãn vùng hiệu lực và nhãn xe máy trong vùng | Thống kê + đồng thuận gán nhãn | 315 video đang gán, 24 clip subset |

## 3. So với phương pháp khác (C2)

Cùng tập kiểm tra, cùng metric (đúng mã biển, đúng trạng thái kết thúc, sai số điểm kết thúc, IoU vùng, tỉ lệ kết thúc nhầm):

| Phương pháp đối chứng | Mô tả | Đã chạy? |
| --- | --- | --- |
| Z0: vùng = các frame thấy biển | Heuristic yếu nhất | Chưa (có trong đặc tả) |
| Z1: biển → nút giao kế tiếp | Heuristic "luật thường"; không phân biệt ngõ hẻm, không biết biển hết, không biết biển cấm đi vào | Chưa |
| VLM end-to-end (I0) | Mô hình nhìn video, trả lời trực tiếp | Đã chạy (Qwen3.5-4B): 1/30 vùng đúng |
| Kiểu MapDR (modular) | Trích luật từ biển + gán làn, không suy luận vùng theo thời gian | Chưa: dựng lại theo mô tả bài báo |
| B0: detector + luật, không VLM | Mốc kiểm tra VLM có cần không | Đã chạy: 27/30 với perception mới |
| VERDICT đầy đủ | Perception + VLM + validator + ASP | Đã chạy bản đầu (I4): 20/30 với perception cũ |

Điều kiện để kết luận "tốt hơn": có tập kiểm tra từ **video dài** (để thấy điểm kết thúc) với nhãn đã được người xác nhận. Tập 24 clip RoadBuddy hiện quá ngắn: chỉ 1/42 vùng kết thúc trong clip.

## 4. Perception có ý nghĩa (C3): ablation

| Thành phần bỏ đi | Dữ kiện bị ảnh hưởng | Kết quả đã có |
| --- | --- | --- |
| OCR số trên ảnh cắt (dùng số đoán từ lớp detector) | Tốc độ P.127 | Đúng 0/8 thay vì 6/8 |
| Gộp track biển trùng | Kết thúc nhầm | 4 kết thúc nhầm thay vì 0 |
| Cấu hình biển nhỏ (chạy mỗi 3 frame, ngưỡng 0,25) | Tìm biển | 22/30 thay vì 27/30 |
| Bằng chứng có ID đưa vào VLM (VLM chỉ thấy frame) | Mọi dữ kiện | 1/30 vùng đúng thay vì 20/30 |
| Bộ tìm nút giao / ngõ hẻm | Điểm kết thúc | Chưa chạy (cần nhãn sự kiện và video dài) |
| Phân làn | Biển theo làn (P.127b/c, R.412) | Chưa chạy |
| Telemetry dashcam (dùng tốc độ hằng số) | Quãng đường, điểm bắt đầu vùng | Sai số quãng đường 8% với telemetry; chưa đo bản hằng số |

## 5. Giao thông hỗn hợp, xe máy (C4)

Những gì đặc thù Việt Nam mà các công trình trên không có:
1. **Luật theo loại xe:** làn dành cho xe máy (R.412d), cấm xe máy (P.104), tốc độ theo loại xe trên từng làn (P.127c), gộp làn theo phương tiện (R.415a). Cần phân loại xe máy / ô tô / tải / buýt cho từng xe theo dõi được.
2. **Xe máy trong vùng cấm dừng đỗ:** xe máy dừng sát lề rất phổ biến; hệ thống đã định vị xe trên mặt đường và nhận ra xe đứng yên (video demo). Cần đánh giá riêng cho xe máy vì xe máy nhỏ, đông, che nhau.
3. **Biển bị xe máy che:** đo tỉ lệ biển bị che và tác động lên recall; tracker phải nối lại track bị đứt.
4. **Ngõ hẻm dày đặc:** Điều 26.9 (ngõ hẻm không kết thúc vùng) gặp rất thường xuyên ở Việt Nam. Heuristic Z1 sẽ kết thúc vùng sai ở mỗi con hẻm; đây là chỗ phương pháp có luật tạo khác biệt rõ.

Thí nghiệm vi phạm đề xuất (làm cùng lúc với phần vùng hiệu lực, trên cùng đoạn video):

| Thí nghiệm | Nhãn cần | Metric |
| --- | --- | --- |
| Xe trong vùng (xe máy và ô tô tách riêng) | ~200 cặp (xe, frame): có trong vùng không, làn nào | Precision / recall theo loại xe |
| Xe đứng yên trong vùng cấm | ~100 đoạn xe dừng | F1 phát hiện dừng, thời gian dừng |
| Luật theo loại xe / làn | Các đoạn có R.412 / P.127c / R.415a | Đúng quy định áp dụng cho từng xe |
| Ngõ hẻm và điểm kết thúc | Nhãn sự kiện nút giao / ngõ hẻm trên video dài | Kết thúc nhầm của Z1 so với VERDICT |

## 6. Việc cần làm, theo thứ tự ưu tiên

1. Tập kiểm tra từ video YouTube dài, có nhãn người xác nhận: điểm bắt đầu, điểm kết thúc, sự kiện nút giao / ngõ hẻm. Không có tập này thì không so sánh được C2.
2. Chạy Z0, Z1 và một bản dựng lại kiểu MapDR trên cùng tập.
3. Hoàn thiện perception cho làn và biển ghép (đang làm), phân loại loại xe cho xe đã theo dõi.
4. Gán nhãn và chạy các thí nghiệm vi phạm, tách xe máy và ô tô.

Nguồn: [MapDR, CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Chang_Driving_by_the_Rules_A_Benchmark_for_Integrating_Traffic_Sign_CVPR_2025_paper.html); [arXiv 2503.21505](https://arxiv.org/pdf/2503.21505); [DashCop, WACV 2025](https://arxiv.org/html/2503.00428v1).
