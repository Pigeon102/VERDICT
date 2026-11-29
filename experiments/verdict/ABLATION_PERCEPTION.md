# Ablation theo từng perception (sinh tự động bởi `experiments/verdict/make_ablation_perception.py`)

Hệ nền: kênh văn bản zero-shot, Qwen3.5-4B, ngưỡng P(nút giao) khớp tỉ lệ nền của train (không dùng nhãn). Hiệu ứng = hệ **có** bộ đó − hệ **không có** bộ đó; paired clip bootstrap 2000 lần trên test (55 vùng vàng, 19 clip). Val (23 vùng) chỉ để đọc xu hướng.

Hệ đầy đủ (test, `abl_full_test`): Zone IoU 0.449, kết thúc sớm 0.023, đúng mã 0.674, recall 0.836, áp cho đường mình BA 0.942, AUROC nút giao 0.834; 406 lần gọi VLM, 534,516 token đầu vào, 145 mốc biển.

## Độ chính xác (test)

| Bộ | Biến thể | Δ Zone IoU [CI95] | Δ kết thúc sớm [CI95] | Δ đúng mã [CI95] | Recall có / không | AUROC nút giao có / không | Val: Zone IoU có / không |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P2 phân loại mã biển | bớt: mã lấy từ detector thay vì bộ phân loại | -0.012 [-0.040, +0.000] p=0.769 | +0.001 [+0.000, +0.003] p=1.0 | +0.185 [+0.018, +0.343] p=0.041 | 0.836 / 0.855 | 0.834 / 0.836 | 0.497 / 0.458 |
| P3 điểm đi ngang: độ lệch 36 frame | bớt: điểm đi ngang = frame cuối còn thấy biển | +0.033 [+0.011, +0.064] p=0.0 | -0.024 [-0.082, +0.000] p=0.273 | -0.015 [-0.070, +0.022] p=0.774 | 0.836 / 0.818 | 0.834 / 0.832 | 0.497 / 0.455 |
| P3 điểm đi ngang: cả mốc bắt đầu | bớt: vùng bắt đầu từ lúc thấy biển | +0.172 [+0.078, +0.263] p=0.0 | -0.010 [-0.097, +0.061] p=0.894 | -0.012 [-0.080, +0.058] p=0.791 | 0.836 / 0.636 | 0.834 / 0.832 | 0.497 / 0.279 |
| P4 ứng viên nút giao (segmentation) | bớt: ứng viên đều mỗi 2 s, VLM tự phán | -0.004 [-0.041, +0.050] p=0.834 | -0.025 [-0.122, +0.050] p=0.411 | +0.000 [+0.000, +0.000] p=1.0 | 0.836 / 0.836 | 0.834 / 0.851 (tập ứng viên khác, không so trực tiếp) | 0.497 / 0.504 |
| Gợi ý segmentation trong prompt | bớt: bỏ dòng gợi ý (vạch qua đường, mở ngang) | +0.033 [+0.002, +0.075] p=0.039 | -0.070 [-0.171, +0.000] p=0.066 | +0.000 [+0.000, +0.000] p=1.0 | 0.836 / 0.836 | 0.834 / 0.762 | 0.497 / 0.500 |
| P5 v2 biển phụ + OCR nháp | thêm: thêm loại biển phụ (P5 v2) và bản nháp OCR vào gói biển | +0.002 [+0.000, +0.006] p=0.704 | -0.001 [-0.003, +0.000] p=1.0 | +0.000 [+0.000, +0.000] p=1.0 | 0.836 / 0.836 | 0.834 / 0.834 | 0.497 / 0.497 |
| P5 v3 biển phụ + OCR nháp | thêm: như trên với P5 v3 (crop cùng hình dạng, 5 frame) | +0.002 [+0.000, +0.006] p=0.704 | -0.001 [-0.003, +0.000] p=1.0 | +0.000 [+0.000, +0.000] p=1.0 | 0.836 / 0.836 | 0.833 / 0.834 | 0.497 / 0.497 |
| P7 giao thông hỗn hợp | thêm: nối mảnh track bị xe che + tóm tắt giao thông | +0.014 [+0.000, +0.041] p=0.261 | -0.001 [-0.005, +0.000] p=0.897 | -0.022 [-0.073, +0.000] p=0.704 | 0.836 / 0.836 | 0.834 / 0.834 | 0.462 / 0.497 |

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
