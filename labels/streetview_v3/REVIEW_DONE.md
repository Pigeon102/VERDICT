# Biên bản duyệt lượt 1 (27/11/2026)

**Người duyệt:** Claude (`claude-review-1`). Đây **chưa phải** duyệt của người. Mỗi quyết định được ghi trong trường `review` của quy định tương ứng, trong `annotations/`.

## Kết quả sau duyệt

| | Số lượng |
| --- | --- |
| Quy định trong file | 81 (75 cũ + 6 mới do agent C thêm ở MOVI1555 và MOVI1556) |
| Gộp vì trùng | 3: MOVI1545 r4 → r3; MOVI1587 r3 → r2; MOVI1588 r1 → r2 |
| Loại khỏi phạm vi | 3 (xem bảng dưới) |
| **Vùng dùng làm đáp án** | **46**: P.131a 21, P.130 19, P.127 6 |
| **Biển không có vùng** | **29**, tất cả là P.102 (`road_entry`) |
| Không chắc | 0 |

Các quy định bị loại:

| Quy định | Lý do loại |
| --- | --- |
| MOVI1598 r2 | Biển trong ngõ; ngõ hẻm để làm future work |
| MOVI1554 r1 | Biển 5 km/h đặt trên chân di động ở lối ra bãi xe, không phải biển cố định trên đường công cộng |
| MOVI1577 r1 | Biển ở sảnh nhà ga sân bay, có hai điểm kết thúc đều hợp lý; chỉ giữ làm ví dụ minh họa |

## Quyết định và sửa đổi

- **Giàn biển MOVI1543 r2 / MOVI1544 r1:** có hai biển P.127 cho hai nhóm làn khác nhau. Biển trái đọc được khoảng 80, biển phải khoảng 60; chữ số ở độ phân giải 720p chưa chắc. Giá trị theo từng biển ghi ở `review.speed_values`. Bảng chính chấm phạm vi vùng, không chấm con số tốc độ.
- **MOVI1544 r1 / r3, điểm kết thúc:** sửa từ f2860 thành **f2490**.
  - f2860 là vạch giảm tốc màu vàng, không phải nút giao.
  - f2490 là chỗ đường dẫn từ cầu rẽ nhánh, xe đi sang phải.
- **Quy tắc thống nhất cho cả bộ:** chỗ đường nhánh nhập vào hoặc rẽ ra được tính là nút giao. Áp dụng cho MOVI1544 (f2490) và MOVI1555 n3 / n4 (f3920). Với n3, điểm kết thúc thay thế là biển 50 km/h ở f4090.
- **6 quy định mới:**
  - MOVI1555 n1, n2 (P.102), n3 (P.127, 70 km/h), n4 (P.130);
  - MOVI1556 n1 (P.127, 70 km/h), n2 (P.130).
  - Ở n4 (MOVI1555) và n2 (MOVI1556), việc chọn P.130 hay P.131a chỉ là suy luận, vì mặt biển bị lóa.
  - Chỗ MOVI1558 f1525–1550 trùng với r2 đã có, nên không thêm.

## Kiểm tra

- **Mục bị đánh dấu:** đã xem trên frame gốc 10 mục thuộc vùng hiệu lực, có 1 lỗi thật (điểm kết thúc của MOVI1544, ảnh hưởng 2 quy định); đã sửa. Các mục P.102 có độ tin cậy thấp thì không ảnh hưởng điểm số, vì P.102 không bao giờ có vùng.
- **Kiểm ngẫu nhiên:** 15 mục không bị đánh dấu (seed 20261127, gồm 9 vùng và 6 P.102); không thấy lỗi.
  - Danh sách: MOVI1541 r1, 1546 r1, 1555 r1, 1555 r4, 1567 r1, 1568 r3, 1569 r1, 1569 r2, 1570 r1, 1573 r1, 1579 r1, 1583 r2, 1592 r1, 1594 r2, 1597 r3.
  - Với hai vùng dài (MOVI1568 r3 và 1594 r2), đã xem dọc cả vùng xem có bỏ sót nút giao không. Với MOVI1569 r1/r2 kéo sang MOVI1570, đã xem mẫu frame dọc vùng: xe kẹt, không thấy nút giao.
- **Quy ước điểm kết thúc:** khi xe dừng đèn đỏ, điểm kết thúc là lúc xe qua vạch dừng, không phải lúc xe tới vạch. Ví dụ MOVI1594 r2: xe chờ từ f2200 đến f3244.

## Người cần làm

Kiểm lại 15 mục ngẫu nhiên ở trên, cùng với MOVI1544 và MOVI1555 n1–n4, rồi ghi số mục đúng. Con số này là "độ đồng thuận giữa nhãn mô hình và nhãn người" đưa vào paper. Nếu không ai duyệt, paper phải ghi rõ nhãn do mô hình đề xuất và do một mô hình khác duyệt.

## Phần còn thiếu không xử lý được bằng gán nhãn

- **Ca âm cho Q4:** không có biển có vùng nào mà "không áp cho đường mình". Nguồn đang thử: track biển của detector E1 trên 61 clip mà không khớp nhãn nào (`results/streetview/tracks_vs_labels.json`).
- **Biển phụ:** chỉ đọc chắc được 2 biển: "DỪNG XE KHÔNG QUÁ 3 PHÚT" (MOVI1577) và "6:00–24:00" (MOVI1594 r2, đọc trên frame gốc). Không đủ cho một bảng số.
- **Quy định theo làn:** chỉ có các giàn biển ở MOVI1543/1544 và MOVI1555; dùng làm ví dụ minh họa.
