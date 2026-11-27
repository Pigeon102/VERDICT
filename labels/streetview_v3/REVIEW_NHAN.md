# Kết quả duyệt của Nhân (27/11/2026)

Người duyệt: Nhân. Duyệt bằng `scripts/streetview_review_tool.py` (31 mục của `checklist.csv`) và `scripts/streetview_pass_tool.py` (frame xe đi ngang biển). File JSON trong `annotations/` **chưa được cập nhật**; cần người giữ nhãn cập nhật từ hai file CSV.

## 1. `checklist.csv`: 31 mục

| Cột | y | n | ? |
| --- | --- | --- | --- |
| `code_ok` | 30 | 0 | 1 |
| `pass_ok` | 2 | 27 | 2 |
| `end_ok` | 16 | 4 | 3 |
| `applies_ok` | 27 | 3 | 1 |

`pass_ok`: `n` nghĩa là frame `pass` của nhãn **lệch quá 1 giây** (xem mục 2). Các `fix_note` của Nhân (nguyên văn, kèm kết quả bốn cột `code/pass/end/applies`):

- `MOVI1555|r1` (y/n/-/y): thiếu biển
- `MOVI1569|r1` (y/n/y/y): thiếu biển
- `MOVI1569|r2` (y/n/y/y): thiếu biển
- `MOVI1573|r1` (y/y/-/y): thiếu biển
- `MOVI1583|r2` (?/?/y/?): không thấy biển
- `MOVI1592|r1` (y/?/-/n): biển P.102 nằm ở đường rẽ nhưng mình k rẽ
- `MOVI1594|r2` (y/n/y/y): thiếu biển
- `MOVI1544|r1` (y/n/n/y): k chia biển theo làn, 3 biển 2 lane?
- `MOVI1544|r3` (y/n/n/y): k chia biển theo làn, 3 biển 2 lane?
- `MOVI1555|n2` (y/n/-/y): trùng cái trước r
- `MOVI1586|m3` (y/n/y/y): thiếu biển
- `MOVI1587|m1` (y/n/?/y): chưa qua đc biển?
- `MOVI1588|m2` (y/n/?/n): biển cho làn đi thẳng nhưng mình rẽ phải

## 2. `pass_frames_review.csv`: frame xe đi ngang biển

- 90 vùng (bỏ P.102 và các biển nhãn ghi là không áp cho đường mình). Nhân đã xác nhận **69**, bỏ qua **21**.
- **Nhãn `pass_frame` hiện tại sớm hơn lúc xe ngang biển.** Nó là frame biển vừa ra khỏi ảnh. Frame Nhân chọn trễ hơn nhãn cũ: trung vị **27 frame (~1.1 s)**, khoảng giữa 20 đến 35 frame, trên 64 mục (bỏ 5 mục ngoại lệ).
- Cộng cố định 28 frame vào nhãn cũ đưa 61/68 mục vào trong ±25 frame của frame Nhân chọn (nhãn cũ nguyên bản: 28/68). Ước lượng từ kích thước khung biển cho 39/68, kém hơn.
- Ngoại lệ (lệch hơn 60 frame, nhãn có thể trỏ nhầm biển khi có nhiều biển hoặc xe phải rẽ vào làn): `MOVI1544|r1`, `MOVI1547|m2`, `MOVI1566|r4`, `MOVI1572|m3`, `MOVI1573|m3`.
- Quy tắc Nhân dùng: frame mà chân cột biển (hoặc mốc trên đường cạnh cột) chạm mép dưới ảnh hoặc chui xuống dưới nắp capo; nếu không thấy chân cột thì lấy lúc mặt biển ra hẳn khỏi ảnh cộng khoảng 25 frame. Ngưỡng chấp nhận ±25 frame.
- Các mục bỏ qua mà Nhân ghi lý do **biển không áp cho làn đang đi**: . Nhãn `applies_to_ego_road` của các mục này cần xem lại. `MOVI1588|r2` bỏ qua vì có 2 biển trong cùng khung. Các mục bỏ qua còn lại không ghi lý do: `MOVI1548|r1`, `MOVI1548|r2`, `MOVI1558|r3`, `MOVI1566|r3`, `MOVI1588|m1`, `MOVI1592|m1`, `MOVI1593|r3`, `MOVI1593|m1`, `MOVI1594|r2`, `MOVI1594|m1`, `MOVI1595|r2`, `MOVI1595|r3`, `MOVI1595|m1`, `MOVI1595|m2`, `MOVI1596|r3`, `MOVI1596|m1`, `MOVI1596|m2`, `MOVI1597|r3`, `MOVI1597|m1`, `MOVI1597|m2`.

## 3. Chưa làm

- 18 mục `blurry_code`: các quy định P.130 / P.131a có mã chọn tay từ crop mờ mà chưa nằm trong checklist 31 mục (bộ công cụ ở `scripts/streetview_review_tool.py`, danh sách `checklist_extra.csv` chưa được đưa lên repo).

