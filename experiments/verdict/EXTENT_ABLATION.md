# Ablation: không suy luận phạm vi (sinh tự động bởi `experiments/verdict/make_extent_ablation.py`)

Giữ nguyên câu trả lời VLM của hệ chính (mã, áp cho đường mình); bỏ phần suy luận phạm vi: mỗi luật có độ dài hằng số W = 17.9 s (trung vị 50 vùng vàng của **train**).

| | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Độ dài hằng số | 0.451 | 0.085 | 0.468 | 1/26 | 0.934 |
| Hệ chính | 0.524 | 0.543 | 0.065 | 1/26 | 0.934 |

Hiệu Zone IoU (hằng số − hệ chính): -0.073 [-0.185, +0.017] p=0.126; hiệu kết thúc sớm: +0.403 [+0.274, +0.543] p=0.0.

Đọc luật (mã đúng + áp = có, ghép trong ±5 s, 53 luật vàng có vùng): precision 0.5319, recall 0.9434, F1 0.6803.
