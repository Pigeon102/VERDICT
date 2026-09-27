# tools/ontology_browser/ — VERDICT Ontology Browser

Duyệt ontology QCVN 41:2024 theo kiểu trình duyệt Gene Ontology. Trang được **sinh từ ontology** (`ontology/entries`, `ontology/schema.yaml`, `asp/priority.lp`), nên không có dữ liệu nào phải sửa tay.

| File | Vai trò |
| --- | --- |
| `template.html` | Mã nguồn: CSS, `OBCore` (logic đồ thị thuần, test bằng Node), `ob-ui` (giao diện); chỗ nhúng dữ liệu là `/*__GRAPH_JSON__*/` |
| `ontology_browser.html` | **Sinh ra** bởi `make ontology-browser` (`scripts/build_ontology_browser.py`); không sửa tay; CI kiểm file này khớp ontology |

## Dùng

Mở `ontology_browser.html` bằng trình duyệt (chạy offline). Link `#P.130` mở thẳng một term.

- **Trái:** tìm theo mã, tên tiếng Anh, tên tiếng Việt (gõ không dấu được) hoặc tên lớp detector; cây duyệt theo 8 khía cạnh.
- **Giữa (Browser):** cột dọc là phân loại (`is a`, `part of`): cha ở trên, con ở dưới, chỉnh số tầng bằng *Parent levels* / *Child levels*. Các quan hệ khác nằm thành làn bên phải: `zone ends at`, `accepts plate`, `kind of zone`, `norm`, `ends`, `overrides`, `derived from` (điều khoản QCVN); làn có dấu `←` là quan hệ chiều ngược (ví dụ `← ends the zone of`). Bật/tắt từng loại quan hệ ở thanh trên.
- **Giữa (Map):** toàn bộ ontology dạng đồ thị lực, mỗi khía cạnh một cụm màu; lọc theo khía cạnh, kéo để di chuyển, cuộn để phóng to, bấm một chấm để xem term.
- **Phải:** chi tiết term: tên chính thức, định nghĩa, thuộc tính (lớp detector, action, khả năng kiểm chứng), điều khoản và câu trích, ghi chú review, danh sách quan hệ.

Khía cạnh: Road signs, Supplementary plates, Kinds of zone, Zone-ending events, What a plate changes, Norms, Signals and priority, QCVN 41:2024 text.

## Sửa

Sửa `template.html` hoặc `scripts/build_ontology_browser.py`, chạy `make ontology-browser`, rồi `python -m pytest -q tests/test_ontology_browser.py` (test Node và test trình duyệt tự skip nếu máy không có). Commit cả `template.html` lẫn `ontology_browser.html`.
