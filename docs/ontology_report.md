# Báo cáo ontology QCVN 41:2024

> Sinh tự động bởi `scripts/ontology_report.py` từ `ontology/` (schema v0.3). Không sửa tay; sửa entry rồi chạy lại (`make ontology-report`); CI kiểm file này khớp với ontology. Thiết kế và lý do: [05_thiet_ke_ontology.md](05_thiet_ke_ontology.md).

**Trạng thái đối chiếu:** 0/60 mục đã được Người A đối chiếu với văn bản gốc (`verified: true`). Mục chưa đối chiếu là **bản nháp có trích dẫn**, chưa dùng làm căn cứ cuối.

## 1. Tóm tắt

| Nhóm | Số mục |
| --- | --- |
| Cấm (P) | 28 |
| Hiệu lệnh (R) | 21 |
| Biển phụ (S) | 7 |
| Hết cấm (DP) | 4 |

| Chỉ số | Giá trị |
| --- | --- |
| Biển chính / biển phụ | 53 / 7 |
| Lớp detector (E1, 82 lớp) có mã QCVN | 39/82 |
| Lớp cần tra mã / ngoài phạm vi M1 / không phải biển | 14 / 27 / 2 |
| Tình huống ASP (theo luật / theo rule) | 29 / 19 |
| Kết quả chạy tình huống ASP | chưa chạy (thiếu clingo) |
| Câu hỏi mở cho Người A | 57 |
| Ánh xạ lớp → mã còn là nháp | 16 |

## 2. Điều khoản được mã hoá

Văn bản gốc: Thông tư 51/2024/TT-BGTVT kèm QCVN 41:2024/BGTVT ([docs/refs/](refs/README.md)).

| Điều / mục | Mục ontology dựa vào |
| --- | --- |
| 22.1 | P.103c |
| 23 | S.508 |
| 26.1 | S.502 |
| 26.2 | S.503 |
| 26.3 | P.101, P.102, P.103a, P.104, P.106a, P.107, P.107a, P.117 |
| 26.5 | P.128 |
| 26.6 | P.123a, P.123b |
| 26.7 | P.124a, P.124b, P.124c, P.124d, P.124e |
| 26.8 | DP.127, P.125, P.127, P.127a, P.127b, P.127c, P.130, P.131a, P.131b, P.131c |
| 34.2 | R.411, R.412a, R.412b, R.412c, R.412d, R.412e, R.412f, R.412g, R.412h, R.415a |
| 34.3 | R.411, R.412a, R.412b, R.412c, R.412d, R.412e, R.412f, R.412g, R.412h, R.415a, R.420 |
| B.1 | P.101 |
| B.2 | P.102 |
| B.3 a | P.103a |
| B.3 b | P.103c |
| B.4 | P.104 |
| B.6 a | P.106a |
| B.7 | P.107 |
| B.7a | P.107a |
| B.17 b | P.117 |
| B.23 | P.123a, P.123b |
| B.24 a | P.124a |
| B.24 b | P.124b |
| B.24 c | P.124c |
| B.24 d | P.124d |
| B.24 e | P.124e |
| B.25 c | P.125 |
| B.27 | P.127 |
| B.27a a | P.127a |
| B.27b | P.127b |
| B.27c | P.127c |
| B.27d | DP.127 |
| B.28 b | P.128 |
| B.30 b | P.130 |
| B.31 | P.131a |
| B.31 a | P.131b, P.131c |
| B.33 | DP.133 |
| B.34 b | DP.134, P.127 |
| B.35 b | DP.135 |
| B.37 | P.137 |
| B.39 | P.139 |
| D.13 | R.411 |
| D.14 | R.412a, R.412b, R.412c, R.412d, R.412e, R.412f, R.412g, R.412h |
| D.15 | R.412i, R.412j, R.412k, R.412l, R.412m, R.412n, R.412o, R.412p |
| D.16 | R.415a, R.415b |
| D.17 | R.420 |
| D.18 | R.421 |
| F.1 | S.501 |
| F.2 | S.502 |
| F.3 | S.503 |
| F.4 | S.504 |
| F.5 | S.505a |
| F.10 | S.508 |
| F.11 | S.509 |

## 3. Phạm vi hiệu lực theo loại (tầng 4)

| Loại hiệu lực | Nghĩa (schema.yaml) | Biển |
| --- | --- | --- |
| area | Khu vực bắt đầu từ biển này, kết thúc ở biển kết thúc khu vực; nút giao không cắt khu vực (Phụ lục D.17, Điều 34.3) | R.420 |
| at_junction | Hiệu lực tại nút giao (hoặc chỗ mở dải phân cách) ngay sau biển; hết khi qua nút giao đó (Điều 26.6, 26.7) | P.103c, P.123a, P.123b, P.124a, P.124b, P.124c, P.124d, P.124e, P.137, P.139 |
| distance | Hiệu lực đến hết độ dài ghi trên biển phụ S.501 hoặc đến biển DP.135 (Điều 26.5) | P.128 |
| marker | Biển kết thúc hoặc mốc; tự nó không tạo quy định có phạm vi | DP.127, DP.133, DP.134, DP.135, R.412i, R.412j, R.412k, R.412l, R.412m, R.412n, R.412o, R.412p, R.415b, R.421 |
| road_entry | Cấm đi vào đoạn đường đặt biển; không có phạm vi và không có biển hết cấm (Điều 26.3) | P.101, P.102, P.103a, P.104, P.106a, P.107, P.107a, P.117 |
| segment | Hiệu lực từ vị trí đặt biển đến nơi đường giao nhau tiếp giáp hoặc đến biển hết cấm (Điều 26.8) | P.125, P.127, P.127a, P.127b, P.127c, P.130, P.131a, P.131b, P.131c, R.411, R.412a, R.412b, R.412c, R.412d, R.412e, R.412f, R.412g, R.412h, R.415a |

## 4. Danh mục biển chính

| Mã | Tên | Nhóm | Hiệu lực | Kết thúc tại | Lớp detector | Căn cứ | Đã kiểm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DP.127 | Hết tốc độ tối đa cho phép theo biển ghép | Hết cấm (DP) | marker | — | — | B.27d, 26.8 (tr. 92, 93, 23) | ☐ |
| DP.133 | Hết cấm vượt | Hết cấm (DP) | marker | — | — | B.33 (tr. 95) | ☐ |
| DP.134 | Hết tốc độ tối đa cho phép | Hết cấm (DP) | marker | — | End of 50km/h speed limit | B.34 b (tr. 95) | ☐ |
| DP.135 | Hết tất cả các lệnh cấm | Hết cấm (DP) | marker | — | End of all prohibition | B.35 b (tr. 95) | ☐ |
| P.101 | Đường cấm | Cấm (P) | road_entry | — | — | 26.3, B.1 (tr. 22, 80) | ☐ |
| P.102 | Cấm đi ngược chiều | Cấm (P) | road_entry | — | No Entry | 26.3, B.2 (tr. 22, 80) | ☐ |
| P.103a | Cấm xe ô tô | Cấm (P) | road_entry | — | No Cars | 26.3, B.3 a (tr. 22, 80) | ☐ |
| P.103c | Cấm xe ô tô rẽ trái | Cấm (P) | at_junction | intersection | No left turn for cars | B.3 b, 22.1 (tr. 81, 20) | ☐ |
| P.104 | Cấm xe máy | Cấm (P) | road_entry | — | No Moto | 26.3, B.4 (tr. 22, 81) | ☐ |
| P.106a | Cấm xe ô tô tải | Cấm (P) | road_entry | — | No Trucks | 26.3, B.6 a (tr. 22, 81) | ☐ |
| P.107 | Cấm xe ô tô khách và xe ô tô tải | Cấm (P) | road_entry | — | No Trucks and Bus | 26.3, B.7 (tr. 22, 82) | ☐ |
| P.107a | Cấm xe ô tô khách | Cấm (P) | road_entry | — | No bus | 26.3, B.7a (tr. 22, 82) | ☐ |
| P.117 | Hạn chế chiều cao | Cấm (P) | road_entry | — | Height Limit | 26.3, B.17 b (tr. 22, 85) | ☐ |
| P.123a | Cấm rẽ trái | Cấm (P) | at_junction | intersection | No Left Turn | 26.6, B.23 (tr. 23, 87) | ☐ |
| P.123b | Cấm rẽ phải | Cấm (P) | at_junction | intersection | No Right Turn | 26.6, B.23 (tr. 23, 87) | ☐ |
| P.124a | Cấm quay đầu xe | Cấm (P) | at_junction | intersection (+ chỗ mở dải phân cách (Điều 26.7); vị trí theo biển phụ S.503d (B.24 h)) | No U-Turn | 26.7, B.24 a (tr. 23, 87) | ☐ |
| P.124b | Cấm ô tô quay đầu xe | Cấm (P) | at_junction | intersection (+ chỗ mở dải phân cách (Điều 26.7)) | No U-Turn for Cars | 26.7, B.24 b (tr. 23, 87) | ☐ |
| P.124c | Cấm rẽ trái và quay đầu xe | Cấm (P) | at_junction | intersection (+ chỗ mở dải phân cách (Điều 26.7)) | No U-Turn and No Left Turn | 26.7, B.24 c (tr. 23, 87) | ☐ |
| P.124d | Cấm rẽ phải và quay đầu xe | Cấm (P) | at_junction | intersection (+ chỗ mở dải phân cách (Điều 26.7)) | No U-Turn and No Right Turn | 26.7, B.24 d (tr. 23, 87) | ☐ |
| P.124e | Cấm ô tô rẽ trái và quay đầu xe | Cấm (P) | at_junction | intersection (+ chỗ mở dải phân cách (Điều 26.7)) | No U-Turn and Left Turn for Cars | 26.7, B.24 e (tr. 23, 87) | ☐ |
| P.125 | Cấm vượt | Cấm (P) | segment | intersection, DP.133, DP.135 | No Overtaking | 26.8, B.25 c (tr. 23, 88) | ☐ |
| P.127 | Tốc độ tối đa cho phép | Cấm (P) | segment | intersection, DP.134, DP.135, same_family_sign | Speed limit 10km/h, Speed limit 20km/h, Speed limit 30km/h, Speed limit 40hm/h, Speed limit 50hm/h, Speed limit 60hm/h, Speed limit 70hm/h, Speed limit 80hm/h, Speed limit 90km/h, Speed limit 100km/h, Speed limit 110km/h, Speed limit 120km/h | 26.8, B.27, B.34 b (tr. 23, 89, 95) | ☐ |
| P.127a | Tốc độ tối đa cho phép về ban đêm | Cấm (P) | segment | intersection, R.421, DP.135 | — | 26.8, B.27a a (tr. 23, 91) | ☐ |
| P.127b | Biển ghép tốc độ tối đa cho phép trên từng làn đường | Cấm (P) | segment | intersection, DP.127, DP.135, same_family_sign | — | 26.8, B.27b (tr. 23, 91) | ☐ |
| P.127c | Biển ghép tốc độ tối đa cho phép theo phương tiện, trên từng làn đường | Cấm (P) | segment | intersection, DP.127, DP.135, same_family_sign | — | 26.8, B.27c (tr. 23, 91, 92) | ☐ |
| P.128 | Cấm sử dụng còi | Cấm (P) | distance | DP.135 (+ hết độ dài ghi trên biển phụ S.501) | No Horns | 26.5, B.28 b (tr. 22, 93) | ☐ |
| P.130 | Cấm dừng xe và đỗ xe | Cấm (P) | segment | intersection, DP.135, designated_stop_area | No Stopping & No Parking | 26.8, B.30 b (tr. 23, 93) | ☐ |
| P.131a | Cấm đỗ xe | Cấm (P) | segment | intersection, DP.135, designated_stop_area | No Parking | 26.8, B.31 (tr. 23, 94) | ☐ |
| P.131b | Cấm đỗ xe ngày lẻ | Cấm (P) | segment | intersection, DP.135, designated_stop_area | No Parking on Odd Days | 26.8, B.31 a (tr. 23, 94) | ☐ |
| P.131c | Cấm đỗ xe ngày chẵn | Cấm (P) | segment | intersection, DP.135, designated_stop_area | No Parking on Even Days | 26.8, B.31 a (tr. 23, 94) | ☐ |
| P.137 | Cấm rẽ trái, rẽ phải | Cấm (P) | at_junction | intersection | No Left or Right Turn | B.37 (tr. 96) | ☐ |
| P.139 | Cấm đi thẳng, rẽ phải | Cấm (P) | at_junction | intersection | No Straight and Right Turn | B.39 (tr. 96, 97) | ☐ |
| R.411 | Hướng đi trên mỗi làn đường phải theo | Hiệu lệnh (R) | segment | intersection | — | D.13, 34.2, 34.3 (tr. 123, 28) | ☐ |
| R.412a | Làn đường dành cho xe ô tô khách | Hiệu lệnh (R) | segment | intersection, R.412i | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412b | Làn đường dành cho xe ô tô con | Hiệu lệnh (R) | segment | intersection, R.412j | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412c | Làn đường dành cho xe ô tô tải | Hiệu lệnh (R) | segment | intersection, R.412k | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412d | Làn đường dành cho xe máy | Hiệu lệnh (R) | segment | intersection, R.412l | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412e | Làn đường dành cho xe buýt | Hiệu lệnh (R) | segment | intersection, R.412m | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412f | Làn đường dành cho xe ô tô | Hiệu lệnh (R) | segment | intersection, R.412n | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412g | Làn đường dành cho xe máy và xe đạp | Hiệu lệnh (R) | segment | intersection, R.412o | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412h | Làn đường dành cho xe đạp | Hiệu lệnh (R) | segment | intersection, R.412p | — | D.14, 34.2, 34.3 (tr. 123, 124, 28) | ☐ |
| R.412i | Kết thúc làn đường dành cho xe ô tô khách | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412j | Kết thúc làn đường dành cho xe ô tô con | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412k | Kết thúc làn đường dành cho xe ô tô tải | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412l | Kết thúc làn đường dành cho xe máy | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412m | Kết thúc làn đường dành cho xe buýt | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412n | Kết thúc làn đường dành cho xe ô tô | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412o | Kết thúc làn đường dành cho xe máy và xe đạp | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.412p | Kết thúc làn đường dành cho xe đạp | Hiệu lệnh (R) | marker | — | — | D.15 (tr. 125) | ☐ |
| R.415a | Biển gộp làn đường theo phương tiện | Hiệu lệnh (R) | segment | intersection, R.415b | — | D.16, 34.2, 34.3 (tr. 126, 127, 28) | ☐ |
| R.415b | Kết thúc làn đường theo phương tiện | Hiệu lệnh (R) | marker | — | — | D.16 (tr. 126) | ☐ |
| R.420 | Bắt đầu khu đông dân cư | Hiệu lệnh (R) | area | R.421 | Residential area | D.17, 34.3 (tr. 127, 28) | ☐ |
| R.421 | Hết khu đông dân cư | Hiệu lệnh (R) | marker | — | sparsely populated area | D.18 (tr. 127) | ☐ |

## 5. Ma trận kết thúc zone

Ô ✓: sự kiện ở cột kết thúc được biển ở hàng. `minor_access` (giao với ngõ, hẻm, lối vào cơ quan) không bao giờ kết thúc lệnh cấm (Điều 26.9), nên không có cột.

| Biển | intersection | same_family_sign | designated_stop_area | DP.127 | DP.133 | DP.134 | DP.135 | R.412i | R.412j | R.412k | R.412l | R.412m | R.412n | R.412o | R.412p | R.415b | R.421 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P.103c | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.123a | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.123b | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.124a | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.124b | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.124c | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.124d | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.124e | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.125 | ✓ |  |  |  | ✓ |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.127 | ✓ | ✓ |  |  |  | ✓ | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.127a | ✓ |  |  |  |  |  | ✓ |  |  |  |  |  |  |  |  |  | ✓ |
| P.127b | ✓ | ✓ |  | ✓ |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.127c | ✓ | ✓ |  | ✓ |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.128 |  |  |  |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.130 | ✓ |  | ✓ |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.131a | ✓ |  | ✓ |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.131b | ✓ |  | ✓ |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.131c | ✓ |  | ✓ |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |  |
| P.137 | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| P.139 | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| R.411 | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| R.412a | ✓ |  |  |  |  |  |  | ✓ |  |  |  |  |  |  |  |  |  |
| R.412b | ✓ |  |  |  |  |  |  |  | ✓ |  |  |  |  |  |  |  |  |
| R.412c | ✓ |  |  |  |  |  |  |  |  | ✓ |  |  |  |  |  |  |  |
| R.412d | ✓ |  |  |  |  |  |  |  |  |  | ✓ |  |  |  |  |  |  |
| R.412e | ✓ |  |  |  |  |  |  |  |  |  |  | ✓ |  |  |  |  |  |
| R.412f | ✓ |  |  |  |  |  |  |  |  |  |  |  | ✓ |  |  |  |  |
| R.412g | ✓ |  |  |  |  |  |  |  |  |  |  |  |  | ✓ |  |  |  |
| R.412h | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  | ✓ |  |  |
| R.415a | ✓ |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✓ |  |
| R.420 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ✓ |

| Biển kết thúc | Chấm dứt hiệu lực của | Căn cứ |
| --- | --- | --- |
| DP.127 | P.127b, P.127c | B.27d, 26.8 (tr. 92, 93, 23) |
| DP.133 | P.125, P.126 | B.33 (tr. 95) |
| DP.134 | P.127 | B.34 b (tr. 95) |
| DP.135 | P.121, P.125, P.126, P.127, P.127a, P.127b, P.127c, P.128, P.130, P.131a, P.131b, P.131c | B.35 b (tr. 95) |
| R.412i | R.412a | D.15 (tr. 125) |
| R.412j | R.412b | D.15 (tr. 125) |
| R.412k | R.412c | D.15 (tr. 125) |
| R.412l | R.412d | D.15 (tr. 125) |
| R.412m | R.412e | D.15 (tr. 125) |
| R.412n | R.412f | D.15 (tr. 125) |
| R.412o | R.412g | D.15 (tr. 125) |
| R.412p | R.412h | D.15 (tr. 125) |
| R.415b | R.415a | D.16 (tr. 126) |
| R.421 | R.420, P.127a | D.18 (tr. 127) |

## 6. Biển phụ (tầng 3)

| Mã | Tên | Sửa trường | Kiểu giá trị | Đọc bằng | Số biển chính dùng | Căn cứ | Đã kiểm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S.501 | Phạm vi tác dụng của biển | extent_length_m | distance_m | ocr | 10 | F.1 (tr. 151) | ☐ |
| S.502 | Khoảng cách đến đối tượng báo hiệu | start_offset_m | distance_m | ocr | 28 | 26.1, F.2 (tr. 22, 151) | ☐ |
| S.503 | Hướng tác dụng của biển | direction | direction | classifier | 25 | 26.2, F.3 (tr. 22, 151) | ☐ |
| S.504 | Làn đường | lane_scope | lane_list | classifier | 9 | F.4 (tr. 152) | ☐ |
| S.505a | Loại xe | vehicle_scope | vehicle_list | classifier | 25 | F.5 (tr. 152) | ☐ |
| S.508 | Biểu thị thời gian | time_window | time_range | ocr | 28 | 23, F.10 (tr. 22, 154) | ☐ |
| S.509 | Thuyết minh biển chính | explanation | free_text | ocr | 7 | F.11 (tr. 154) | ☐ |

## 7. Khả năng kiểm chứng từ camera hành trình

Kết quả riêng của ontology: quy định nào kiểm được bằng video RGB, quy định nào hệ thống luôn phải abstain.

| Mức | Nghĩa | Số biển | Biển |
| --- | --- | --- | --- |
| observable | Quan sát được từ camera | 9 | P.101, P.103a, P.104, P.106a, P.107, P.107a, P.123a, P.130, R.420 |
| estimable_with_uncertainty | Ước lượng được, có bất định | 28 | P.102, P.103c, P.123b, P.124a, P.124b, P.124c, P.124d, P.124e, P.125, P.127, P.127a, P.127b, P.127c, P.131a, P.131b, P.131c, P.137, P.139, R.411, R.412a, R.412b, R.412c, R.412d, R.412e, R.412f, R.412g, R.412h, R.415a |
| not_observable | Không kiểm chứng được từ camera (luôn abstain) | 2 | P.117, P.128 |

## 8. Phủ lớp detector

**39/82** lớp có mã QCVN.

| Lớp detector | Mã |
| --- | --- |
| No Entry | P.102 |
| Speed limit 40hm/h | P.127 |
| No Trucks and Bus | P.107 |
| No Trucks | P.106a |
| No Cars | P.103a |
| Speed limit 60hm/h | P.127 |
| No Moto | P.104 |
| Height Limit | P.117 |
| No Horns | P.128 |
| No Left Turn | P.123a |
| No Right Turn | P.123b |
| No U-Turn | P.124a |
| No U-Turn and No Left Turn | P.124c |
| No U-Turn and No Right Turn | P.124d |
| No Stopping & No Parking | P.130 |
| No Parking | P.131a |
| No Straight and Right Turn | P.139 |
| No Left or Right Turn | P.137 |
| Speed limit 50hm/h | P.127 |
| Speed limit 70hm/h | P.127 |
| Speed limit 80hm/h | P.127 |
| No U-Turn for Cars | P.124b |
| No bus | P.107a |
| No Overtaking | P.125 |
| End of all prohibition | DP.135 |
| Speed limit 10km/h | P.127 |
| Speed limit 100km/h | P.127 |
| Speed limit 110km/h | P.127 |
| Speed limit 120km/h | P.127 |
| Speed limit 20km/h | P.127 |
| Speed limit 30km/h | P.127 |
| Speed limit 90km/h | P.127 |
| No Parking on Odd Days | P.131b |
| No Parking on Even Days | P.131c |
| No U-Turn and Left Turn for Cars | P.124e |
| No left turn for cars | P.103c |
| End of 50km/h speed limit | DP.134 |
| Residential area | R.420 |
| sparsely populated area | R.421 |

Lớp cần tra mã (`ontology/unmapped.yaml`, Người A quyết định):

| Lớp | Nhóm đoán | Mã ứng viên | Ghi chú |
| --- | --- | --- | --- |
| No Two or Three-wheeled Vehicles | prohibition | P.111b, P.111c, P.104 | không trùng tên biển nào ở Điều 22.1 |
| No Moto Turn Left | prohibition | — | Điều 22.1 không có biển 'cấm xe máy rẽ'. classid.csv ghi tiếng Việt 'Cấm xe máy rẻ phải' (ngược tên tiếng Anh); ảnh mẫu mờ: xe máy + mũi tên rẽ. Có thể là biển của QCVN cũ; A xem ảnh rõ hơn |
| Turn Right Only | mandatory | R.302a, R.302b, R.307 | biển hiệu lệnh hướng đi; A tra Phụ lục D |
| Turn Left | mandatory | — | Phụ lục D (hướng đi phải theo) |
| Turn Right | mandatory | — | Phụ lục D (hướng đi phải theo) |
| Keep left | mandatory | R.302b | Phụ lục D |
| One way street | information | I.407a | B.2 b nhắc I.407a cho chiều thuận của đường một chiều |
| Roundabout | mandatory | R.303 | Phụ lục D |
| Stop | mandatory | R.122 | F.8 b nhắc R.122 (dừng lại) |
| Lane Allocation | mandatory | R.411, R.412, R.415 | biển làn đường; có zone theo Điều 34.2 |
| Pedestrian Lane | mandatory | — | Phụ lục D |
| U-Turn Area | information | — | Phụ lục E |
| Dual carriageway | information | — | Phụ lục E |
| Low Clearance | warning | W.239b | B.17 d nhắc W.239b đi kèm P.117 |

Ngoài phạm vi M1 (biển không có zone): Danger, Slown Down, Double curve first to right, Obstacle on the Road, Traffic light ahead, Sharp Left Turn, Sharp Right Turn, Intersection with a Minor Road, Intersection with Equal Roads, Intersection with a Priority Road, Narrow Road Left Side, Narrow Road Right Side, Narrow road both sides, Speed Bump, Level Crossing with Barriers, Children Crossing, Pedestrian Crossing, Road Work Ahead, Accident area, Steep ascent, Narrow bridge, Uneven road, Slippery Road, Road with Surveillance Camera, Parking, Bus Stop, Hospital.
Không phải biển QCVN 41 (đèn, xử lý ở module riêng): Green Light, Red Light.

## 9. Tần suất trên dữ liệu thật

Chưa có file kết quả lọc; chạy `scripts/scope_filter_roadbuddy.py` rồi truyền `--scope-manifest`. Kết quả gần nhất ghi trong [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md#lọc-roadbuddy-theo-scope-ontology-27092026).

## 10. Kiểm chứng bằng ASP

`legal/` chạy cùng fact biên dịch từ ontology nên hỏng nếu ontology sai luật; `cases/` kiểm rule `zone.lp` và `priority.lp` với fact tự khai.

| Loại | Tình huống | Căn cứ / mô tả | Kỳ vọng | Kết quả |
| --- | --- | --- | --- | --- |
| legal | L01_speed_ends_at_dp134 | QCVN 41:2024 Phụ lục B.34 b (tr. 95) - DP.134 ends P.127 | zone(r1,1000,4000) | — |
| legal | L02_speed_not_ended_by_dp133 | QCVN 41:2024 Phụ lục B.33 (tr. 95) - DP.133 only ends P.125 and P.126 | abstain(r1,end_type_not_allowed) | — |
| legal | L03_alley_does_not_end_parking_ban | QCVN 41:2024 Điều 26.9 (tr. 23) - junctions with alleys/driveways do not end a prohibition | abstain(r1,end_type_not_allowed); zone(r2,1000,3000) | — |
| legal | L04_road_entry_has_no_end | QCVN 41:2024 Điều 26.3 (tr. 22) - P.101..P.120 have no scope and no end sign | abstain(r1,end_type_not_allowed); zone_open(r2,1000) | — |
| legal | L05_night_speed_ends_at_r421 | QCVN 41:2024 Điều 26.8 + Phụ lục B.27a a (tr. 23, 91) - P.127a ends at the EARLIEST of the next junction, R.421, DP.135 | abstain(r1,earlier_valid_event_skipped) | — |
| legal | L06_dp135_ends_no_overtaking | QCVN 41:2024 Phụ lục B.25 c, B.35 b (tr. 88, 95) - DP.135 ends P.125 | zone(r1,1000,2500) | — |
| legal | L07_turn_ban_not_ended_by_dp135 | QCVN 41:2024 Điều 26.6, Phụ lục B.35 b (tr. 23, 95) - P.123 acts at its junction; DP.135 lists P.121, P.125-P.131 only | abstain(r1,end_type_not_allowed) | — |
| legal | L08_night_speed_ends_at_junction | QCVN 41:2024 Điều 26.8 (tr. 23) - P.127(a,b,c) ends at the next adjoining junction | zone(r1,0,1500); abstain(r2,end_type_not_allowed) | — |
| legal | L09_horn_ban_ends_after_s501_length | QCVN 41:2024 Điều 26.5, Phụ lục B.28 b (tr. 22, 93) - P.128 applies over the S.501 length | zone(r1,1000,4000) | — |
| legal | L10_horn_ban_dp135_before_length | QCVN 41:2024 Điều 26.5 (tr. 22) - S.501 length or DP.135, whichever comes first, ends P.128 | abstain(r1,earlier_valid_event_skipped); zone(r2,1000,2000) | — |
| legal | L11_horn_ban_not_ended_by_junction | QCVN 41:2024 Điều 26.5 (tr. 22) - P.128 ends by the S.501 length or DP.135, not at a junction | zone(r1,1000,4000) | — |
| legal | L12_road_entry_takes_no_length | QCVN 41:2024 Điều 26.3 (tr. 22) - P.101..P.120 have no scope, so no S.501 length | abstain(r1,length_not_allowed) | — |
| legal | L13_dp135_is_not_a_regulation | QCVN 41:2024 Phụ lục B.35 (tr. 95) - DP.135 ends other prohibitions, it has no zone itself | abstain(r1,sign_has_no_zone) | — |
| legal | L14_r421_is_not_a_regulation | QCVN 41:2024 Phụ lục D.18 (tr. 127) - R.421 marks the end of the urban area | abstain(r1,sign_has_no_zone) | — |
| legal | L15_urban_area_ends_at_r421 | QCVN 41:2024 Phụ lục D.17 c (tr. 127) - the urban area runs from R.420 to R.421 | zone(r1,0,9000) | — |
| legal | L16_urban_area_not_cut_by_junctions | QCVN 41:2024 Điều 34.3, Phụ lục D.17 (tr. 28, 127) - junctions do not end R.420 | abstain(r1,end_type_not_allowed); zone(r2,0,9000) | — |
| legal | L17_u_turn_ban_at_junction | QCVN 41:2024 Điều 26.7 (tr. 23) - P.124 acts at the junction | zone(r1,1000,1300) | — |
| legal | L18_u_turn_ban_not_ended_by_dp135 | QCVN 41:2024 Điều 26.7, Phụ lục B.35 b (tr. 23, 95) - DP.135 does not list P.124 | abstain(r1,end_type_not_allowed) | — |
| legal | L19_odd_day_parking_ends_at_stop_area | QCVN 41:2024 Phụ lục B.31 b -> B.30 b (tr. 93-94) - ends at a designated stopping/parking place | zone(r1,1000,2200) | — |
| legal | L20_no_stopping_ends_at_dp135 | QCVN 41:2024 Phụ lục B.30 b (tr. 93) - P.130 ends at DP.135 | zone(r1,1000,2600) | — |
| legal | L21_no_stopping_junction_before_dp135 | QCVN 41:2024 Điều 26.8 (tr. 23) - a confident junction before DP.135 ends P.130 first | abstain(r1,earlier_valid_event_skipped) | — |
| legal | L22_speed_limit_replaced_by_new_speed_sign | QCVN 41:2024 Phụ lục B.27 e (tr. 89) - a new speed sign replaces the old value (inferred, docs/07) | zone(r1,1000,2500) | — |
| legal | L23_no_overtaking_not_ended_by_dp134 | QCVN 41:2024 Phụ lục B.34 b (tr. 95) - DP.134 only ends P.127 | abstain(r1,end_type_not_allowed) | — |
| legal | L24_speed_limit_ends_at_dp135 | QCVN 41:2024 Phụ lục B.35 b (tr. 95) - DP.135 ends P.125..P.131, including P.127 | zone(r1,1000,3000) | — |
| legal | L25_height_limit_is_open | QCVN 41:2024 Điều 26.3 (tr. 22) - P.117 has no scope and no end sign | zone_open(r1,1000) | — |
| legal | L26_truck_ban_not_ended_by_junction | QCVN 41:2024 Điều 26.3 (tr. 22) - P.106a has no end, a junction does not end it | abstain(r1,end_type_not_allowed) | — |
| legal | L27_offset_start_ignores_events_before_it | QCVN 41:2024 Điều 26.1 (tr. 22) - with S.502 the ban starts at the written distance (sign 100 m + 50 m) | zone(r1,1500,3000) | — |
| legal | L28_car_left_turn_ban_at_junction | QCVN 41:2024 Phụ lục B.3 b (tr. 81) - P.103c "Cấm xe ô tô rẽ trái" acts at the junction | zone(r1,1000,1250) | — |
| legal | L29_speed_length_but_junction_first | QCVN 41:2024 Điều 26.8, Phụ lục F.1 (tr. 23, 151) - the S.501 length is an upper bound; an earlier junction ends P.127 | abstain(r1,earlier_valid_event_skipped); zone(r2,1000,3000) | — |
| rule | 01_intersection_basic | Sign at s=100m, intersection at s=250m, MLLM picks the intersection. | zone(r1,1000,2500); zone_end_event(r1,e1) | — |
| rule | 02_skipped_earlier_event | MLLM picks the end sign at 250m but skips a confident intersection at 180m. | abstain(r1,earlier_valid_event_skipped) | — |
| rule | 03_low_conf_alley_ignored | A low-confidence "intersection" at 180m (e.g. a small alley) does not block | zone(r1,1000,2500) | — |
| rule | 04_end_type_not_allowed | R.421 is not an allowed end type for P.123a. | abstain(r1,end_type_not_allowed) | — |
| rule | 05_open_zone | No valid end event before the video ends: the zone stays open. | zone_open(r1,1000) | — |
| rule | 06_open_but_end_observed | MLLM says "open" although a confident valid end event exists. | abstain(r1,open_but_valid_end_observed) | — |
| rule | 07_priority_officer_over_sign | Điều 4.1: a traffic officer's instruction prevails over a sign at the same place. | prevails(off1,sg1); suppressed(sg1) | — |
| rule | 08_priority_temporary_sign | Điều 4.2: a temporary sign prevails over a fixed sign with a different meaning. | prevails(tmp,fix) | — |
| rule | 09_priority_p127_inside_night_limit | Phụ lục B.27a b: inside the range of P.127a, a P.127 sign governs. | prevails(day,night); effective(day) | — |
| rule | 10_length_basic | End by the S.501 length: sign at 100 m, S.501 "300 m" -> zone [100, 400]. | zone(r1,1000,4000) | — |
| rule | 11_length_skipped_by_earlier_end | A confident DP.135 at 200 m comes before the S.501 end (400 m): choosing "length" skips it. | abstain(r1,earlier_valid_event_skipped) | — |
| rule | 12_length_unknown | "length" chosen but the IR gives no length. | abstain(r1,length_unknown) | — |
| rule | 13_length_not_allowed | "length" for a sign that takes no S.501 (no supp_allowed fact). | abstain(r1,length_not_allowed) | — |
| rule | 14_marker_is_not_a_regulation | An end sign (marker) taken as the regulation: no zone, abstain. | abstain(r1,sign_has_no_zone) | — |
| rule | 15_open_but_length_ends_in_clip | "open" chosen, but the S.501 length (300 m from 100 m = 400 m) ends before the clip (600 m). | abstain(r1,open_but_length_ends_in_clip) | — |
| rule | 16_priority_officer_over_traffic_light | Điều 4.1: officer > traffic light > sign. | prevails(o,l); prevails(l,s) | — |
| rule | 17_priority_two_temporary_no_winner | Điều 4.2 only ranks temporary over fixed: two temporary signs of the same kind give no winner, | prevails(t1,fx) | — |
| rule | 18_priority_speed_inside_urban_area_scoped | Phụ lục D.17 d: inside R.420, P.127 governs the speed only; R.420 stays effective. | prevails_on(sp,urban,speed); effective(urban); effective(sp) | — |
| rule | 19_priority_open_zones_overlap | Two open zones overlap: P.127 (open) inside P.127a (open) still prevails (B.27a b). | prevails(day,night); effective(day) | — |

## 11. Câu hỏi mở cho Người A

Lấy từ trường `review_notes` của từng entry. Trả lời xong thì sửa entry, xoá ghi chú, đổi `verified: true`.

- **DP.127**
  - Hình B.27d có ba dạng DP.127a/b/c; Điều 26.8 ghi DP.127d. Gộp thành một mã DP.127.
- **DP.133**
  - Checkpoint E1 không có lớp riêng cho DP.133 (A đã ghi).
- **DP.134**
  - Checkpoint chỉ có lớp cho mốc 50 km/h.
  - Sau DP.134 áp dụng tốc độ mặc định theo Luật → cần fact giới hạn mặc định (tầng 6).
- **P.101**
  - Checkpoint E1 không có lớp riêng cho P.101 (A đã ghi).
  - Trước đây ends_at = [intersection, DP.135, same_family_sign]; Điều 26.3 nói P.101–P.120 không có phạm vi và không có biển hết cấm, nên đổi sang extent.kind road_entry. A xác nhận.
- **P.102**
  - Đổi ends_at cũ sang road_entry theo Điều 26.3; A xác nhận.
- **P.103a**
  - Quan sát được vì biết loại xe của chính xe ghi hình (ô tô).
- **P.103c**
  - ĐÃ KIỂM (27/09): P.103c = CẤM Ô TÔ RẼ TRÁI. Điều 22.1 (tr. 20) liệt kê 'P.103(b,c): Cấm xe ô tô rẽ trái; Cấm xe ô tô rẽ phải' theo thứ tự ngược, nhưng lời văn B.3 b và Hình B.3 (tr. 81) vẽ P.103b mũi tên rẽ PHẢI, P.103c mũi tên rẽ TRÁI → theo hình vẽ.
  - Lớp 74 'No left turn for cars' (classid.csv: 'Cấm ô tô rẻ trái'): 10/12 ảnh mẫu là mũi tên rẽ trái (P.103c); 1 cảnh (2 ảnh augment) là mũi tên rẽ phải (P.103b) bị gán nhầm vào lớp này → nhiễu nhãn; P.103b không có lớp riêng. Nhiều mẫu có biển phụ S.508 '6:00-22:00'.
  - P.103 nằm trong khoảng P.101-P.120 của Điều 26.3 (không phạm vi) nhưng là biển cấm rẽ nên để at_junction; A quyết định.
- **P.106a**
  - Lớp 'No Trucks' có thể gồm cả P.106b (có số tấn); A kiểm ảnh mẫu.
- **P.107a**
  - ĐÃ KIỂM (27/09): lớp 44 'No bus' (classid.csv: 'Cấm xe buýt') = P.107a. Hình B.7a vẽ đúng biểu tượng xe buýt gạch chéo; ảnh mẫu dataset là biển này kèm biển phụ 'CẤM XE Ô TÔ > 16 CHỖ' (đúng cách dùng ở B.7a b). Tên lớp theo hình vẽ; về luật P.107a cấm ô tô khách, KHÔNG cấm xe buýt.
  - Ý nghĩa cho pipeline: biển phụ số chỗ ngồi thu hẹp vehicle_scope; xe ghi hình (ô tô con) thường không thuộc phạm vi cấm.
- **P.117**
  - Không kiểm chứng được từ camera: cần chiều cao xe → vi phạm luôn abstain (ví dụ cho bảng khả năng kiểm chứng).
- **P.123a**
  - Trước đây ends_at = [intersection, DP.135, same_family_sign]; theo Điều 26.6 biển có hiệu lực tại khu vực đặt biển (nút giao), DP.135 không áp cho P.123 (B.35 b chỉ nêu P.121, P.125-P.131). A xác nhận.
  - Observability để 'observable' như A đã đặt; thực tế cần quỹ đạo rẽ nhiều frame (estimable?).
- **P.125**
  - Bỏ same_family_sign khỏi ends_at: Điều 26.8 không nêu; biển nhắc lại chỉ kéo dài lệnh cấm.
  - B.25 c viết 'P.133', 'P.135' (thiếu chữ D) — lỗi đánh máy trong văn bản, hiểu là DP.133, DP.135.
- **P.127**
  - ĐÃ KIỂM (27/09): GIỮ same_family_sign. Điều 26.8 không liệt kê, nhưng B.27 e (tr. 89) yêu cầu 'đặt biển tốc độ tối đa trung gian' với đoạn chuyển tiếp tối thiểu 150-250 m khi hạ tốc độ — chỉ có nghĩa nếu biển P.127 mới thay giá trị cũ từ vị trí đặt biển. Là suy luận (inferred), không phải quy định trực tiếp. A review.
  - S.509 'Lối vào/Lối ra' dùng với P.127 ở đoạn nhập/tách làn (B.27 i).
- **P.127a**
  - Không có lớp detector (checkpoint không có biển tốc độ ban đêm).
  - ĐÃ KIỂM (27/09): Điều 26.8 gọi đích danh P.127(a,b,c) hết ở nút giao tiếp giáp; B.27a nói biển 'chỉ có hiệu lực ... trong phạm vi ... đến R.421' — đó là giới hạn trên. Đọc chung không mâu thuẫn: hết ở điểm SỚM NHẤT trong {nút giao, R.421, DP.135}. Đã thêm 'intersection'. A review.
  - Trong phạm vi P.127a, gặp P.127 thì theo P.127 (B.27a b) → quy tắc ưu tiên cho priority.lp.
- **P.127b**
  - Điều 26.8 ghi biển hết là DP.127d, còn B.27d minh hoạ DP.127a/b/c: dùng một mã DP.127.
- **P.128**
  - Không kiểm chứng được: video chỉ có hình, không có âm thanh.
- **P.130**
  - Biển phụ S.503d/f chỉ vị trí kết thúc/bắt đầu (B.30 b); S.508 khi cấm theo giờ (B.30 c).
  - Chỗ mở dải phân cách cho quay đầu trong phạm vi biển → phải đặt biển nhắc lại (B.30 d).
- **P.131b**
  - Cần ngày ghi hình (metadata video) để kiểm.
- **P.131c**
  - Cần ngày ghi hình (metadata video) để kiểm.
- **P.137**
  - Điều 26 không nêu P.136-P.139; at_junction suy từ 'đặt ở vị trí ngay trước nút giao' (B.37).
- **P.139**
  - Điều 26 không nêu P.136-P.139; at_junction suy từ B.39.
- **R.411**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412a**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412b**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412c**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412d**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412e**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412f**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412g**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412h**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
- **R.412i**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412j**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412k**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412l**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412m**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412n**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412o**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.412p**
  - Văn bản D.15 ghi mã R.413i-p, còn danh mục (dòng 971-980) và chú thích Hình D.16 ghi R.412i-p. Theo danh mục và hình vẽ: dùng R.412i-p.
- **R.415a**
  - Biển hiệu lệnh: hiệu lực từ vị trí đặt biển (Điều 34.2) và phải nhắc lại sau nút giao (Điều 34.3), nên mô hình hoá bằng extent segment kết thúc ở nút giao; Điều 26 (biển cấm) không áp dụng trực tiếp.
  - Danh mục chỉ ghi R.415; văn bản D.16 tách R.415a (gộp làn) và R.415b (kết thúc).
- **R.420**
  - ĐÃ KIỂM (27/09): lớp 79 'Residential area' (classid.csv: 'Khu dân cư'); ảnh mẫu là biển nền xanh, hình thành phố trắng = Hình D.19 R.420.
  - Nút giao không kết thúc R.420 (Điều 34.3 loại R.420, R.421 khỏi quy tắc nhắc lại sau nút giao).
  - Trong R.420 gặp P.127 thì theo P.127 (D.17 d) → quy tắc ưu tiên.
- **R.421**
  - ĐÃ KIỂM (27/09): lớp 80 'sparsely populated area' (classid.csv: 'Khu ít dân cư'); ảnh mẫu là hình thành phố có vạch đỏ chéo = Hình D.20 R.421 'Hết khu đông dân cư'.
- **S.503**
  - S.503d = vị trí kết thúc, S.503f = vị trí bắt đầu cấm (B.30 b); cần phân loại a-f bằng hình.
- **S.508**
  - Ngữ pháp OCR đọc đủ 4 dạng của F.10: khung giờ (kể cả qua đêm), thứ trong tuần (ISO 1 = Thứ 2), ngày chẵn/lẻ, thời gian tối thiểu '> N phút' (docs/reports/04_ngu_phap_s508.md). A kiểm với ảnh thật.

- **Ánh xạ lớp detector → mã đang là nháp** (đoán theo tên lớp), cần xem ảnh mẫu của lớp: P.103a, P.104, P.106a, P.107, P.117, P.123b, P.124a, P.124b, P.124c, P.124d, P.124e, P.128, P.131b, P.131c, P.137, P.139.

## 12. Giới hạn hiện tại

- 60 mục chưa được đối chiếu thủ công; trích dẫn do bản nháp tự động soạn từ văn bản.
- Nhóm biển nguy hiểm (W) và chỉ dẫn (I) chưa đưa vào vì không tạo zone trong M1.
- Giới hạn tốc độ mặc định khi hết biển (Luật Trật tự, an toàn giao thông đường bộ) chưa mã hoá.
- `same_family_sign` (biển cùng họ thay biển cũ) là giả định mô hình, chưa có điều khoản trực tiếp.
