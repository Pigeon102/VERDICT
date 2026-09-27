# Báo cáo việc 4 — Ngữ pháp OCR cho biển phụ S.508

Ngày 27/09/2026. Trạng thái: **xong; 37 test mới cho S.508, toàn bộ 177 test pass.**

## 1. Mục tiêu

Phụ lục F.10 (tr. 154): "Thời gian hiệu lực có thể là khoảng thời gian trong ngày (từ giờ … đến giờ …) hoặc ngày chẵn, lẻ hoặc thứ trong tuần hoặc một khoảng thời gian nhất định (ví dụ, ">5 phút")". Ngữ pháp cũ chỉ đọc được dạng thứ nhất. Trong ảnh dataset có nhiều biển S.508 thật, ví dụ "6:00–22:00", "6:00–9:00 / 16:00–19:00".

## 2. Lỗi của ngữ pháp cũ (đã chạy thử để xác nhận)

| Đầu vào | Kết quả cũ | Vấn đề |
| --- | --- | --- |
| `6:75-7:00` | `06:75–07:00` | **Trả giá trị sai** (phút ≥ 60) |
| `24h30-6h` | `24:30–06:00` | **Trả giá trị sai** (24:30 không tồn tại) |
| `6-22h` | unknown | Không đọc được khi chỉ một vế có đơn vị |
| `600-2200` | unknown | Không đọc được khi OCR làm mất dấu `:` |
| `T2-T6`, `Ngày chẵn`, `> 5 phút` | unknown | Không có ngữ pháp cho ba dạng còn lại của F.10 |

Hai lỗi đầu nghiêm trọng hơn cả: **trả giá trị sai tệ hơn trả "không biết"**, vì hệ thống sẽ tin vào giá trị đó. Nguyên tắc của ngữ pháp mới là: giá trị không hợp lệ thì trả `unknown`, không làm tròn, không đoán.

## 3. Thiết kế

**Chuẩn hoá trước khi so khớp:** chữ thường, bỏ dấu tiếng Việt (`đ → d`). OCR có dấu hay mất dấu đều được xử lý như nhau.

| Dạng (F.10) | Nhận | Đầu ra | Quy tắc chặn đọc sai |
| --- | --- | --- | --- |
| Khung giờ | `6h-22h`, `06:00 - 22:00`, `Từ 6h đến 22h`, `6 giờ - 22 giờ`, `6-22h`, `600-2200`, nhiều khung trên nhiều dòng | `ranges: [{from, to}]`; `22h-6h` → `overnight: true`; giữ `from`/`to` của khung đầu cho code cũ | Giờ 0–23 (24 chỉ khi phút = 00), phút 0–59, hai đầu khác nhau. Phải có đơn vị (`h`, `g`, `giờ`, `:`) ở ít nhất một vế, trừ dạng 4 chữ số. `6-22` không có đơn vị thì trả unknown |
| Thứ trong tuần | `T2-T6`, `Thứ 2 - Thứ 6`, `Từ thứ hai đến thứ sáu`, `Thứ bảy, Chủ nhật`, `T7-CN`, `CN-T2`, `Mon-Fri` | `weekdays: [1..7]` theo **ISO: 1 = Thứ 2 … 7 = Chủ nhật**; khoảng tính cả hai đầu, cho phép vòng qua Chủ nhật | Chữ số sau "thứ"/"T" mà theo sau là `:`, `h` hoặc chữ số thì là giờ, không phải thứ: `Thu 7:00` = 7 giờ; `Thứ 7 7:00` = thứ Bảy |
| Ngày chẵn / lẻ | `Ngày chẵn`, `NGÀY LẺ`, cả lỗi chính tả `Ngày lẽ` (có trong `classid.csv`) | `day_parity: even \| odd` | Phải có chữ "ngày" đứng trước |
| Thời gian tối thiểu | `> 5 phút`, `Dừng quá 5 phút`, `trên 15 phút`, `> 10'` | `min_duration_min: N` | Phải có dấu so sánh (`>`, quá, trên, hơn) và đơn vị phút |

Các dạng kết hợp được với nhau, ví dụ `T2-T6` + `6:00-9:00 16:00-19:00` cho ra cả `weekdays` lẫn hai `ranges`.

**Chú ý về quy ước thứ.** Tiếng Việt "Thứ 2" là thứ Hai (Monday), nên số trên biển lớn hơn số ISO một đơn vị (Thứ N → ISO N−1). Chủ nhật là 7. Test `test_weekdays` kiểm quy ước này.

## 4. Thay đổi

| File | Thay đổi |
| --- | --- |
| `src/verdict/perception/ocr_grammar.py` | Viết lại phần S.508: `fold`, `parse_time_ranges`, `parse_weekdays`, `parse_day_parity`, `parse_min_duration`, `parse_s508`. API `parse(supp_code, lines)` giữ nguyên |
| `src/verdict/validator/validate.py` | `condition_without_s508` nhận thêm các khoá mới (`ranges`, `day_parity`, `min_duration_min`) |
| `tests/test_ocr_grammar.py` | Mới: 37 test dạng bảng |
| `tests/test_perception.py` | Cập nhật kỳ vọng: đầu ra S.508 luôn có `ranges` |
| `ontology/entries/S.508.yaml` | Ghi chú: ngữ pháp đã đủ 4 dạng |

**Thay đổi định dạng đầu ra:** đầu ra S.508 nay luôn có `ranges` (trước đây chỉ có khi ≥ 2 khung). `from`/`to` vẫn giữ, nên code đọc theo kiểu cũ không bị ảnh hưởng.

## 5. Kiểm chứng

- 37 test trong `tests/test_ocr_grammar.py`. Kỳ vọng tính tay từ chữ trên biển, không chép từ đầu ra của parser:
  - 10 khung giờ đúng;
  - 8 đầu vào phải bị từ chối (giờ/phút không hợp lệ, hai đầu trùng nhau, thiếu đơn vị, chữ khác, rỗng);
  - 8 cách viết thứ trong tuần;
  - 1 test phân biệt giờ với thứ;
  - 4 cách viết ngày chẵn/lẻ;
  - 4 cách viết thời gian tối thiểu;
  - 1 test kết hợp hai dòng;
  - 1 test hàm chuẩn hoá.
- Trong lúc viết, chạy thử đã bắt được hai lỗi của chính code mới: gộp `from`/`to` sai kiểu, và `Thu 7:00` bị đọc thành thứ Bảy. Cả hai đã sửa và có test riêng.

## 6. Giới hạn còn lại

- Chưa đọc được giờ một phía như "Sau 22h" hay "Trước 6h". F.10 không nêu dạng này, nhưng có thể gặp ngoài thực tế; hiện trả unknown.
- Chưa kiểm với đầu ra VietOCR thật (cần GPU và bộ D3). Kiểu lỗi OCR thường gặp (nhầm `0/O`, `1/l`, mất dấu cách) nên được thêm vào test khi có D3.
- Ngữ pháp chỉ đọc giá trị. Kiểm xem thời điểm ghi hình có nằm trong khung giờ, đúng thứ hay đúng ngày chẵn/lẻ không là phần suy luận vi phạm của M2, và cần metadata thời gian của video.

## 7. Cách review

1. Xem bảng ở mục 3; đặc biệt quy ước ISO cho thứ trong tuần, và việc từ chối `6-22` khi không có đơn vị.
2. Chạy `python -m pytest -q tests/test_ocr_grammar.py -v` để xem từng trường hợp.
