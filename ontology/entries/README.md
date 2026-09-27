# ontology/entries/

Mỗi mã biển một file YAML, đặt tên theo mã (`P.127.yaml`, `S.508.yaml`). `kind` là `main` (biển chính, biển hết cấm, biển hiệu lệnh) hoặc `supplement` (biển phụ). Trường và enum: [`../schema.yaml`](../schema.yaml). Quy trình đối chiếu: [`../README.md`](../README.md#quy-trình-đối-chiếu-một-mục-người-a).

Toàn bộ mục hiện có được soạn nháp từ văn bản QCVN 41:2024 (có trích dẫn), `verified: false`.

## Mẫu biển chính

```yaml
kind: main
code: P.130
group: prohibition
name: Cấm dừng xe và đỗ xe
norm: {deontic: forbidden, action: stop_or_park}
detector_classes: ["No Stopping & No Parking"]   # đúng tên lớp của checkpoint E1
extent:
  kind: segment                 # segment | distance | at_junction | road_entry | area | marker
  start: sign_position          # cộng offset nếu có biển phụ S.502 (Điều 26.1)
  ends_at: [intersection, DP.135, designated_stop_area]
supplements_allowed: [S.501, S.502, S.503, S.505a, S.508, S.509]
observability: {action: observable}   # observable | estimable_with_uncertainty | not_observable
source:
  doc: QCVN 41:2024/BGTVT
  clauses: ["26.8", "B.30 b"]
  pages: [23, 93]
  quote: "B.30 b) Hiệu lực cấm của biển bắt đầu từ vị trí đặt biển đến nơi đường giao nhau hoặc ..."
verified: false
notes: [...]            # thông tin, không cần trả lời
review_notes: [...]     # câu hỏi cho Người A; hiện trong báo cáo ontology mục 11
class_mapping: draft    # lớp detector → mã đoán theo tên lớp; xoá khi đã xem ảnh mẫu
```

Trường thêm khi cần: `params_by_class` (ví dụ `{"Speed limit 50hm/h": {speed_kmh: 50}}`), `family` (biển cùng họ thay thế nhau), `terminates` (với biển hết cấm: danh sách biển bị chấm dứt), `extent.ends_at_other` (điều kiện kết thúc pipeline chưa quan sát được).

## Chọn `extent.kind` cho biển cấm (Điều 26)

| Biển | `extent.kind` | Căn cứ |
| --- | --- | --- |
| P.101–P.120 | `road_entry`, không `ends_at` | Điều 26.3 |
| P.121, P.128 | `distance`: tới hết độ dài S.501 hoặc DP.135 | Điều 26.5 |
| P.123, P.129 | `at_junction`: tại khu vực đặt biển | Điều 26.6 |
| P.124 | `at_junction`: nút giao / chỗ mở dải phân cách | Điều 26.7 |
| P.125, P.126, P.127(a,b,c), P.130, P.131 | `segment`: tới nút giao tiếp giáp hoặc biển hết cấm | Điều 26.8 |
| Giao với ngõ, hẻm, lối vào cơ quan | không kết thúc (sự kiện `minor_access`) | Điều 26.9 |
