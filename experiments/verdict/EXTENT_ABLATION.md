# Ablation: không suy luận phạm vi (sinh tự động bởi `experiments/verdict/make_extent_ablation.py`)

Giữ nguyên câu trả lời VLM của hệ chính (mã, áp cho đường mình); bỏ phần suy luận phạm vi: mỗi luật có độ dài hằng số W = 16.8 s (trung vị 51 vùng vàng của **train**).

| | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Độ dài hằng số | 0.439 | 0.109 | 0.478 | 2/24 | 0.910 |
| Hệ chính | 0.496 | 0.556 | 0.022 | 2/24 | 0.910 |

Hiệu Zone IoU (hằng số − hệ chính): -0.057 [-0.181, +0.041] p=0.288; hiệu kết thúc sớm: +0.456 [+0.324, +0.591] p=0.0.

Đọc luật (mã đúng + áp = có, ghép trong ±5 s, 55 luật vàng có vùng): precision 0.5213, recall 0.8909, F1 0.6577.
