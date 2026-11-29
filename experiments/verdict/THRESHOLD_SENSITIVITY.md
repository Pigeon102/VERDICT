# Độ nhạy theo ngưỡng P(nút giao) (sinh tự động bởi `experiments/verdict/threshold_sensitivity.py`)

Lắp ráp lại câu trả lời đã lưu (không gọi model) ở các ngưỡng khác nhau; Zone IoU đầu–cuối trên test.
Giao thức chính: tỉ lệ nền 0,22 của train. Chọn trên val: ngưỡng có balanced accuracy nút giao tốt nhất trên val (35 ứng viên).

| Phương pháp | tỉ lệ 0.15 | tỉ lệ 0.18 | tỉ lệ 0.22 | tỉ lệ 0.26 | tỉ lệ 0.30 | chọn trên val | cố định 0,5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VERDICT (Qwen 4B zero-shot) | 0.434 | 0.456 | 0.496 ** | 0.518 | 0.515 | 0.546 (ngưỡng 0.15) | 0.018 |
| Qwen 9B + perception | 0.410 | 0.444 | 0.511 ** | 0.559 | 0.579 | – | 0.568 |
| Qwen 27B + perception | 0.349 | 0.393 | 0.483 ** | 0.512 | 0.568 | – | 0.596 |
| Gemma-4-E4B + perception | 0.464 | 0.466 | 0.544 ** | 0.589 | 0.589 | – | 0.565 |
| LoRA văn bản | 0.507 | 0.553 | 0.553 ** | 0.553 | 0.570 | 0.534 (ngưỡng 0.6) | 0.528 |
| LoRA văn bản cùng thông tin | 0.441 | 0.535 | 0.535 ** | 0.578 | 0.578 | 0.528 (ngưỡng 0.4) | 0.539 |
| Latent v2 MLP | 0.489 | 0.489 | 0.577 ** | 0.577 | 0.577 | 0.545 (ngưỡng 0.4) | 0.545 |
| Latent v2 encoder | 0.423 | 0.469 | 0.518 ** | 0.533 | 0.556 | 0.541 (ngưỡng 0.6) | 0.533 |
| Latent v3b | 0.430 | 0.462 | 0.462 ** | 0.502 | 0.555 | 0.545 (ngưỡng 0.2) | 0.557 |

** = giao thức chính. VLM đơn tốt nhất (27B có ontology): 0.093. Giá trị thấp nhất của mọi phương pháp có perception ở mọi ngưỡng trên: 0.018, nên kết luận "perception + VLM nhỏ hơn hẳn VLM đơn" không phụ thuộc ngưỡng.
