# Câu hỏi cho người duyệt (sinh bởi scripts/streetview_apply_corrections.py)

Agent kiểm kê lượt 4 không đồng ý với các nhãn Nhân đã duyệt. Nhãn của Nhân vẫn được giữ; nhờ xem lại:

1. **MOVI1544 r1 (P.127, giàn biển ở f504):** frame đi ngang hiện là f629. Agent cho rằng f629 là lúc cột P.130 + P.104 bên cạnh đi qua; giàn biển ra khỏi mép trên khoảng f525–530. Với giàn biển treo trên cao, frame đi ngang nên lấy theo chân giàn hay lúc giàn ra khỏi mép trên?
2. **MOVI1555 n3 (P.127 trên giàn):** frame đi ngang hiện là f3565. Agent nói giàn ra khỏi mép trên khoảng f3515; f3565 khớp với cột n4.
3. **MOVI1595 r3 (P.131a):** đang ghi "không áp" (theo làn). Agent thấy biển quay mặt về xe, đặt trên cột ở lề phải (f500–700), nên nghĩ là "có áp".

## Biển có thể thiếu nhãn (audit C1a, 29/11)

VLM đơn báo biển ở các vị trí sau; agent xem video thấy biển thật nhưng đáp án chưa có. Nhờ xác nhận và gán đủ (frame đi ngang, áp hay không, điểm kết thúc):

| Vị trí | Clip | Frame (khoảng) | Mã | Ghi chú của agent |
| --- | --- | --- | --- | --- |
| L5 | xem `experiments/verdict/audit_vlm_unmatched_review.json` | | P.102 | bên phải, nghiêng (có thể quay về đường nhánh) |
| L9 | | | P.102 | bên trái |
| L14 | | | P.131a | bên phải, quay mặt về đường xe đi |
| L21 | | | P.102 | góc trái nút giao |
| L15/16, L19, L20 | | | P.102 / P.131a | có thể là biển đã có nhãn (VLM báo sớm 15–20 s); nhờ kiểm |

## Nhãn kết thúc trái ontology (kiểm chứng ontology O2b, 29/11)

4 vùng đang ghi kết thúc ở "biển cùng họ" (`same_family_sign`). Nhưng P.130 / P.131a trong ontology chỉ hết ở nút giao, DP.135 hoặc vị trí quy định dừng đỗ (QCVN 41 B.30 b). Theo quy tắc 28/11, gặp lại biển cùng loại trước nút giao là **chồng lấp**, vùng vẫn chạy tới nút giao. Nhờ xác nhận nên sửa điểm kết thúc về nút giao, hay ontology / quy tắc thiếu một trường hợp:

| Tập | Biển | Mã | Vùng hiện tại (s, trục thời gian chuỗi) |
| --- | --- | --- | --- |
| val | MOVI1572 m3 | P.130 | 1404,3 – 1551,2 |
| val | MOVI1572 s14 | P.131a | 1404,3 – 1551,2 |
| test | MOVI1586 m1 | P.131a | 3874,3 – 3891,6 |
| test | MOVI1592 m1 | P.131a | 4976,5 – 5132,6 |

Ngoài ra, để đối chiếu văn bản luật (O3c): nhờ kiểm `source.quote` của P.130, P.131a, P.127, P.102, DP.135 trong `ontology/entries/`, rồi đổi `verified: false` thành `true` nếu đúng.

## Nhãn xe vi phạm: đề xuất của agent cần duyệt (29/11)

File `labels/violations/proposals.json` do agent (Sonnet) đề xuất từ trang ảnh `results/verdict/violations/sheets/` (6 frame / trang, cách nhau 3 s). Gồm 77 vùng P.130 / P.131a của val + test; 22 có vi phạm, 25 không, **30 chưa chắc**. Agent không xem output nào của pipeline.

Quy tắc: xe khác đỗ (P.131a) hoặc dừng / đỗ (P.130) ở lề phía biển, trong vùng.

Nhờ duyệt (sửa trực tiếp trong file, đổi `labeller` thành `claude-sonnet + Nhân`), ưu tiên:
1. **30 vùng `unsure`**.
2. **Bên đường không khớp:** MOVI1584 r1, r2, m1, s4 và MOVI1589 r1 ghi biển bên phải nhưng xe đỗ ở lề trái. Biển thật sự bên nào (có thể nhãn `side` sai)?
3. **MOVI1592 m1:** thiếu `side` (phố chợ hẹp, xe khách che khoảng 150 s).
4. Các vùng nhìn kém (MOVI1572 m2, m3, s5, s8, s14; MOVI1574 m1; MOVI1576): số xe máy chỉ là ước lượng.

Chỉ chấm test khi file đã duyệt.


## 28 mục needs_human còn lại (30/11)

Danh sách: `labels/streetview_v3/review_28/unsure_items.json`. Cách duyệt: xem `experiments/verdict/README.md` §5 mục 1.
Kết quả lưu vào `labels/streetview_v3/review_28/inventory_review_human.csv`.
