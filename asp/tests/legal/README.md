# asp/tests/legal/

Tình huống kiểm **nội dung pháp lý của ontology**. Khác `../cases/`: các file ở đây **không** tự khai `ends_at`, mà chạy cùng `ontology/build/facts.lp` sinh từ `ontology/entries/`. Nếu ai sửa `ends_at` trái với QCVN, test ở đây hỏng. Mỗi file ghi điều khoản làm căn cứ ở dòng `% clause:`.

Chạy: `python -m pytest -q tests/test_asp_zone.py` (cần clingo).
