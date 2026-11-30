# Ablation theo từng perception (sinh tự động bởi `experiments/verdict/make_ablation_perception.py`)

Hệ nền: kênh văn bản zero-shot, Qwen3.5-4B, ngưỡng P(nút giao) khớp tỉ lệ nền của train (không dùng nhãn). Hiệu ứng = hệ **có** bộ đó − hệ **không có** bộ đó; paired clip bootstrap 2000 lần trên test (55 vùng vàng, 19 clip). Val (23 vùng) chỉ để đọc xu hướng.

Hệ đầy đủ (test, `abl_full_test`): Zone IoU 0.524, kết thúc sớm 0.065, đúng mã 0.720, recall 0.943, áp cho đường mình BA 0.934, AUROC nút giao 0.846; 406 lần gọi VLM, 534,516 token đầu vào, 145 mốc biển.

## Độ chính xác (test)

| Bộ | Biến thể | Δ Zone IoU [CI95] | Δ kết thúc sớm [CI95] | Δ đúng mã [CI95] | Recall có / không | AUROC nút giao có / không | Val: Zone IoU có / không |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P2 phân loại mã biển | bớt: mã lấy từ detector thay vì bộ phân loại | -0.027 [-0.072, +0.000] p=0.258 | +0.003 [+0.000, +0.009] p=0.322 | +0.289 [+0.098, +0.465] p=0.003 | 0.943 / 0.962 | 0.846 / 0.849 | 0.499 / 0.458 |
| P3 điểm đi ngang: độ lệch 36 frame | bớt: điểm đi ngang = frame cuối còn thấy biển | +0.036 [+0.015, +0.070] p=0.0 | -0.024 [-0.076, +0.000] p=0.087 | -0.015 [-0.065, +0.017] p=0.759 | 0.943 / 0.924 | 0.846 / 0.844 | 0.499 / 0.456 |
| P3 điểm đi ngang: cả mốc bắt đầu | bớt: vùng bắt đầu từ lúc thấy biển | +0.206 [+0.100, +0.303] p=0.0 | -0.032 [-0.120, +0.040] p=0.375 | +0.017 [-0.056, +0.090] p=0.616 | 0.943 / 0.698 | 0.846 / 0.844 | 0.499 / 0.279 |
| P4 ứng viên nút giao (segmentation) | bớt: ứng viên đều mỗi 2 s, VLM tự phán | -0.003 [-0.041, +0.055] p=0.88 | -0.003 [-0.073, +0.054] p=0.736 | +0.000 [+0.000, +0.000] p=1.0 | 0.943 / 0.943 | 0.846 / 0.859 (tập ứng viên khác, không so trực tiếp) | 0.499 / 0.507 |
| Gợi ý segmentation trong prompt | bớt: bỏ dòng gợi ý (vạch qua đường, mở ngang) | +0.049 [+0.005, +0.114] p=0.015 | -0.065 [-0.196, +0.000] p=0.241 | +0.000 [+0.000, +0.000] p=1.0 | 0.943 / 0.943 | 0.846 / 0.781 | 0.499 / 0.504 |
| P5 v2 biển phụ + OCR nháp | thêm: thêm loại biển phụ (P5 v2) và bản nháp OCR vào gói biển | +0.002 [+0.000, +0.007] p=0.704 | -0.001 [-0.006, +0.000] p=0.758 | +0.000 [+0.000, +0.000] p=1.0 | 0.943 / 0.943 | 0.846 / 0.846 | 0.499 / 0.499 |
| P5 v3 biển phụ + OCR nháp | thêm: như trên với P5 v3 (crop cùng hình dạng, 5 frame) | +0.017 [+0.000, +0.054] p=0.221 | -0.003 [-0.010, +0.000] p=0.284 | +0.000 [+0.000, +0.000] p=1.0 | 0.943 / 0.943 | 0.846 / 0.846 | 0.499 / 0.499 |
| P7 giao thông hỗn hợp | thêm: nối mảnh track bị xe che + tóm tắt giao thông | +0.029 [+0.000, +0.073] p=0.083 | -0.004 [-0.013, +0.000] p=0.149 | -0.020 [-0.068, +0.000] p=0.704 | 0.943 / 0.943 | 0.846 / 0.846 | 0.464 / 0.499 |

## Chi phí và độ tin cậy (test)

| Bộ | Lần gọi VLM có / không | Token đầu vào có / không (Δ %) | Mốc biển có / không | Bịa id | Không parse được | Abstain | VLM đổi mã của perception |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P2 phân loại mã biển | 406 / 410 | 534,516 / 539,990 (-1.0%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| P3 điểm đi ngang: độ lệch 36 frame | 406 / 408 | 534,516 / 537,264 (-0.5%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| P3 điểm đi ngang: cả mốc bắt đầu | 406 / 411 | 534,516 / 541,376 (-1.3%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| P4 ứng viên nút giao (segmentation) | 406 / 1575 | 534,516 / 2,118,102 (-74.8%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| Gợi ý segmentation trong prompt | 406 / 406 | 534,516 / 527,595 (+1.3%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| P5 v2 biển phụ + OCR nháp | 406 / 406 | 540,045 / 534,516 (+1.0%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| P5 v3 biển phụ + OCR nháp | 406 / 406 | 540,019 / 534,516 (+1.0%) | 145 / 145 | 0.0 | 0.0 | 0.0 | 0.028 |
| P7 giao thông hỗn hợp | 400 / 406 | 533,532 / 534,516 (-0.2%) | 139 / 145 | 0.0 | 0.0 | 0.0 | 0.022 |

Độ tin cậy ở cột "bớt" là của hệ đầy đủ (bộ đó có mặt); ở cột "thêm" là của hệ đã thêm bộ đó.

## Kết luận theo quy tắc cố định (PLAN §8)

| Bộ | Kết luận | Tăng (CI không chứa 0) | Giảm | Δ token |
| --- | --- | --- | --- | --- |
| P2 phân loại mã biển | **lợi thật** | đúng mã | – | -1.0% |
| P3 điểm đi ngang: độ lệch 36 frame | **lợi thật** | Zone IoU | – | -0.5% |
| P3 điểm đi ngang: cả mốc bắt đầu | **lợi thật** | Zone IoU | – | -1.3% |
| P4 ứng viên nút giao (segmentation) | **lợi thật (chỉ giảm chi phí)** | – | – | -74.8% |
| Gợi ý segmentation trong prompt | **lợi thật** | Zone IoU | – | +1.3% |
| P5 v2 biển phụ + OCR nháp | **không đo được** | – | – | +1.0% |
| P5 v3 biển phụ + OCR nháp | **không đo được** | – | – | +1.0% |
| P7 giao thông hỗn hợp | **không đo được** | – | – | -0.2% |
