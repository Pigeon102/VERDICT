# Ablation: không suy luận phạm vi (sinh tự động bởi `experiments/verdict/make_extent_ablation.py`)

Giữ nguyên câu trả lời VLM của hệ chính (mã, áp cho đường mình); bỏ phần suy luận phạm vi: mỗi luật có độ dài hằng số W = 17.9 s (trung vị 52 vùng vàng của **train**).

| | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Độ dài hằng số | 0.412 | 0.114 | 0.386 | 1/25 | 0.942 |
| Hệ chính | 0.449 | 0.535 | 0.023 | 1/25 | 0.942 |

Hiệu Zone IoU (hằng số − hệ chính): -0.036 [-0.152, +0.061] p=0.494; hiệu kết thúc sớm: +0.363 [+0.242, +0.500] p=0.0.

Đọc luật (mã đúng + áp = có, ghép trong ±5 s, 55 luật vàng có vùng): precision 0.5319, recall 0.9091, F1 0.6711.
