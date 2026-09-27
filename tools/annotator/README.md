# tools/annotator/ — VERDICT Zone Labeler

Tool gán nhãn trên trình duyệt cho **D8/D9** (quy định: biển, frame bắt đầu, frame kết thúc, lý do kết thúc, biển phụ, làn, phương tiện) và **D6** (sự kiện kết thúc: nút giao, ngõ/hẻm, vị trí dừng đỗ, biển hết cấm). Mọi lựa chọn trong tool được **sinh từ ontology**, nên không có danh sách nào phải cập nhật tay.

| File | Vai trò |
| --- | --- |
| `template.html` | Mã nguồn (CSS, markup, `VACore` logic thuần, `va-ui` giao diện); chỗ nhúng ontology là `/*__ONTOLOGY_JSON__*/` |
| `verdict_annotator.html` | **Sinh ra** bởi `make annotator` (`scripts/build_annotator.py`); không sửa tay; CI kiểm file này khớp ontology |

Bản online (riêng tư, chủ sở hữu share cho nhóm từ menu Share): https://claude.ai/artifact/8BsRvErbSG6QrnpU5tYB2B — cùng mã với file trong repo; trong bản online nút *Tải file JSON* hỏi xác nhận trước khi lưu.

## Dùng

1. Mở `verdict_annotator.html` bằng Chrome/Edge/Firefox (chạy offline, không cần server).
2. Chọn video. Tên file phải trùng tên video trong `data/01_videos/<clip>/meta.json` (hoặc là clip id) để import khớp clip. Nhập fps (RoadBuddy: 30).
3. Tab **Quy định**: chọn biển (chỉ hiện các biển có thể là quy định; biển hết cấm và mốc không hiện), đánh dấu frame bắt đầu (`S`) và kết thúc (`E`), chọn lý do kết thúc (chỉ gồm điểm kết thúc hợp lệ của biển đó theo ontology), tích biển phụ và chép chữ trên biển.
4. Tab **Sự kiện (D6)**: tại frame xe đi qua, thêm sự kiện nút giao / ngõ-hẻm (`minor_access`, Điều 26.9) / vị trí dừng đỗ / biển hết cấm.
5. Tab **Xuất / nhập**: tải file `.verdict.json`; mở lại file đó để gán tiếp. Bản nháp tự lưu trong trình duyệt theo tên video.
6. Import: `python scripts/import_annotations.py <file.verdict.json…> --name <batch> [--x6-gold]`.

Luật áp ngay trong form (kiểm bởi `VACore.validateRegulation`, test `tests/annotator/core.test.mjs`):
- biển `road_entry` (P.101–P.120) chỉ được "còn hiệu lực tới hết clip" (Điều 26.3);
- lý do kết thúc phải thuộc `ends_at` của biển, hoặc `length` nếu biển nhận S.501;
- `length` bắt buộc có S.501 kèm chữ;
- biển phụ phải thuộc `supplements_allowed`;
- frame kết thúc ≥ frame bắt đầu và không vượt độ dài video.

Importer kiểm thêm: lý do kết thúc là một loại sự kiện thì phải có sự kiện cùng loại được đánh dấu trong vòng 0,5 s quanh frame kết thúc (cảnh báo `end_event_not_marked`).

## Sửa tool

Sửa `template.html`, chạy `make annotator` (hoặc `python scripts/build_annotator.py`), rồi `python -m pytest -q tests/test_annotator.py tests/test_annotator_ui.py` (cần Node; test giao diện cần Chrome/Edge). Commit cả `template.html` lẫn `verdict_annotator.html`.
