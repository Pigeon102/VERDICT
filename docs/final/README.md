# VERDICT: bộ tài liệu final

Cập nhật 23/11/2026. Thư mục này là **bản tổng hợp chính thức** của dự án. Khi tài liệu khác trong repo nói khác, tài liệu ở đây đúng.

## Đọc theo thứ tự

| # | File | Nội dung |
| --- | --- | --- |
| 1 | [01_proposal.md](01_proposal.md) | Proposal hiện hành: bài toán, 10 vấn đề nghiên cứu (V1–V10), câu hỏi nghiên cứu, đóng góp, pipeline, đánh giá, kết quả tới nay, phạm vi |
| 2 | [02_luong_he_thong.md](02_luong_he_thong.md) | Luồng hệ thống đã chốt: đầu ra, hợp đồng fact cho ASP, phân loại fact D / H / I, 10 module perception, 7 câu hỏi cho VLM, gán ô biển ↔ làn |
| 3 | [03_tong_the/](03_tong_the/) | Bản đầy đủ nhất, 13 phần (bên dưới) |
| 4 | [04_du_lieu_can_gan.md](04_du_lieu_can_gan.md) | Dữ liệu còn thiếu và kế hoạch gán nhãn một lần (4 lượt); đánh giá bộ `data/streetview_subset` |
| 5 | [05_ke_hoach.md](05_ke_hoach.md) | Kế hoạch chung theo tuần (bản 22/11). Thứ tự việc theo giai đoạn nằm ở phần 11 của bộ tổng thể |

## Bộ tổng thể ([03_tong_the/](03_tong_the/))

Nguồn là [VERDICT_tong_the.html](VERDICT_tong_the.html) (mở bằng trình duyệt, có tab và checklist). Các file markdown được sinh tự động từ đó bằng `python scripts/docs_final_tabs.py`.

| Phần | File | Nội dung |
| --- | --- | --- |
| 1 | [01_tong-quan.md](03_tong_the/01_tong-quan.md) | Câu chuyện của bài, đóng góp C1–C4, phạm vi, hiện trạng |
| 2 | [02_ly-thuyet.md](03_tong_the/02_ly-thuyet.md) | Định nghĩa hình thức; kết luận ba giá trị; Mệnh đề 1–6; metric |
| 3 | [03_kien-truc.md](03_tong_the/03_kien-truc.md) | Quyết định đã chốt, luồng tổng, hợp đồng fact, hệ quy chiếu, kho thực thể |
| 4 | [04_perception.md](03_tong_the/04_perception.md) | P1–P10: kiến trúc từng model (kích thước đã kiểm), đầu vào / đầu ra, cách xây phần còn thiếu; OCR đã chốt |
| 5 | [05_latent-hub.md](03_tong_the/05_latent-hub.md) | Latent hub: điểm lấy tensor (đã kiểm chứng), encoder theo thực thể, mixer, decoder chứng nhận thông tin, cầu nối, chèn vào Qwen3.5 |
| 6 | [06_vlm-asp.md](03_tong_the/06_vlm-asp.md) | 7 câu hỏi cho VLM, phác thảo `asp/verdict.lp` |
| 7 | [07_code.md](03_tong_the/07_code.md) | Thứ tự stage, cây thư mục, hợp đồng file |
| 8 | [08_kiem-chung.md](03_tong_the/08_kiem-chung.md) | Kiểm tra đúng-sai theo module, kiểm tra tiền đề C1–C5, kết quả đã chạy |
| 9 | [09_thi-nghiem.md](03_tong_the/09_thi-nghiem.md) | So sánh phương pháp, ablation A0–A19, đăng ký trước |
| 10 | [10_du-lieu.md](03_tong_the/10_du-lieu.md) | Tài sản đang có, nhãn cần, quy trình gán |
| 11 | [11_ke-hoach.md](03_tong_the/11_ke-hoach.md) | 9 giai đoạn, checklist |
| 12 | [12_paper.md](03_tong_the/12_paper.md) | Outline paper |
| 13 | [13_rui-ro.md](03_tong_the/13_rui-ro.md) | Đối chiếu yêu cầu, quyết định đã chốt, rủi ro, câu hỏi mở |

## Kiểm chứng đã chạy

Các script trong [`scripts/checks/`](../../scripts/checks/) đều chạy lại được:

| Script | Kiểm gì | Kết quả |
| --- | --- | --- |
| `k1_yolo_anchor_tap.py` | Vector 256 chiều tại anchor của YOLO26-M tái tạo đúng logits | Qua, sai lệch ≤ 1,1e-5 |
| `k0_qwen_inject.py` | Chèn token latent vào Qwen3.5 (bản thu nhỏ, cùng code path), cả hai đường chèn | Qua, sai lệch 0,0; sinh greedy giống hệt |
| `ppv6_ctc_check.py`, `ppv6_det_rec_check.py` | Đầu ra CTC của PP-OCRv6; P̃ là phép gộp chính xác; phát hiện chữ trên dải telemetry | Qua |
| `ppv6_constrained_check.py`, `ppv6_grammar_ctc_check.py` | Giải mã giới hạn bảng ký tự; giải mã MAP theo ngữ pháp | 4/7 lần đọc đúng; mọi lần sai có biên tin cậy thấp |
| `k32_ctc_forward_bruteforce.py` | Thuật toán forward CTC so với brute-force | Qua, sai lệch 2,2e-16 |
| `vietocr_check.py` | Trạng thái ẩn VietOCR tái tạo token | Qua 6/6 |

Thử VLM đọc biển phụ trên Kaggle (`verdict-vlm-read-supp`): đúng 4/4 dòng khung giờ khi chỉ có ảnh; chép chuỗi OCR sai nếu đưa chuỗi đó vào prompt. Bài thử "OCR làm bản nháp, VLM xác minh" (Kaggle CPU): đầu ra giống hệt VLM tự đọc 7/7, kể cả khi bản nháp sai; bản nháp đúng giảm lượt gọi model từ 26 xuống 1. Chi tiết ở phần 4, mục 3.1b.

## Tài liệu cũ

Các file sau giữ lại làm lịch sử. Chỗ nào khác với thư mục này thì theo thư mục này:
- `docs/VERDICT_ke_hoach_M1.md`, `docs/VERDICT_roadmap_nguoi_B.md`, `docs/VERDICT_architecture_M1.md` (bản tháng 9, còn chia M1 / M2);
- `docs/research/02_latent_evidence_plan.md`, `docs/research/03_perception_review_and_vehicles.md` (bản nháp trước khi gộp);
- `proposal.md` ở thư mục gốc (proposal bản 1).

`docs/design/M1_dac_ta.md` vẫn là đặc tả chi tiết cho phần vùng hiệu lực.
