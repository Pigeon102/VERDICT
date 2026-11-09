# Bổ sung ontology: biển theo làn và theo loại xe

Nhựt, 09/11/2026. **Đã thêm** vào `ontology/entries/`: P.127b, P.127c, DP.127, R.411, R.412a–p, R.415a, R.415b và S.504, tất cả `verified: false`.
- DP.135 nay kết thúc cả P.127b và P.127c.
- Schema có thêm danh sách `vehicle_types` và hai trường tuỳ chọn `panels`, `reserved_for`; loader kiểm `reserved_for`.
- Ontology hiện có 53 biển chính và 7 biển phụ.
- Đã dựng lại: tool gán nhãn, ontology browser, đồ thị ontology, báo cáo ontology.

## Vì sao cần

Trong 24 clip subset có giàn biển quy định theo làn hoặc theo loại xe:

| Clip | Biển thấy trên video | Mã QCVN |
| --- | --- | --- |
| 2c55aef7 | Giàn biển ghi 60 / 50 / 50 cho từng làn | P.127b |
| 7129cec7, 688c7015 | Giàn biển 80 / 60 kèm hình loại xe, có P.130 và P.125 bên dưới | P.127c |

Trước khi bổ sung, ontology chỉ có P.127, nên hệ thống không biết số nào áp dụng cho làn hay loại xe nào. Bộ đọc số OCR đọc ra đúng cả 80 lẫn 60 (`docs/reports/11_subset_for_test.md`, mục 10.1), nhưng chưa gán được số cho làn. Detector có lớp "Lane Allocation", được `ontology/unmapped.yaml` ghi ứng viên R.411 / R.412 / R.415.

## Các mã đã thêm (tra trong `docs/refs/QCVN_41_2024_BGTVT.txt`)

| Mã | Tên | Hiệu lực | Căn cứ (dòng trong file văn bản) |
| --- | --- | --- | --- |
| P.127b | Biển ghép tốc độ tối đa cho phép trên từng làn đường | Như P.127: đến nút giao tiếp theo hoặc đến biển hết (Điều 26.8). "Xe chạy trên làn nào phải tuân thủ tốc độ tối đa cho phép trên làn đường đó" | 746, 3009–3017, 26.8 ở 799–802 |
| P.127c | Biển ghép tốc độ tối đa cho phép theo phương tiện, trên từng làn đường | Như trên. "Các loại phương tiện phải đi đúng làn đường và tuân thủ tốc độ tối đa cho phép trên làn đường đó" | 747, 3018–3031 |
| DP.127 | Hết tốc độ tối đa cho phép theo biển ghép | Kết thúc P.127b / P.127c. Trường hợp hết tất cả lệnh cấm thì dùng DP.135 | 3033–3047 |
| R.411 | Hướng đi trên mỗi làn đường phải theo | Hiệu lệnh: có hiệu lực từ vị trí đặt biển (Điều 34.2); qua nút giao phải nhắc lại (34.3). Không cấm rẽ vào ngõ, hẻm, cổng | 962, 3969–3980, 1001–1012 |
| R.412a–h | Làn đường dành riêng cho từng loại xe (ô tô khách, ô tô con, ô tô tải, xe máy, xe buýt, ô tô, xe máy + xe đạp, xe đạp) | Đặt phía trên làn, ở đầu đường theo chiều xe chạy; xe loại khác không được đi vào làn. Riêng R.412e (xe buýt) với vạch nét đứt thì xe khác được đi nhưng phải nhường | 963–970, 3981–4010 |
| R.412i–p | Kết thúc làn đường dành riêng cho từng loại xe | Kết thúc R.412a–h tương ứng | 971–980, 4015–4040 |
| R.415a, R.415b | Biển gộp làn đường theo phương tiện; kết thúc | Hiệu lệnh, Điều 34.2; chỉ áp dụng cho đoạn đường có 2–4 làn cơ giới mỗi hướng | 981, 4055–4085 |
| S.504 | Biển phụ "Làn đường" | Chỉ làn đường chịu hiệu lực của biển báo cấm, biển hiệu lệnh hoặc đèn tín hiệu đặt phía trên | 1165, 4759–4764 |

## Trường trong entry

- **Biển ghép (P.127b, P.127c, R.411, R.415a):** `panels: {per: lane, order: left_to_right, fields: [...]}`. Mỗi ô trên biển ghép, đếm từ trái sang, trở thành một quy định riêng với `lane_scope = [i]`.
- **R.412a–h:** `reserved_for`, là loại xe được đi trong làn dành riêng, lấy từ `vehicle_types: [all, car, coach, bus, truck, motorbike, bicycle]`. Ngữ nghĩa: các loại xe khác không được đi vào làn nằm dưới biển.
- **Kiểu hiệu lực:**
  - P.127b/c dùng `segment`, kết thúc ở nút giao, DP.127, DP.135 hoặc biển cùng họ.
  - R.411 / R.412 / R.415a là biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (34.3). Tạm mô hình bằng `segment` kết thúc ở nút giao hoặc ở biển kết thúc tương ứng; lý do ghi trong `review_notes`.
- **Mâu thuẫn trong văn bản:**
  - Phần thân D.15 ghi biển kết thúc là R.413i–p, còn danh mục và hình vẽ ghi R.412i–p. Đã dùng R.412i–p, theo hình vẽ như quy ước của nhóm.
  - Điều 26.8 ghi biển hết là DP.127d, còn B.27d minh hoạ DP.127a/b/c. Đã gộp thành một mã DP.127.

## Phần hệ thống sẽ làm

1. **Phân làn:** đã có bản đầu dựng làn từ vạch kẻ chiếu xuống mặt đường (`src/verdict/geometry/zone_map.py`: `lane_lines`, `lanes_from_lines`, `lane_index`; quỹ đạo được làm trơn và mặt đường được khớp bằng một mặt phẳng). Bản này cho số làn phía mình, xe mình ở làn nào, và xe khác ở làn nào.
2. **Đọc biển ghép:** tách bảng biển thành từng ô theo cột, đọc số bằng OCR (`scripts/read_speed_crops.py`) và đọc hình loại xe bằng bộ phân loại.
3. **Gán ô với làn:** ô thứ i từ trái sang ứng với làn thứ i, bằng cách chiếu vị trí ô xuống mặt đường hoặc khớp số ô với số làn.
4. **ASP:** quy định có `lane_scope` chỉ áp dụng cho xe đang ở làn đó; quy định có `reserved_for` hoặc `vehicle_scope` chỉ áp dụng cho loại xe tương ứng.

## Còn mở

1. Có đưa P.127b / P.127c vào phạm vi 9 mã của M1 không? Hai biển này cùng họ với P.127 và có trong subset.
2. Kiểm chứng (`verified`) các entry mới với văn bản gốc.
3. Tên lớp "Lane Allocation" của detector ứng với mã nào? Cần xem lại ảnh huấn luyện của lớp này.
