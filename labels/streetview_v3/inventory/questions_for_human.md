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
