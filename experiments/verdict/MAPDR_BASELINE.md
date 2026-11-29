# Ablation kiểu MapDR (sinh tự động bởi `experiments/verdict/make_mapdr_baseline.py`)

MapDR (Chang et al., CVPR 2025) trích luật từ biển bằng VLM (RuleVLM) và gán luật cho làn; **không mô hình hoá luật hết hiệu lực ở đâu**. Chuyển sang bài của mình:

- trích luật = câu trả lời của VLM trên ảnh có đánh dấu biển (như VisualPrompt / RuleVLM);
- gán làn = "áp cho đường mình";
- phạm vi = hằng số W = 17.9 s (trung vị độ dài 52 vùng vàng của **train**).

Cùng câu trả lời VLM với hệ chính, chỉ khác phần phạm vi (không có ứng viên nút giao, không có ASP).

| | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Kiểu MapDR (phạm vi hằng số) | 0.412 | 0.114 | 0.386 | 1/25 | 0.942 |
| Hệ chính (VERDICT, kênh văn bản) | 0.449 | 0.535 | 0.023 | 1/25 | 0.942 |

Hiệu Zone IoU (MapDR − hệ chính): -0.036 [-0.152, +0.061] p=0.494; hiệu kết thúc sớm: +0.363 [+0.242, +0.500] p=0.0.

Trích luật kiểu MapDR (luật = mã đúng + áp = có, ghép trong ±5 s với 55 luật vàng có vùng): precision 0.5319, recall 0.9091, F1 0.6711.
