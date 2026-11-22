<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 8). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="kiem-chung" class="section tab" hidden="">

## Kiểm chứng code và tiền đề

Mỗi phép kiểm tra so với một đáp án biết chính xác. Không qua thì không sang bước sau.

<div class="ok">

**Đã chạy ngày 22/11/2026** (script trong `scripts/checks/`):

- **K0.1, K0.2, K0.3, K11.2 (Qwen3.5 thu nhỏ, cùng code path):** sai lệch logits 0,0; position_ids giống hệt; sinh greedy giống hệt; gradient chỉ tới Z.
- **K1.1 (YOLO26-M, frame thật):** sai lệch logits ≤ 1,1e-5 trên 4 detection; khớp box chính xác.
- **K3.1 (PP-OCRv6 tiny, 3 crop 70 km/h thật):** tổng mỗi hàng = 1; giải mã greedy ra "70" cả 3 lần.
- **Từ điển PP-OCRv6 small:** chỉ có 22 / 66 nguyên âm tiếng Việt có dấu, nên chữ tiếng Việt phải dùng VietOCR.
- **PP-OCRv6 small det + rec (ONNX chính thức):** dải telemetry đọc đúng; P̃ gộp chính xác; giải mã tự do sinh chữ Hán trên crop nhỏ.
- **MAP theo ngữ pháp:** đúng 4/7 lần đọc (số 3/3, khung giờ 1/4). Cả 3 lần sai đều có biên \< 2 nats, lần đúng thấp nhất có biên 2,03.
- **VietOCR K3.3:** qua 6/6 dòng; đọc khung giờ kém hơn v6.
- **VLM đọc biển phụ** (Kaggle): khung giờ 4/4 dòng đúng khi chỉ có ảnh; có chuỗi OCR sai trong prompt thì chép sai ở crop không đọc được. Từ đó: VLM là bộ đọc chính, không nhận chuỗi OCR.
- **OCR làm bản nháp, VLM xác minh** (Kaggle CPU): đầu ra giống hệt VLM tự đọc 7/7, kể cả bản nháp sai ("60" cho biển 70 không bị chép); bản nháp đúng giảm lượt gọi model 26 → 1.
- **K3.2 forward CTC:** khớp brute-force với sai lệch 2,2e-16 (sau khi sửa lỗi chuỗi rỗng do chính phép kiểm này phát hiện).

</div>

### 8.1 Kiểm tra đúng-sai theo module

<div class="tbl">

| \# | Module | Kiểm tra | Ngưỡng |
|----|----|----|----|
| K0.1 | Qwen chèn | Thay Z = embedding của một token chữ w; logits bằng prompt có w | Sai lệch tối đa \< 1e-3 (bf16) |
| K0.2 | Qwen chèn | Đường `inputs_embeds` (huấn luyện) và đường hook (sinh) cho cùng logits | \< 1e-3 |
| K0.3 | Qwen chèn | Có ảnh + placeholder: phần ảnh và `position_ids` không đổi so với không có hook | Bằng nhau |
| K0.4 | Qwen sinh | Không bao giờ sinh token placeholder | 0 / 1.000 |
| K1.1 | P1 tap | `cv3[l][-1](h)` bằng logits của detection | \< 1e-4 (fp32) |
| K1.2 | P1 | Tất định (chạy hai lần) | Giống hệt |
| K1.3 | P1 | Đường suy luận hiện tại (ultralytics 8.3.183, `end2end=False` + NMS) cho lại mAP của E1 trên tập test E1 | Chênh \< 0,01 mAP50:95 |
| K2.1 | P2 | Số ô, thứ tự trên ô tổng hợp + 3 clip thật | 100% |
| K3.1 | P3 | P̃ là phép gộp chính xác của P: tổng hàng bằng 1, 10 cột chữ số chép nguyên (**đã qua**) | \< 1e-4 (float32); 0 |
| K3.2 | P3 | Forward CTC so với brute-force trên P ngẫu nhiên nhỏ (T ≤ 6, 200 trường hợp). **Đã qua: 2,2e-16.** Lần chạy đầu đã bắt được một lỗi với chuỗi rỗng (mảng dịch hai bước bị broadcast); lỗi không ảnh hưởng MAP ngữ pháp vì G không có chuỗi rỗng | \< 1e-9 |
| K3.3 | P3 | VietOCR: argmax của `fc(trạng thái ẩn decoder)` = chuỗi đã giải mã (**đã qua** 6/6) | 100% |
| K3.5 | P3 | Định tuyến R2 / R3 theo khối lượng chữ cái trong P̃, trên các dòng có nhãn | Đúng |
| K3.4 | Hub | Hai chuỗi CTC "70" và "07": vector gộp trung bình giống nhau, token của encoder khác nhau (minh họa 5.1) | Đúng |
| K5.1 | P5 | Chiếu ngược rồi chiếu xuôi | \< 1e-6 |
| K5.2 | P5 | Stage bằng script cũ trên 24 clip (với thang đo cũ) | Bằng nhau |
| K6.1 | P6 | Cảnh tổng hợp có làn biết trước: số làn, ranh giới | Đúng; sai số ranh giới \< 0,1 m khi không nhiễu |
| K7.1 | P7 | Cảnh tổng hợp: kiểu đặt, hướng, s_r⁰ | Đúng |
| K8.1 | P8 | Cảnh tổng hợp có chỗ mở biết trước | Phát hiện đủ, s sai \< 1 m |
| K9.1 | P9 | Mô phỏng Mệnh đề 5 (quỹ đạo camera và xe biết trước, có che) | 0 lần đổi ID; thời gian đứng yên đúng |
| K9.2 | P9 | Chế độ "ảnh + chỉ chuyển động" so với ByteTrack của ultralytics trên cùng detection | Cùng ID |
| K9.3 | P9 | Ghép người lái trên box dựng tay | Đúng mọi trường hợp |
| K10.1 | ASP | Kịch bản fact cho từng vi phạm (6.3); kiểm tra đột biến | Đúng; mọi đột biến bị bắt |
| K11.1 | Hub | Hoán vị thực thể → hàng Z hoán vị theo; placeholder nhận đúng hàng | Đúng |
| K11.2 | Hub | Gradient: S0 chỉ hub; S1 chỉ B, g; S2 chỉ LoRA, B | Đúng |
| K11.3 | Huấn luyện | Overfit 32 episode | ≈ 100% |
| K11.4 | Dữ liệu | Cặp counterfactual: phần chữ giống hệt, nhãn đúng nhãn gốc; không rò rỉ giữa fold | Đúng |
| K11.5 | Đầu cuối | Bật / tắt hub: mọi fact D / H giống hệt | Giống hệt |
| K12.1 | Eval | Dự đoán hoàn hảo = 100%; ngẫu nhiên = kỳ vọng; luật top-1 = số tính tay | Đúng |
| K12.2 | Đầu cuối | Golden test: 1 clip, đầu ra đóng băng; mọi thay đổi code phải giữ nguyên hoặc cập nhật có lý do | Bằng nhau |

</div>

### 8.2 Kiểm tra tiền đề (quyết định có làm tiếp không)

<div class="tbl">

| \# | Tiền đề | Cách kiểm | Nếu không qua |
|----|----|----|----|
| C1 | Có thông tin để truyền: I(Y; h \| y) \> 0 với fact loại I | Logistic trên (y, geo) so với (h, y, geo), chia fold theo clip; đối chứng mã biển phải ≈ 0 | Không fact nào qua thì dừng nhánh latent, báo kết quả âm |
| C2a | Hub không mất thông tin | CE_k(hub) ≤ CE_k(probe) + δ_k (Mệnh đề 3) | Sửa encoder (k_τ, d_h, loss) trước khi qua S1 |
| C2b | Cầu nối không mất thông tin | Bài mô tả qua VLM ≈ probe; xáo trộn Z thì rơi về mức ngẫu nhiên | Sửa B, ρ, g |
| C3 | VLM dùng latent | Evidence sensitivity; chỉ số ngược thấp | Tăng counterfactual; kiểm lazy |
| C4 | Tracker giữ ID | Tỉ lệ ghép lại đúng sau che khuất trên xe đứng yên (nhãn C) | Thêm biển số (P9) |
| C5 | Thang đo từ depth đủ tốt | Sai số quỹ đạo so với GPS ≤ bản dùng tốc độ overlay + 1 m | Dùng telemetry khi có; ghi rõ giới hạn |

</div>

</div>
