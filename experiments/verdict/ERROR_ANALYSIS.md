# Phân tích lỗi (sinh tự động bởi `experiments/verdict/make_error_analysis.py`)

Test, 55 vùng vàng. Mỗi vùng một kết cục (định nghĩa trong docstring của script); ghép như khi chấm (cổng 5 s, theo họ biển).

## 1. Kết cục của từng vùng vàng

| Kết cục | VERDICT (hệ chính) | Perception + luật |
| --- | --- | --- |
| zone: end correct (±3 s) | 25 | 27 |
| zone: end early | 1 | 13 |
| zone: end late or open | 19 | 5 |
| no zone: applies no | 3 | 0 |
| no zone: ASP abstained | 1 | 4 |
| missed: prediction taken by a neighbouring gold | 4 | 4 |
| missed: wrong code family | 1 | 1 |
| missed: no perception sign | 1 | 1 |
| điểm bắt đầu lệch > 3 s (trên vùng được ghép) | 2 / 49 | 2 / 49 |

## 2. Theo mã biển (Zone IoU đầu–cuối trung bình)

| Mã | Số vùng | VERDICT (hệ chính) | Perception + luật |
| --- | --- | --- | --- |
| P.130 | 10 | 0.519 | 0.674 |
| P.131a | 45 | 0.491 | 0.534 |

## 3. Theo loại điểm kết thúc của vùng vàng

| Lý do kết thúc (nhãn) | Số vùng | VERDICT (hệ chính) | Perception + luật |
| --- | --- | --- | --- |
| intersection | 51 | 0.491 | 0.570 |
| intersection (assumed, speed zone end not seen) | 1 | 0.936 | 0.491 |
| open | 1 | 0.000 | 0.000 |
| same_family_sign | 2 | 0.651 | 0.613 |

## 4. Ví dụ lỗi của hệ chính (để xem video / viết phần phân tích)

- **zone: end early** (1): MOVI1587|s4, lệch kết thúc -21.0 s
- **zone: end late or open** (19): MOVI1580|r1, lệch kết thúc +78.7 s; MOVI1580|s2, lệch kết thúc +78.7 s; MOVI1580|s3, lệch kết thúc +56.2 s; MOVI1581|m2, lệch kết thúc +80.1 s; MOVI1582|s2, lệch kết thúc +213.1 s; MOVI1582|s4, lệch kết thúc +213.1 s; MOVI1582|s6, lệch kết thúc +213.1 s; MOVI1582|s8, lệch kết thúc +213.1 s
- **no zone: applies no** (3): MOVI1586|r3; MOVI1588|r2; MOVI1596|m2
- **no zone: ASP abstained** (1): MOVI1586|m3 (earlier_valid_event_skipped)
- **missed: prediction taken by a neighbouring gold** (4): MOVI1580|s4 (P.131a); MOVI1585|s5 (P.131a); MOVI1585|s10 (P.130); MOVI1592|s2 (P.102,P.131a)
- **missed: wrong code family** (1): MOVI1596|m1 (P.102)
- **missed: no perception sign** (1): MOVI1584|s4
