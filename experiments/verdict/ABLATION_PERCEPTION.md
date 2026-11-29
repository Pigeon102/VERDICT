# Ablation theo từng perception (sinh tự động bởi `experiments/verdict/make_ablation_perception.py`)

Hệ nền: kênh văn bản zero-shot, Qwen3.5-4B, ngưỡng P(nút giao) khớp tỉ lệ nền của train (không dùng nhãn). Hiệu ứng = hệ **có** bộ đó − hệ **không có** bộ đó; paired clip bootstrap 2000 lần trên test (55 vùng vàng, 19 clip). Val (23 vùng) chỉ để đọc xu hướng.

Hệ đầy đủ (test, `abl_full_test`): Zone IoU 0.496, kết thúc sớm 0.022, đúng mã 0.714, recall 0.891, áp cho đường mình BA 0.910, AUROC nút giao 0.844; 406 lần gọi VLM, 534,516 token đầu vào, 145 mốc biển.

## Độ chính xác (test)

| Bộ | Biến thể | Δ Zone IoU [CI95] | Δ kết thúc sớm [CI95] | Δ đúng mã [CI95] | Recall có / không | AUROC nút giao có / không | Val: Zone IoU có / không |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P2 phân loại mã biển | bớt: mã lấy từ detector thay vì bộ phân loại | -0.026 [-0.069, +0.000] p=0.258 | +0.001 [+0.000, +0.005] p=0.9 | +0.274 [+0.083, +0.455] p=0.004 | 0.891 / 0.909 | 0.844 / 0.847 | 0.497 / 0.458 |
| P3 điểm đi ngang: độ lệch 36 frame | bớt: điểm đi ngang = frame cuối còn thấy biển | +0.035 [+0.014, +0.066] p=0.0 | -0.023 [-0.080, +0.000] p=0.273 | -0.015 [-0.067, +0.018] p=0.76 | 0.891 / 0.873 | 0.844 / 0.843 | 0.497 / 0.456 |
| P3 điểm đi ngang: cả mốc bắt đầu | bớt: vùng bắt đầu từ lúc thấy biển | +0.198 [+0.097, +0.288] p=0.0 | -0.011 [-0.096, +0.057] p=0.88 | +0.020 [-0.056, +0.090] p=0.568 | 0.891 / 0.654 | 0.844 / 0.842 | 0.497 / 0.279 |
| P4 ứng viên nút giao (segmentation) | bớt: ứng viên đều mỗi 2 s, VLM tự phán | -0.003 [-0.041, +0.053] p=0.854 | -0.024 [-0.118, +0.047] p=0.411 | +0.000 [+0.000, +0.000] p=1.0 | 0.891 / 0.891 | 0.844 / 0.853 (tập ứng viên khác, không so trực tiếp) | 0.497 / 0.507 |
| Gợi ý segmentation trong prompt | bớt: bỏ dòng gợi ý (vạch qua đường, mở ngang) | +0.045 [+0.003, +0.107] p=0.02 | -0.067 [-0.167, +0.000] p=0.066 | +0.000 [+0.000, +0.000] p=1.0 | 0.891 / 0.891 | 0.844 / 0.770 | 0.497 / 0.500 |
| P5 v2 biển phụ + OCR nháp | thêm: thêm loại biển phụ (P5 v2) và bản nháp OCR vào gói biển | +0.002 [+0.000, +0.006] p=0.704 | -0.001 [-0.003, +0.000] p=1.0 | +0.000 [+0.000, +0.000] p=1.0 | 0.891 / 0.891 | 0.844 / 0.844 | 0.497 / 0.497 |
| P5 v3 biển phụ + OCR nháp | thêm: như trên với P5 v3 (crop cùng hình dạng, 5 frame) | +0.016 [+0.000, +0.052] p=0.221 | -0.001 [-0.005, +0.000] p=0.875 | +0.000 [+0.000, +0.000] p=1.0 | 0.891 / 0.891 | 0.843 / 0.844 | 0.497 / 0.497 |
| P7 giao thông hỗn hợp | thêm: nối mảnh track bị xe che + tóm tắt giao thông | +0.028 [+0.000, +0.070] p=0.083 | -0.001 [-0.006, +0.000] p=0.775 | -0.020 [-0.070, +0.000] p=0.704 | 0.891 / 0.891 | 0.844 / 0.844 | 0.462 / 0.497 |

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
