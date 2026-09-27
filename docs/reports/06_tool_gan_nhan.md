# Báo cáo việc 6 — Tool gán nhãn sinh từ ontology

Ngày 27/09/2026. Trạng thái: **xong.**
- Tool: `tools/annotator/verdict_annotator.html`, bản online https://claude.ai/artifact/8BsRvErbSG6QrnpU5tYB2B (riêng tư; muốn nhóm mở được thì share từ menu Share).
- Test: 8 test JS (Node) + 4 test Python (build, tích hợp JS↔Python, kiểm lỗi) + 1 test giao diện trên trình duyệt thật; toàn bộ 188 test pass.

## 1. Mục tiêu

Tool gán nhãn đang dùng (Verdict Zone Annotator) có ba vấn đề với pipeline:
- không có trường **lý do kết thúc**, trong khi gold D9 bắt buộc có;
- dùng danh sách loại quy định cố định thay vì **mã QCVN**, nên phải ánh xạ tay;
- file `.lp` nó xuất không hợp lệ với clingo.

Tool mới lấy mọi lựa chọn từ ontology, áp luật ngay trong form, có thêm tab gán sự kiện D6, và xuất đúng định dạng pipeline đọc được.

## 2. Thiết kế (lập luận)

1. **Ontology là nguồn duy nhất.** `scripts/build_annotator.py` nhúng một bản rút gọn của ontology vào template: mã biển, nhóm, kiểu hiệu lực kèm mô tả, `ends_at`, biển phụ được phép, mô tả sự kiện. Sửa ontology rồi chạy `make annotator` là tool đổi theo. CI (`build_annotator.py --check`) và test `test_built_tool_matches_ontology` bắt trường hợp quên build lại.
2. **Luật trong form**, mỗi luật có căn cứ:

   | Luật | Căn cứ |
   | --- | --- |
   | Biển kết thúc/mốc (DP.13x, R.421) không có trong danh sách chọn quy định | B.33–B.35, D.18 |
   | Biển `road_entry` bị khoá ở "còn hiệu lực tới hết clip", không có lý do kết thúc | Điều 26.3 |
   | Lý do kết thúc chỉ gồm `ends_at` của biển đã chọn, cộng `length` nếu biển nhận S.501 | Điều 26, F.1 |
   | Chọn `length` thì bắt buộc tích S.501 và chép chữ | Điều 26.5, F.1 |
   | Chỉ hiện các biển phụ mà biển chính nhận | Điều 41, Phụ lục F |
   | Frame kết thúc ≥ frame bắt đầu, không vượt độ dài video | — |
   | Tab D6 có `minor_access` (ngõ/hẻm) tách khỏi `intersection` | Điều 26.9 |

3. **Tách logic khỏi giao diện.** Mọi luật và định dạng xuất nằm trong `VACore` (thuần, không đụng DOM), nên test được bằng Node. Phần `va-ui` chỉ nối DOM.
4. **Dùng được ở hai nơi.** File HTML mở trực tiếp (offline; tải file bằng liên kết `download` bình thường), hoặc bản Artifact (tải qua capability `downloads`, người dùng xác nhận trước khi lưu; xử lý riêng các lỗi `declined`, `rate_limited`). Bản nháp lưu `localStorage` theo tên video, đọc/ghi đều bọc `try/catch`. Đây chỉ là tiện ích, không phải nơi lưu chính; file xuất mới là kết quả.
5. **Định dạng xuất `verdict-annotations/2`** ghi thẳng mã QCVN, frame, lý do kết thúc, chữ trên biển phụ và danh sách sự kiện D6:

   ```json
   {"format": "verdict-annotations/2", "ontology_version": "0.3",
    "video": {"file": "abc123.mp4", "fps": 30, "duration_s": 10.0, "num_frames": 300},
    "regulations": [{"id": "r1", "sign": "P.130", "sign_frame": 20, "frame_start": 30, "start_before_clip": false,
                     "frame_end": 180, "end_open": false, "end_reason": "intersection",
                     "supplements": [{"code": "S.508", "text": "6:00-22:00"}], "lane_scope": ["ALL"], "vehicle_scope": ["all"]}],
    "events": [{"id": "e1", "type": "intersection", "frame": 182}]}
   ```

## 3. Importer (`scripts/import_annotations.py`)

- Tự nhận định dạng theo từng file; định dạng cũ (`verdict_dataset.json`) vẫn đọc được.
- Với định dạng v2:
  - chữ trên biển phụ được đọc bằng ngữ pháp OCR của việc 4 (S.508 → khung giờ, S.501 → độ dài), và độ dài được dùng khi lý do là `length`;
  - ghi thêm `events.jsonl` (D6), cùng fact `gold_event/4`, `gold_supplement/2`, `gold_extent_len_m/2`.
- Các kiểm tra mới: `sign_is_marker`, `road_entry_with_end`, `supplement_not_allowed`, `length_unreadable`, và cảnh báo `end_event_not_marked`. Cảnh báo này bật khi lý do kết thúc là một loại sự kiện (ví dụ `intersection`) nhưng tab sự kiện không có sự kiện cùng loại trong vòng 0,5 s quanh frame kết thúc. Mục đích là giữ D6 và D8/D9 nhất quán với nhau.

## 4. Lỗi tìm được khi kiểm (đã sửa)

| Lỗi | Tìm bằng | Sửa |
| --- | --- | --- |
| Chọn P.102 (tool tự tích "còn hiệu lực tới hết clip") rồi đổi sang P.130 thì ô đó vẫn tích | Kịch bản chạy giao diện trong Edge | Ghi nhớ tích tự động (`autoOpen`); chỉ bỏ tích khi chính tool đã tự tích, còn tích do người gán thì giữ |
| So sánh mảng tạo trong sandbox `vm` luôn báo khác | Test Node | Đây là lỗi của test, không phải của code: so qua bản sao JSON |

## 5. Kiểm chứng

- **`tests/annotator/core.test.mjs`** (Node, chạy trên file đã build), 8 test:
  - script giao diện biên dịch được;
  - biển mốc không được đưa ra chọn;
  - lựa chọn lý do kết thúc lấy từ `ends_at` (và `length`);
  - 15 luật kiểm hợp lệ;
  - sự kiện;
  - xuất rồi nhập lại (round trip);
  - sinh id, quy đổi frame.
- **`tests/test_annotator.py`:**
  - file build khớp ontology;
  - chạy test Node;
  - **tích hợp**: Node tạo file xuất bằng chính `VACore.buildExport`, rồi importer Python đọc file đó ra `zones.jsonl`, `events.jsonl`, `gold.jsonl`, `facts.lp`, và kết quả khớp kỳ vọng (S.508 đọc thành 06:00, độ dài S.501 = 300 m, zone gold [15, 90] m);
  - importer bắt đủ 4 loại lỗi.
- **`tests/test_annotator_ui.py`:** mở tool trong Chrome/Edge headless và thao tác thật trên DOM:
  - P.102 bị khoá điểm kết thúc;
  - P.130 có đúng 4 lý do;
  - tích tự động được bỏ khi đổi biển, tích của người gán được giữ;
  - không có biển mốc trong danh sách;
  - form sai thì không được thêm;
  - thêm quy định và sự kiện, rồi xuất đúng định dạng.
- **Bố cục:** ở khổ 360 px, `scrollWidth = clientWidth` (không tràn ngang). Đã chụp và xem ảnh cả khổ desktop lẫn điện thoại.

## 6. Giới hạn

- Chưa có vẽ box biển hay polyline làn như tool cũ; M1 không cần, và lane thuộc M2.
- Chưa có chế độ gán hai người độc lập để đo độ đồng thuận (kế hoạch yêu cầu 20% D9 gán hai lần). Hiện có thể làm bằng cách hai người gán riêng hai file rồi so bằng `zone_match` (việc 5). Công cụ so tự động chưa làm.
- fps phải nhập tay; trình duyệt không đọc được fps thật của video. RoadBuddy và D7 là 30 fps.
- Test giao diện cần Chrome/Edge; không có trình duyệt thì test tự skip.

## 7. Cách review

1. Mở `tools/annotator/verdict_annotator.html`, chọn một video bất kỳ, thử gán P.130 và P.102.
2. Đọc `VACore.validateRegulation` trong `tools/annotator/template.html` và bảng luật ở mục 2.
3. Chạy `python -m pytest -q tests/test_annotator.py tests/test_annotator_ui.py`.
