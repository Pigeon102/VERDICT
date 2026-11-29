## (A) Bộ "cùng một biển?" làm bộ nối mốc biển (test, lắp ráp lại câu trả lời đã lưu của hệ chính)

62 cặp mốc liên tiếp cùng họ ≤ 15 s; 33 cặp có nhãn; ngưỡng 0,5 đặt trước. AUROC trên cặp có nhãn: logistic 0.865, bước quan hệ 0.830.

| Biến thể | Số lần nối | Nối đúng / nhầm (cặp có nhãn) | Recall | Precision | Zone IoU đầu–cuối | Δ IoU so với hệ chính [CI95] | Vùng sai |
| --- | --- | --- | --- | --- | --- | --- | --- |
| không nối (hệ chính) | 0 | 0 / 0 | 0.836 | 0.447 | 0.449 | – | 1/25 |
| nối bằng logistic chỉ dùng cặp | 33 | 20 / 2 | 0.782 | 0.558 | 0.421 | -0.028 [-0.079, +0.021] p=0.277 | 1/25 |
| nối bằng bước quan hệ v4 | 44 | 21 / 3 | 0.746 | 0.631 | 0.405 | -0.044 [-0.109, +0.020] p=0.204 | 1/25 |
| nối theo nhãn vàng (trần) | 25 | 25 / 0 | 0.764 | 0.500 | 0.392 | -0.056 [-0.123, +0.016] p=0.139 | 1/25 |
