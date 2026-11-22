<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 9). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="thi-nghiem" class="section tab" hidden="">

## Thí nghiệm và ablation

Mọi thí nghiệm dùng cùng tập kiểm tra và cùng metric, chia fold theo clip, có kiểm định ghép cặp (McNemar cho đúng / sai, bootstrap 95% cho số liên tục). Các nhánh chính chạy 3 seed. Mọi cấu hình được đăng ký trước khi chạy.

### 9.1 X-Z: vùng hiệu lực (so với phương pháp khác)

<div class="tbl">

| Phương pháp | Mô tả | Trả lời câu hỏi |
|----|----|----|
| Z0 | Vùng = các frame thấy biển | Heuristic yếu nhất |
| Z1 | Biển → chỗ mở kế tiếp (không phân biệt ngõ hẻm, không biết biển hết, không biết biển đi vào) | Giá trị của luật QCVN |
| MapDR-style | Trích luật + gán làn, không suy luận vùng theo thời gian (dựng lại theo bài báo) | So với công trình gần nhất |
| I0 | VLM end-to-end trên frame | Có cần perception không |
| B0 | Perception + luật, fact loại I lấy mặc định / từ chối | Có cần VLM không |
| VERDICT-text | Pipeline đầy đủ, VLM nhận chữ (Tu) | Baseline chính |
| VERDICT-latent | Pipeline đầy đủ, VLM nhận chữ + latent (H) | Method đề xuất |

</div>

### 9.2 Ablation (mỗi dòng trả lời một câu hỏi)

<div class="tbl">

| \# | Bỏ / thay | Câu hỏi | Đo trên |
|----|----|----|----|
| A0 | Không perception: VLM nhìn frame thô (I0) | Perception có ý nghĩa không | Vùng, Q1–Q7, vi phạm |
| A1 | Không VLM: luật mặc định cho fact loại I (B0) | VLM có ý nghĩa không | Như trên |
| A2 | **Không latent: chỉ chữ (Tu)** | Latent có ý nghĩa không | Q1–Q7, vùng, vi phạm |
| A3 | Chỉ latent, không chữ ký hiệu (L) | Latent một mình có đủ không | Q1–Q7 |
| A4 | Không ASP: VLM xuất thẳng vùng và kết luận | Kiểm chứng bằng luật có ý nghĩa không | Vùng, vi phạm, kết luận sai |
| A5 | Không validator | Validator chặn được gì | Số câu trả lời sai lọt qua |
| A6 | Không từ chối (ép hai giá trị) | Từ chối giảm kết luận sai bao nhiêu | Coverage–risk |
| A7 | Hub dùng tọa độ ảnh thay hệ đường | Neo hệ đường có ý nghĩa không | Q1, Q4, Q6 |
| A8 | Bỏ S0 (không loss tái tạo) | Chứng nhận thông tin có giúp không | C2, Q1–Q7 |
| A9 | Không hub: adapter riêng từng họ nối thẳng vào VLM | Không gian chung có ý nghĩa không | Q1–Q7 |
| A10 | Không mixer | Trao đổi giữa các họ có ý nghĩa không | Q1, Q4, Q5 |
| A11 | Không counterfactual | Có chống lazy VLM không | Evidence sensitivity, Q1–Q7 |
| A12 | Bỏ từng họ khỏi hub: sign / panel / digits / text / road / geom / lane / vehicle / event | Mỗi họ đóng góp gì | Q1–Q7 |
| A13 | Tracker: ảnh thay vì W; không ReID; ByteTrack / BoT-SORT / Deep OC-SORT | Theo dõi hệ thế giới có ý nghĩa không | HOTA, IDF1, ghép lại sau che khuất, thời gian đứng yên, vi phạm dừng / đỗ |
| A14 | Gán ô ↔ làn: chỉ luật / luật + VLM / chỉ VLM | Phân vai D / I đúng chưa | Đúng π, vi phạm P.127c |
| A15 | Trục s: tốc độ hằng số / VO + depth / telemetry (khi có) | Thang đo ảnh hưởng vùng thế nào | Sai số điểm bắt đầu / kết thúc, Zone IoU |
| A16 | Perception từng phần: số từ lớp detector thay OCR; không P7 (frame cuối track); không P8 (không sự kiện); P2 tắt | Từng thành phần perception sửa fact nào | Fact tương ứng + đầu ra |
| A17 | Encoder theo thực thể → MLP trên vector đã gộp trung bình | Encoder có cần không (5.1) | C2a, Q1–Q7 |
| A18 | Cầu nối MLP → cầu nối encoder 2 tầng | MLP cầu nối có đủ không | C2b, Q1–Q7 |
| A19 | Đọc biển phụ: VLM chỉ ảnh / VLM + chuỗi OCR / chỉ OCR / đồng thuận hai nguồn | Cách đọc nào đúng nhất, có bị chép chữ không | Độ đúng cả chuỗi, coverage–risk, tỉ lệ chép chuỗi OCR sai |
| Probe | Head chuyên dụng huấn luyện cho từng fact loại I trên (h, y, geo) | Mốc tham chiếu; VLM có lợi thế gì | Q1–Q7 |

</div>

### 9.3 X-P: thành phần perception

- **OCR:** greedy v6 / MAP ngữ pháp v6 / VietOCR / v4 / ứng viên v6 tiếng Việt cộng đồng, trên nhãn E; độ đúng cả chuỗi và coverage–risk theo biên m.
- **Làn:** bản của mình / CLRerNet / UFLDv2, F1 kiểu CULane, cộng sai số ranh giới trên mặt đất.
- **P2:** số ô, thứ tự. **P7:** kiểu đặt, hướng. **P8:** recall, sai số s.
- **Detector xe:** recall theo lớp, khoảng cách, mức che.

### 9.4 X-V: vi phạm

P / R / F1 theo 4 loại vi phạm, tách xe máy / ô tô; đường coverage–risk; số kết luận sai trên mỗi 100 xe được kiểm.

### 9.5 Đăng ký trước

- [ ] Danh sách phương pháp, nhánh, ablation và câu hỏi mỗi dòng trả lời
- [ ] Siêu tham số cố định: LoRA r, learning rate, số bước, batch, độ dài, kích thước crop, d_h, k_τ
- [ ] Fold, seed, metric, kiểm định thống kê, δ_k, ε cho ngưỡng τ
- [ ] Luật quyết định: nhánh thắng có ý nghĩa thống kê mới đưa vào pipeline; hòa thì giữ chữ (rẻ hơn)
- [ ] Commit bản đăng ký; mọi sửa đổi sau khi đã nhìn kết quả test phải tăng phiên bản và ghi lý do

</div>
