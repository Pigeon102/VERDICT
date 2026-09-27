# ontology/entries/

Mỗi mã biển một file YAML, đặt tên theo mã (`P.127.yaml`, `S.508.yaml`). Loại mục (`kind`) là `main` (biển chính, biển hết cấm, biển hiệu lệnh) hoặc `supplement` (biển phụ). Trường bắt buộc xem `../schema.yaml`.

Các file hiện có là **mẫu để minh hoạ cấu trúc**, đang để `verified: false` và `source: TODO`. Nội dung luật (đặc biệt `extent.ends_at`) phải được Người A đối chiếu văn bản QCVN 41:2024 rồi mới đổi `verified: true`.

Mẫu biển chính:

```yaml
kind: main
code: P.123a
group: prohibition
name: "Cấm rẽ trái"
norm: {deontic: forbidden, action: turn_left}
detector_classes: []              # tên lớp đúng như trong classid.csv của dataset
extent:
  start: sign_position            # cộng offset nếu có biển phụ S.502
  ends_at: [intersection, DP.135, same_family_sign]
supplements_allowed: [S.502, S.505a, S.508]
observability: {action: observable}
source: "QCVN 41:2024, <điều/mục>"
verified: false
```
