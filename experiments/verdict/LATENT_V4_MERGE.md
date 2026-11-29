## (A) Bộ "cùng một biển?" làm bộ nối mốc biển (test, lắp ráp lại câu trả lời đã lưu của hệ chính)

62 cặp mốc liên tiếp cùng họ ≤ 15 s; 33 cặp có nhãn; ngưỡng 0,5 đặt trước. AUROC trên cặp có nhãn: logistic 0.865, bước quan hệ 0.830.

| Biến thể | Số lần nối | Nối đúng / nhầm (cặp có nhãn) | Recall | Precision | Zone IoU đầu–cuối | Δ IoU so với hệ chính [CI95] | Vùng sai |
| --- | --- | --- | --- | --- | --- | --- | --- |
| không nối (hệ chính) | 0 | 0 / 0 | 0.891 | 0.438 | 0.496 | – | 2/24 |
| nối bằng logistic chỉ dùng cặp | 33 | 20 / 2 | 0.836 | 0.561 | 0.482 | -0.014 [-0.069, +0.050] p=0.638 | 2/24 |
| nối bằng bước quan hệ v4 | 44 | 21 / 3 | 0.800 | 0.629 | 0.466 | -0.030 [-0.097, +0.047] p=0.454 | 2/24 |
| nối theo nhãn vàng (trần) | 25 | 25 / 0 | 0.818 | 0.500 | 0.454 | -0.042 [-0.112, +0.043] p=0.315 | 2/24 |
