# Ghi chú bàn giao cho Người A (27/09/2026)

Tóm tắt những gì đã thay đổi trong ontology và phần dữ liệu **kể từ commit của bạn `fcc0437`** ("ontology: add scope batch …"), để bạn biết cái gì đã khác trước khi làm tiếp. Các commit liên quan, theo thứ tự: `3255fde`, `2533e1b`, `a57cba3`, `185a2bb`, `ec5d9dc`.

## 0. Làm ngay trước khi sửa gì

```bash
git pull origin main                 # entry của bạn đã được viết lại, sửa trên bản cũ sẽ xung đột
pip install -e ".[dev]"              # nếu chưa cài
python -m pytest -q                  # phải pass (skip nếu máy không có clingo / OpenCV)
make refs                            # tải PDF QCVN 41:2024 vào docs/refs/ (không nằm trong git)
make ontology-report                 # sinh docs/ontology_report.md (trạng thái + câu hỏi mở)
```

Máy không có `make` thì chạy lệnh tương ứng trong `Makefile`.

## 1. Tóm tắt

| Trước (`fcc0437`) | Bây giờ |
| --- | --- |
| Chưa có văn bản QCVN, `source: TODO` | Có văn bản gốc chính thức ([docs/refs/](refs/README.md)); mọi mục có trích dẫn **điều khoản + trang + câu trích** |
| 14 mục (10 biển chính, 4 biển phụ) | **37 mục** (31 biển chính, 6 biển phụ); không xoá mục nào của bạn |
| 19/82 lớp detector có mã | **39/82** lớp có mã; 43 lớp còn lại được giải thích trong `ontology/unmapped.yaml` |
| Mọi biển cấm dùng chung `ends_at: [intersection, DP.135, same_family_sign]` | Phạm vi hiệu lực theo **Điều 26** qua trường mới `extent.kind`; 6 biển của bạn đổi `ends_at` (mục 3) |
| Schema v0.1 | Schema **v0.2**: `extent.kind`, `terminates`, `family`, `params_by_class`, `source` có cấu trúc, `review_notes`, sự kiện `minor_access` |
| `priority.lp` trống, 6 test ASP | `priority.lp` theo Điều 4 + 3 test; **8 test luật** chạy cùng ontology thật (`asp/tests/legal/`) |
| — | Báo cáo ontology tự sinh: [ontology_report.md](ontology_report.md) |

**Mọi mục vẫn `verified: false`.** Bản nháp được soạn từ văn bản; việc đối chiếu và quyết định cuối cùng vẫn là của bạn.

## 2. Schema v0.2 (`ontology/schema.yaml`) — bạn cần biết khi viết entry

| Trường | Bắt buộc? | Ý nghĩa | Căn cứ |
| --- | --- | --- | --- |
| `extent.kind` | Có (biển chính) | `segment` tới nút giao tiếp giáp / biển hết cấm; `distance` theo S.501; `at_junction` tại nút giao nơi đặt biển; `road_entry` cấm đi vào đường, **không có `ends_at`**; `area` giữa hai biển (R.420…R.421); `marker` biển kết thúc/mốc | Điều 26.3–26.8, D.17 |
| `terminates` | Với biển hết cấm | Danh sách biển mà nó chấm dứt; **phải khớp hai chiều** với `ends_at` | B.33–B.35, D.18 |
| `family` | Khi dùng `same_family_sign` | Họ biển thay thế nhau (hiện chỉ `P.127: speed_limit`) | B.27 e (suy luận) |
| `params_by_class` | Khi lớp mang tham số | Ví dụ `"Speed limit 50hm/h": {speed_kmh: 50}` | — |
| `extent.ends_at_other` | Tuỳ chọn | Điều kiện kết thúc pipeline chưa quan sát được (ví dụ "chỗ mở dải phân cách") | — |
| `source: {doc, clauses, pages, quote}` | Có (string cũ vẫn đọc được) | Loader **từ chối `verified: true`** nếu `source` không có điều khoản và trang | — |
| `review_notes` | Tuỳ chọn | Câu hỏi cho bạn; hiện ở mục 11 của báo cáo | — |
| `notes` | Tuỳ chọn | Thông tin, không cần trả lời | — |
| `class_mapping: draft` | Tuỳ chọn | Lớp → mã đoán theo tên lớp; xoá khi đã xem ảnh mẫu | — |

Sự kiện mới trong `event_types`: `minor_access` là giao với ngõ, ngách, hẻm, lối vào cơ quan. Nó **không bao giờ kết thúc** lệnh cấm (Điều 26.9), và loader báo lỗi nếu có biển nào ghi nó trong `ends_at`. `designated_stop_area` là vị trí quy định dừng đỗ, kết thúc P.130/P.131 (B.30 b).

Mẫu entry đầy đủ và bảng chọn `extent.kind`: [ontology/entries/README.md](../ontology/entries/README.md).

## 3. Thay đổi trên 14 mục của bạn

`detector_classes` bạn đã xác nhận từ checkpoint **được giữ nguyên**, và ghi lại trong `notes` của từng mục. Comment YAML cũ mất khi file được sinh lại; nội dung của chúng đã chuyển vào `notes` / `review_notes`.

| Mục | Thay đổi | Lý do (văn bản) |
| --- | --- | --- |
| **P.101** | `ends_at: [intersection, DP.135, same_family_sign]` → **`[]`**, `kind: road_entry` | Điều 26.3: P.101–P.120 "không cần quy định phạm vi có hiệu lực của biển, không có biển báo hết cấm" |
| **P.102** | như P.101; `supplements_allowed: []` → `[S.502, S.503, S.505a, S.508]` | Điều 26.3; S.502 (26.1), S.503 (26.2), S.505a (F.5), S.508 (Điều 23) áp cho biển cấm nói chung |
| **P.123a** | `ends_at` → **`[intersection]`**, `kind: at_junction`; thêm lớp `No Left Turn` | Điều 26.6: "có hiệu lực tại khu vực đặt biển"; DP.135 chỉ chấm dứt P.121, P.125–P.131 (B.35 b) |
| **P.125** | bỏ `same_family_sign` | Điều 26.8, B.25 c: hết ở nút giao, DP.133, DP.135; biển nhắc lại chỉ kéo dài lệnh cấm |
| **P.130** | `same_family_sign` → **`designated_stop_area`**; tên theo văn bản "Cấm dừng xe và đỗ xe" | B.30 b: "đến nơi đường giao nhau hoặc đến vị trí quy định đỗ xe, dừng xe (hoặc đến … DP.135)" |
| **P.131a** | như P.130 | B.31 b dẫn chiếu B.30 b |
| P.127 | `ends_at` giữ nguyên; thêm `family`, `params_by_class` (12 mức tốc độ), S.503, S.509 | Điều 26.8, B.34 b; S.509 "Lối vào/Lối ra" (B.27 i); `same_family_sign` giữ theo suy luận từ B.27 e |
| DP.133 / DP.134 / DP.135 | `kind: marker` + `terminates` | B.33, B.34 b, B.35 b; tên DP.134 theo văn bản "Hết tốc độ tối đa cho phép" |
| Cả 10 biển chính | `supplements_allowed` thêm **S.503** (và S.505a / S.509 khi có căn cứ) | Điều 26.2, F.3, F.5, F.11 |
| S.508 | tên "Biểu thị thời gian"; ngữ pháp thêm ngày chẵn/lẻ, thứ, ">N phút" | Phụ lục F.10 |
| S.501, S.502, S.505a | chỉ thêm trích dẫn | F.1, 26.1 + F.2, F.5 |

Nếu bạn không đồng ý chỗ nào, cứ sửa lại. Nhưng lưu ý: test ở `asp/tests/legal/` được viết theo đúng các điều khoản trên, nên sửa ngược luật thì test sẽ hỏng. Khi đó sửa luôn test và ghi lý do vào commit.

## 4. 23 mục mới

| Nhóm | Mục | `extent.kind` |
| --- | --- | --- |
| Cấm đi vào đường (Điều 26.3) | P.103a (No Cars), P.104 (No Moto), P.106a (No Trucks), P.107 (No Trucks and Bus), P.107a (No bus), P.117 (Height Limit) | `road_entry` |
| Cấm rẽ / quay đầu (Điều 26.6, 26.7; B.37, B.39) | P.103c (No left turn for cars), P.123b, P.124a–e, P.137, P.139 | `at_junction` |
| Theo đoạn đường (Điều 26.8) | P.127a (không có lớp detector), P.131b, P.131c | `segment` |
| Theo độ dài S.501 (Điều 26.5) | P.128 (No Horns) | `distance` |
| Khu đông dân cư (D.17, D.18) | R.420 (Residential area), R.421 (sparsely populated area) | `area` / `marker` |
| Biển phụ (F.3, F.11) | S.503 "Hướng tác dụng của biển", S.509 "Thuyết minh biển chính" | — |

16 ánh xạ lớp → mã trong số này còn `class_mapping: draft`. Danh sách nằm ở cuối mục 11 của báo cáo; bạn cần xem ảnh mẫu từng lớp.

## 5. Năm quyết định đã tự kiểm, chờ bạn review

Chi tiết, câu trích và ảnh bằng chứng: [07_quyet_dinh_ontology.md](07_quyet_dinh_ontology.md).

1. **P.103c = cấm ô tô rẽ trái** (Hình B.3; Điều 22.1 liệt kê ngược thứ tự). Lớp 74 → P.103c; có 1 cảnh P.103b bị gán nhầm vào lớp này.
2. **P.127a hết ở điểm sớm nhất** trong {nút giao, R.421, DP.135}: Điều 26.8 gọi đích danh P.127a, còn B.27a đặt giới hạn trên là R.421.
3. **Giữ `same_family_sign` cho P.127**, dưới dạng suy luận từ B.27 e.
4. **Lớp `No bus` → P.107a**: hình xe buýt gạch chéo; ảnh mẫu có biển phụ "> 16 chỗ".
5. **Lớp 79 / 80 → R.420 / R.421**: khớp hình D.19 / D.20 và tên tiếng Việt trong `classid.csv`.

## 6. File mới / đổi mà bạn sẽ đụng tới

| File | Việc |
| --- | --- |
| `ontology/schema.yaml` | Schema v0.2 (mục 2) |
| `ontology/entries/*.yaml` | 37 mục; sinh lại từ văn bản, **đã giữ lớp detector của bạn** |
| `ontology/unmapped.yaml` | **Mới.** 43 lớp chưa có mục: 14 `needs_code` (kèm mã ứng viên), 27 `out_of_scope_m1`, 2 `not_a_sign`. Có mục mới thì xoá lớp khỏi đây; test kiểm mọi lớp đều nằm ở một trong hai nơi |
| `ontology/README.md` | Quy trình đối chiếu 5 bước cho từng mục; loader kiểm gì |
| `docs/refs/` | README (link chính thức, SHA-256, trang các điều hay dùng) + text trích từ PDF để `grep` |
| `docs/ontology_report.md` | Báo cáo sinh tự động (`make ontology-report`); commit lại sau mỗi lần sửa entry |
| `asp/priority.lp` | Điều 4.1 (người điều khiển > đèn > biển > vạch…), 4.2 (biển tạm thời thắng), P.127 thắng P.127a / R.420 (B.27a b, D.17 d) |
| `asp/tests/legal/` | **Mới.** 8 tình huống không tự khai `ends_at`, chạy cùng ontology đã biên dịch; mỗi file ghi `% clause:` |
| `configs/annotation_type_map.yaml` | Loại quy định của Verdict Zone Annotator → mã QCVN (bạn giữ) |

## 7. Ảnh hưởng tới phần việc dữ liệu của bạn

- **`scripts/scope_filter_roadbuddy.py`** đọc `ontology/build/class_map.csv`. Map giờ có 39 lớp thay vì 19, nên chạy lại sẽ ra nhiều clip trong scope hơn con số 377/731 hiện tại. Nên chạy lại sau khi review ánh xạ, rồi cập nhật dòng trong [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md). Thêm `--scope-manifest results/scope_filter_roadbuddy/scope_video_manifest.json` khi chạy `scripts/ontology_report.py` để báo cáo có bảng tần suất.
- **Video RoadBuddy của bạn** (`train/videos`, `public_test/videos`) giờ đưa vào pipeline được: `python scripts/prepare_roadbuddy.py --videos-root <thư mục> --scope-manifest <manifest>`. Script **không chép câu hỏi** vào `meta.json`, đúng với lưu ý license CC-BY-NC của bạn.
- **Verdict Zone Annotator**: dùng nút *Export dataset.json*, **không** dùng file `.lp` của tool: 5/6 loại dòng trong file đó không hợp lệ với clingo (`12.5`, `00:03.2`, `{ALL}`, `fps=30`). Import bằng `python scripts/import_annotations.py <export.json> --name <batch>` (xem [06_viec_lam_ngay.md, mục A4](06_viec_lam_ngay.md)). Tool nên thêm hai thứ, importer đã đọc sẵn nếu có:
  1. trường `end_reason`, chọn từ `ends_at` của mã biển; gold D9 bắt buộc có trường này ([03_du_lieu.md](03_du_lieu.md));
  2. danh sách loại quy định lấy từ mã QCVN trong ontology, thay cho danh sách cố định `speed_limit`, `no_parking`… Trong lúc chưa có, bảng ánh xạ ở `configs/annotation_type_map.yaml` tạm thay; loại `weight_limit`, `height_limit`, `lane_restriction` còn `null`.
- **Gán nhãn gold:** vì giao với ngõ, hẻm không kết thúc lệnh cấm (Điều 26.9), khi gán sự kiện kết thúc (D6/D9) cần phân biệt nút giao thật với `minor_access`.

## 8. Việc tiếp theo của bạn (theo thứ tự)

1. Review 5 quyết định ([07_quyet_dinh_ontology.md](07_quyet_dinh_ontology.md)).
2. Đối chiếu từng mục theo quy trình ở [ontology/README.md](../ontology/README.md#quy-trình-đối-chiếu-một-mục-người-a); ưu tiên 9 mã trong scope cũ và các lớp nhiều ảnh (P.130, P.127, P.131a, P.102).
3. Xử lý 14 lớp `needs_code` trong `ontology/unmapped.yaml`.
4. Trả lời `review_notes` còn lại (mục 11 của báo cáo).
5. `make test && make ontology-report`, commit entry + báo cáo, rồi `git tag onto-v0.1 && git push --tags`.

Có thắc mắc về thay đổi nào thì xem commit `a57cba3` (viết lại ontology) và `185a2bb` (5 quyết định); mỗi commit message liệt kê lý do.
