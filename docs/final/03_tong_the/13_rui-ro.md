<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 13). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="rui-ro" class="section tab" hidden="">

## Rủi ro, quyết định đã chốt, câu hỏi mở

### Đối chiếu với yêu cầu của bạn

<div class="tbl">

| Bạn yêu cầu | Ở đâu | Trạng thái |
|----|----|----|
| Gộp M1 và M2, không tách giai đoạn | Tab 1, 3; `docs/final/01_proposal.md`, `docs/final/05_ke_hoach.md` | <span class="pill p-have">đúng</span> |
| Bỏ Paper 2, chỉ làm Paper 1 | Không có phần speculative decoding | <span class="pill p-have">đúng</span> |
| Đo tốc độ ra future work; framework + dataset + baseline latent | Tab 1 | <span class="pill p-have">đúng</span> |
| Biển theo làn, kể cả đặt bên đường; tự biết làn nào áp luật nào | Tab 2 (2.3, Mệnh đề 6), P2, Q1 | <span class="pill p-have">đúng</span> |
| Detect xe, giữ ID qua che khuất; biển số không bắt buộc (detector huấn luyện trên dữ liệu có sẵn, OCR đọc) | P9, Mệnh đề 5, C4 | <span class="pill p-have">đúng</span> |
| Giao thông hỗn hợp | P9 (ghép người lái, lớp ontology), P.127c, R.412, ablation tách xe máy | <span class="pill p-have">đúng</span> |
| OCR lai: phát hiện PP-OCRv6 small, nhận dạng VietOCR; chữ biển phụ có thể để VLM đọc | P3 (VLM là bộ đọc chính cho biển phụ, OCR kiểm đồng thuận) | <span class="pill p-have">đã chốt 22/11</span> Phát hiện: v6 small. Chữ số: v6 rec + giải mã MAP theo ngữ pháp. Chữ tiếng Việt: VietOCR. Đã kiểm trên dữ liệu thật (P3). |
| Latent hub: kiểm từng model, cách đưa token qua; MLP không đủ thì dùng encoder | Tab 5 (tap đã chạy kiểm; encoder theo thực thể + MLP cầu nối theo khuôn PatchMerger của Qwen; A17, A18) | <span class="pill p-have">đúng</span> |
| Lý thuyết vững trước khi chạy; checklist kiểm chứng | Tab 2, 8 | <span class="pill p-have">đúng</span> |
| Ablation: không perception, không latent, ... | Tab 9: A0–A18 + Probe | <span class="pill p-have">đúng</span> |
| Plan cho thành phần chưa có: làm gì, dùng của ai, kiến trúc | Tab 4 (P2, P7, P8, P10, P9), tab 11 | <span class="pill p-have">đúng</span> |
| Dữ liệu: có gì, thiếu gì | Tab 10 | <span class="pill p-have">đúng</span> |
| Không ước lượng ngày | Tab 11 | <span class="pill p-have">đúng</span> |

</div>

### Đã chốt (22/11/2026)

- Phạm vi: vùng hiệu lực + quy định theo làn / loại xe + 4 loại vi phạm; tốc độ là future work.
- Gán ô ↔ làn theo Mệnh đề 6, các trường hợp còn lại giao cho VLM (Q1).
- VLM chỉ trả lời Q1–Q7; ASP giữ quyền kết luận.
- Perception P1–P10; P2, P7, P8, P10 xây mới.
- OCR: PP-OCRv6 small det; số qua v6 rec + MAP ngữ pháp với từ chối theo biên; chữ tiếng Việt qua VietOCR.
- Biển số không bắt buộc.
- Không chia M1 / M2.

### Rủi ro

<div class="tbl">

| Rủi ro | Phát hiện ở | Xử lý |
|----|----|----|
| Thiếu nhãn (A, C, F) chặn mọi kết luận chính | Ngay bây giờ | Ưu tiên gán nhãn trên một bộ đoạn chung; bắt đầu với 20 đoạn |
| C1 không qua (latent không có thông tin để truyền) | Giai đoạn 6 | Dừng nhánh latent; paper giữ C1, C2, C4 và báo kết quả âm cho C3 |
| Thang đo từ depth kém hơn tốc độ overlay | C5 | Dùng telemetry khi có; báo giới hạn |
| Detector COCO yếu với xe máy dày | Giai đoạn 3 | Fine-tune với nhãn B + CCTV Đà Nẵng |
| Ít giàn biển theo làn trong dữ liệu | Khi chọn đoạn | Chủ động tìm đoạn có giàn; dùng ô tổng hợp cho P2, nhưng chỉ kết luận trên dữ liệu thật |
| Chèn embedding sai hoặc tràn bộ nhớ trên T4 | P0 | Kiểm tra K0.x; dùng 3090; giảm độ dài |
| Nhãn do mô hình đề xuất còn sai | Luôn | Người xác nhận; đo độ đồng thuận |

</div>

### Câu hỏi mở

- Chỗ lưu và quyền truy cập 315 video.
- Có server RTX 3090 không, hay chỉ Kaggle T4.
- Định nghĩa ngõ hẻm và ngưỡng (P8), định nghĩa dừng / đỗ, ngoại lệ: Nhân tra văn bản.
- Giữ hay bỏ P.101 / P.102 trong phạm vi vùng: hiện chấm như ràng buộc tại điểm đi vào.
- Hạn nộp thật của môn và hội nghị / tạp chí mục tiêu.

### Nguồn chính

- [MapDR, CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Chang_Driving_by_the_Rules_A_Benchmark_for_Integrating_Traffic_Sign_CVPR_2025_paper.html)
- [arXiv 2503.21505](https://arxiv.org/pdf/2503.21505)
- [DashCop, WACV 2025](https://arxiv.org/html/2503.00428v1)
- [PP-OCRv6](https://huggingface.co/blog/PaddlePaddle/pp-ocrv6)
- [MoGe-2](https://huggingface.co/Ruicheng/moge-2-vitl-normal)
- [Mask2Former Mapillary](https://huggingface.co/facebook/mask2former-swin-large-mapillary-vistas-semantic)
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)
- [VietOCR](https://github.com/pbcquoc/vietocr)
- [BoT-SORT](https://arxiv.org/pdf/2206.14651)
- [CCTV Đà Nẵng](https://www.techscience.com/cmc/v88n1/67301)

Tài liệu trong repo: docs/final/02_luong_he_thong.md · docs/research/02_latent_evidence_plan.md · docs/research/03_perception_review_and_vehicles.md · docs/final/01_proposal.md

</div>
