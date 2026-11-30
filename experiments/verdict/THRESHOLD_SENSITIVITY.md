# Độ nhạy theo ngưỡng P(nút giao) (sinh tự động bởi `experiments/verdict/threshold_sensitivity.py`)

Lắp ráp lại câu trả lời đã lưu (không gọi model) ở các ngưỡng khác nhau; Zone IoU đầu–cuối trên test.
Giao thức chính: tỉ lệ nền 0,22 của train. Chọn trên val: ngưỡng có balanced accuracy nút giao tốt nhất trên val (35 ứng viên).

| Phương pháp | tỉ lệ 0.15 | tỉ lệ 0.18 | tỉ lệ 0.22 | tỉ lệ 0.26 | tỉ lệ 0.30 | chọn trên val | cố định 0,5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VERDICT (Qwen 4B zero-shot) | 0.460 | 0.483 | 0.524 ** | 0.547 | 0.543 | 0.573 (ngưỡng 0.15) | 0.021 |
| Qwen 9B + perception | 0.434 | 0.470 | 0.539 ** | 0.590 | 0.610 | – | 0.596 |
| Qwen 27B + perception | 0.370 | 0.416 | 0.509 ** | 0.539 | 0.598 | – | 0.611 |
| Gemma-4-E4B + perception | 0.515 | 0.511 | 0.575 ** | 0.619 | 0.618 | – | 0.593 |
| LoRA văn bản | 0.553 | 0.601 | 0.601 ** | 0.601 | 0.600 | 0.561 (ngưỡng 0.6) | 0.554 |
| LoRA văn bản cùng thông tin | 0.467 | 0.564 | 0.564 ** | 0.609 | 0.609 | 0.554 (ngưỡng 0.4) | 0.566 |
| Latent v2 MLP | 0.530 | 0.530 | 0.607 ** | 0.607 | 0.607 | 0.572 (ngưỡng 0.4) | 0.572 |
| Latent v2 encoder | 0.465 | 0.512 | 0.547 ** | 0.562 | 0.586 | 0.568 (ngưỡng 0.6) | 0.560 |
| Latent v3b | 0.459 | 0.488 | 0.488 ** | 0.530 | 0.585 | 0.572 (ngưỡng 0.2) | 0.585 |

** = giao thức chính. VLM đơn tốt nhất (27B có ontology): 0.097. Giá trị thấp nhất của mọi phương pháp có perception ở các tỉ lệ 0,15–0,30 và ngưỡng chọn trên val: 0.370 > 0.097, nên kết luận "perception + VLM nhỏ hơn hẳn VLM đơn" không phụ thuộc ngưỡng theo tỉ lệ. Ngưỡng cố định 0,5 không dùng chung được giữa các model (thấp nhất 0.021).
