# Latent hub: tổng hợp tài liệu và thiết kế v2

Ngày 29/11/2026. Các nguồn dưới đây đã được mở và đọc trong phiên làm việc này. Ký hiệu: **[S]** là nguồn viết như vậy; **[I]** là suy luận của nhóm.

## 1. Tài liệu nói gì

| Phát hiện | Nguồn |
| --- | --- |
| Loại connector ít quan trọng hơn số token và chất lượng đầu vào ("of much smaller importance") | MM1 [S] https://arxiv.org/abs/2403.09611 |
| Connector nặng cần rất nhiều dữ liệu: Q-Former của BLIP-2 có 188M tham số, pretrain trên 129M ảnh; bỏ stage 1 làm giảm mạnh | BLIP-2 [S] https://arxiv.org/html/2301.12597v3 |
| Resampler 105M thua projector tuyến tính (45,6 so với 52,6) vì mất tính cục bộ | Honeybee [S] https://arxiv.org/html/2312.06742v2 |
| TOKEN (lái xe): mỗi object một token, một MLP adapter cho mỗi loại token; stage 1 chỉ train adapter (lr 5e-4), rồi LoRA r = 64, lr 1e-4; pretrain căn chỉnh "không đáng kể" | TOKEN [S] https://arxiv.org/html/2407.00959v1 |
| OmniDrive: bản MLP thắng bản Q-Former; lr projector 4e-4, LLM 2e-5 | OmniDrive [S] https://arxiv.org/html/2405.01533v2 |
| LMDrive: Q-Former 4 query mỗi frame + MLP, thắng downsample, nhưng dùng trọng số BLIP-2 và 3M frame | LMDrive [S] https://arxiv.org/html/2312.07488 |
| Wayve: vector object → MLP → cross-attention vào latent học được; pretrain với LLM đóng băng trên 100k QA mô tả perception làm tăng điểm (7,48 → 8,39) | Driving with LLMs [S] https://arxiv.org/html/2310.01957 |
| Perceiver Resampler thắng MLP (70,7 so với 66,6); bỏ cổng tanh khởi tạo 0 làm train không ổn định | Flamingo [S] https://arxiv.org/html/2204.14198v2 |
| Qwen-VL: một lớp cross-attention với 256 query | Qwen-VL [S] https://arxiv.org/html/2308.12966 |
| Đưa perception dạng chữ rất tiết kiệm dữ liệu: khoảng 230 mẫu đã thắng UniAD train trên toàn bộ dữ liệu | Agent-Driver [S] https://arxiv.org/html/2311.10813v4 |
| Soft token hơn hẳn chữ với dữ liệu có cấu trúc, nhưng chỉ được chứng minh khi LLM đóng băng | GraphToken [S] https://arxiv.org/html/2402.05862 |
| Token sau projector có norm khoảng 40, token chữ khoảng 1; thêm LayerNorm sau projector để sửa | [S] https://arxiv.org/html/2512.08374v1 |
| LLM đôi khi không thêm gì so với một bộ phân loại nhỏ trên chính các đặc trưng đó (chuỗi thời gian) | [S] https://arxiv.org/abs/2406.16964 |

## 2. Thiết kế v2: encoder nhỏ + query pooler, giữ token MLP

Lý do (suy luận từ bảng trên) [I]:
- **Không dùng Q-Former cỡ BLIP-2:** dữ liệu quá ít để train.
- **Dùng encoder nhỏ:** vì các bộ perception cho ra **chuỗi** (nhiều crop, 9 frame liên tiếp, nhiều xe, nhiều ký tự OCR), một MLP trên vector trung bình làm mất cấu trúc này. Một encoder 2 lớp giữ được quan hệ giữa các phần tử mà vẫn đủ nhỏ.
- **Giữ token MLP "tóm tắt"** của bản v1, để v2 là tập cha của v1 và so được trực tiếp.

Cho **mỗi bộ perception**:
1. **Token phần tử:** mỗi phần tử một token, qua LN → Linear → GELU → Linear về d = 256, cộng embedding loại và vị trí/thời gian (học được).
   - Biển: tối đa 4 embedding crop (1.280 chiều) + 1 token hình học (15 số).
   - Nút giao: 9 token frame (18 thống kê + cờ gợi ý).
   - Giao thông hỗn hợp: mỗi xe một token (box, lớp, khoảng bị che), kèm mask.
   - OCR: mỗi ký tự một token (embedding ký tự + độ tin cậy).
2. **Encoder:** 2 lớp transformer encoder, d = 256, 4 head, FFN 512, dropout 0,1, pre-LN.
3. **Pooler:** K query học được, 1 lớp cross-attention (thiết kế của Qwen-VL, thu nhỏ). K = 2 cho biển, nút giao và OCR; 4 cho giao thông. Riêng biển cộng thêm token MLP tóm tắt.
4. **Đầu ra:** Linear(256 → 2560) → LayerNorm, scale về norm trung bình của hàng embedding của Qwen [S cho LN, I cho phần scale]; nhân với một cổng học được khởi tạo khoảng 0,1 (theo tinh thần cổng của Flamingo).
5. **Chèn:** mỗi bộ perception có token placeholder riêng, đặt ngay sau id của mục trong prompt. Hook ở lớp embedding biết dùng projector nào nhờ id của placeholder.

**Kích thước:** khoảng 1,5–3M tham số mỗi bộ, nhỏ hơn đầu MLP v1 (khoảng 2,6M cho mỗi K).

## 3. Cách train cho khoảng 300–2.000 mẫu

1. **Stage 0:** các bộ perception đóng băng; lưu sẵn đặc trưng.
2. **Stage 1 (căn chỉnh):** LLM và LoRA đóng băng, chỉ train hub. Dữ liệu là QA "mô tả đặc trưng" sinh tự động từ chính đầu ra perception, ví dụ "lớp biển là gì", "box ở frame đầu/cuối nằm đâu", "frame nào thấy mặt đường chạm mép". Chạy perception trên mọi clip có được (cả phần không có nhãn) để stage này không bị giới hạn bởi tập có nhãn. lr 3e-4, cosine, wd 0,01, 3–5 epoch.
3. **Stage 2 (nhiệm vụ):**
   - LoRA r = 16, lr 1e-4; hub lr 2e-4.
   - 3–8 epoch, dừng sớm theo val.
   - **Expert dropout** p = 0,25: thay token của cả một bộ perception bằng token "rỗng" học được.
   - Trộn lại 10–20% QA của stage 1.
   - Chạy ít nhất 3 seed.

## 4. Đối chứng bắt buộc để được nói "kênh latent có ích"

Cùng model, cùng dữ liệu, cùng seed:

1. Chỉ chữ (không có thông tin perception).
2. **Đầu ra perception viết thành chữ** (số làm tròn, top-k xác suất). Đây là đối chứng quan trọng nhất.
3. Chỉ latent.
4. Latent + chữ.
5. Token rỗng lúc test.
6. **Xáo đặc trưng** giữa các mục: kết quả phải tụt về mức "chỉ chữ".
7. Đổi chỗ token của hai mục trong cùng prompt: kiểm token có gắn đúng với id không.
8. Hub MLP so với hub encoder, cùng K: trả lời đúng câu hỏi của nhóm.
9. Bộ phân loại nhỏ trên đặc trưng, không có LLM.

**Điều kiện để claim:** (4) > (2) và (6) ≈ (1), có khoảng tin cậy (paired bootstrap).

## 5. Rủi ro

- LLM bỏ qua soft token và đi đường tắt qua chữ; đối chứng 6 và 7 phát hiện được.
- Overfit vì dữ liệu ít.
- Lệch norm làm LoRA không ổn định.
- Stage 1 có thể không giúp gì (TOKEN thấy vậy).
- Phương sai giữa các seed có thể lớn hơn hiệu ứng cần đo.
- Kênh chữ có thể đơn giản là thắng ở quy mô dữ liệu này. Nếu vậy, đó là một kết quả hợp lệ.
