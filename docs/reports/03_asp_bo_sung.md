# Báo cáo việc 3 — Bổ sung ASP cho đủ các kiểu hiệu lực

Ngày 27/09/2026. Trạng thái: **xong. 48 tình huống ASP (19 rule + 29 theo luật) + 1 test đầu cuối đều pass; kiểm thử đột biến 12/12; toàn bộ 140 test pass.**

## 1. Mục tiêu

Ontology có 6 kiểu hiệu lực, nhưng `zone.lp` mới xử lý đúng kiểu `segment`. Còn thiếu: kết thúc theo độ dài biển phụ S.501 (kiểu `distance`, Điều 26.5), biển kết thúc/mốc bị lấy làm quy định, và các tình huống ưu tiên. Doc thiết kế đặt mục tiêu ≥ 40 tình huống test.

## 2. Nguyên tắc chung (lập luận)

**Zone kết thúc ở điểm kết thúc hợp lệ gặp sớm nhất.** Điều 26.8 liệt kê các điểm kết thúc theo kiểu "hoặc" (nút giao tiếp giáp *hoặc* biển hết cấm). Điều 26.5 cũng vậy (hết độ dài S.501 *hoặc* DP.135). B.27a và F.1 cho một giới hạn trên. Điểm sớm nhất là cách đọc duy nhất thoả mọi điều cùng lúc. Vì vậy ASP bác mọi lựa chọn của MLLM bỏ qua một điểm kết thúc hợp lệ và chắc chắn (conf ≥ 70%) nằm trước lựa chọn đó. Quy tắc này nay áp dụng cho cả kết thúc bằng độ dài.

## 3. Thay đổi trong `zone.lp`

| Tình huống | Cách xử lý | Căn cứ |
| --- | --- | --- |
| Kết thúc theo độ dài S.501 | Lựa chọn mới `termination.event = "length"` với `extent.length_m` trong IR → fact `chosen_length/1`, `extent_len/2`; zone = `[S0, S0 + L]` | Điều 26.5 (P.121, P.128); F.1 (S.501 dưới "một số biển báo chính") |
| Có điểm kết thúc hợp lệ trước S0 + L | Abstain `earlier_valid_event_skipped` (MLLM phải chọn điểm đó) | Nguyên tắc sớm nhất |
| Chọn `length` cho biển không nhận S.501 | Abstain `length_not_allowed` (dựa trên `supp_allowed` của ontology) | Điều 26.3: biển `road_entry` không có phạm vi |
| Chọn `length` mà IR không có độ dài | Abstain `length_unknown` | — |
| Chọn `open` trong khi độ dài S.501 đã hết trước khi hết clip | Abstain `open_but_length_ends_in_clip` (so với vị trí sự kiện `video_end`) | — |
| Biển kết thúc/mốc (DP.13x, R.421) bị lấy làm quy định | Abstain `sign_has_no_zone`, không sinh zone | B.33–B.35, D.18 |
| `road_entry` (P.101–P.120) | Không cần rule mới: `ends_at` rỗng nên chọn sự kiện nào cũng bị bác, còn `open` thì cho zone mở | Điều 26.3 |
| `at_junction` (P.123, P.124, P.137, P.139) | Không cần rule mới: `ends_at = [intersection]` + nguyên tắc sớm nhất cho ra đúng nút giao gần nhất sau biển | Điều 26.6, 26.7 |
| `area` (R.420) | Không cần rule mới: chỉ R.421 kết thúc; nút giao không cắt | D.17, Điều 34.3 |
| Giao với ngõ, hẻm | Sự kiện `minor_access` không thuộc `ends_at` của biển nào, nên không bao giờ kết thúc zone | Điều 26.9 |

## 4. Lỗi logic tìm được và đã sửa

| Lỗi | Hậu quả | Sửa |
| --- | --- | --- |
| `priority.lp`: quy tắc D.17 d ("trong khu đông dân cư, gặp P.127 thì theo P.127") **vô hiệu cả R.420** | Mất toàn bộ quy định khu đông dân cư, trong khi D.17 d chỉ nói về tốc độ | Tách `prevails_on(R1, R2, speed)`: R.420 vẫn còn hiệu lực. Chỉ P.127 với P.127a (cả hai chỉ quy định tốc độ) mới vô hiệu cả quy định |
| `priority.lp`: `overlaps` chỉ xét 2/4 tổ hợp đóng/mở | Một biển P.127 còn hiệu lực tới hết clip nằm trong vùng P.127a hay R.420 không được nhận ra | Thêm hai tổ hợp còn thiếu |
| Gói bằng chứng: cắt timeline còn `max_events` sự kiện làm **mất `video_end`** | ASP không biết clip kết thúc ở đâu, và lựa chọn "chưa kết thúc" mất căn cứ | Luôn giữ `video_end`, cắt bớt các sự kiện khác |

## 5. Thay đổi phía Python

| File | Thay đổi |
| --- | --- |
| `src/verdict/schemas/ir.py` | `TERMINATION_SPECIAL` thêm `"length"`; trường mới `extent: {length_m}` |
| `src/verdict/reasoning/facts.py` | Sinh `extent_len/2`, `chosen_length/1` |
| `src/verdict/ontology/compiler.py` | Output schema: `extent.length_m`, `termination.type` nhận `"length"` |
| `src/verdict/validator/validate.py` | Cảnh báo `length_mismatch` (IR khác số đọc trên S.501) |
| `src/verdict/mllm/prompts.py` | Luật I4: ghi `extent.length_m` khi có S.501; `"length"` khi quy định hết theo độ dài trước mọi sự kiện |
| `src/verdict/packet/builder.py` | Giữ `video_end` khi cắt timeline |
| `scripts/asp_mutation_check.py` | Mới (mục 6) |

## 6. Kiểm chứng

**Tình huống test:** 48, vượt mục tiêu 40.
- `asp/tests/cases/` (19 test, tự khai fact): 10–15 cho độ dài, biển mốc, open; 16–19 cho ưu tiên (Điều 4.1, 4.2, D.17 d, zone mở chồng nhau).
- `asp/tests/legal/` (29 test, chạy cùng ontology thật, mỗi file ghi `% clause:`). Mới từ L09 đến L29, bao phủ Điều 26.1, 26.3, 26.5–26.8, 34.3; B.3, B.27 e, B.28, B.30, B.31, B.33–B.35; D.17, D.18; F.1.

**Kiểm thử đột biến** (`scripts/asp_mutation_check.py`): cố tình làm hỏng 12 rule, mỗi lần chạy lại toàn bộ test ASP. **12/12 đột biến bị bắt.** Ví dụ:

| Đột biến | Test bắt được |
| --- | --- |
| Bỏ `not skipped` | `02_skipped_earlier_event` |
| Bỏ rule "độ dài bị cắt bởi sự kiện sớm hơn" | `11_length_skipped_by_earlier_end` |
| Cho biển mốc tạo zone | `14_marker_is_not_a_regulation` |
| Tính cả sự kiện trước điểm bắt đầu (S.502) | `L27_offset_start_ignores_events_before_it` |
| Đảo thứ tự Điều 4.1 | `07_priority_officer_over_sign` |
| P.127 vô hiệu cả R.420 | `18_priority_speed_inside_urban_area_scoped` |

Kỳ vọng của mỗi tình huống được tính tay từ luật trước khi chạy, không lấy từ đầu ra của chương trình.

## 7. Giới hạn còn lại

- `P.124` còn kết thúc ở "chỗ mở dải phân cách" (Điều 26.7), nhưng pipeline chưa phát hiện được sự kiện này; hiện chỉ ghi trong `ends_at_other`.
- Biển cấm rẽ đặt ngay trước **một lối vào hẻm**: `at_junction` chỉ kết thúc ở `intersection`, nên zone sẽ kéo tới nút giao thật kế tiếp. Chưa rõ trường hợp này có xảy ra trong thực tế không; cần Người A xem.
- Kiểm tra theo khung giờ (S.508) và theo loại xe là suy luận vi phạm, thuộc M2 (`verdict.lp`), chưa làm.
- Giới hạn tốc độ mặc định khi hết biển (theo Luật TTATGTĐB) chưa mã hoá.

## 8. Cách review

1. Đọc `asp/zone.lp` (khoảng 80 dòng, đầu file mô tả mọi fact vào/ra) và bảng ở mục 3.
2. Xem mục 4: ba lỗi logic và cách sửa.
3. Chạy `python -m pytest -q tests/test_asp_zone.py` và `python scripts/asp_mutation_check.py` (cần clingo).
