# docs/refs/ — văn bản gốc

| File | Nội dung | Nguồn chính thức | SHA-256 |
| --- | --- | --- | --- |
| `51-bgtvt.pdf` | Thông tư 51/2024/TT-BGTVT (15/11/2024, hiệu lực 01/01/2025) ban hành QCVN 41:2024/BGTVT | https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/11/51-bgtvt.pdf | `dc822815eb51c6674a40ce91127b636f11a7479c76f24d9a00445dcf248b6689` |
| `51-bgtvt-kem.pdf` | **QCVN 41:2024/BGTVT** — Quy chuẩn kỹ thuật quốc gia về báo hiệu đường bộ (403 trang) | https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/11/51-bgtvt-kem.pdf | `b6b99d0a0aeb13fe79072831857ece15bb254d8fb7817e80e4a2739a0d2145ce` |
| `QCVN_41_2024_BGTVT.txt` | Chữ trích từ `51-bgtvt-kem.pdf` (pypdf), mỗi trang mở đầu bằng `===== [trang N] =====` | sinh bằng `make refs` | — |

Trang văn bản: [Cổng văn bản Chính phủ](https://vanban.chinhphu.vn/?pageid=27160&docid=211908&classid=1&orggroupid=4).

- PDF không nằm trong git (nặng 25 MB); tải bằng `make refs` (hoặc hai lệnh `curl` trong `Makefile`), rồi so SHA-256.
- File `.txt` được commit để tra cứu nhanh (`grep`); chữ trích có thể dính hoặc tách chữ ("hiệ u lực"). **Trích dẫn trong ontology phải đối chiếu với PDF**, theo số trang ghi trong `source.pages`.
- Trang tham chiếu trong ontology là số trang in ở đầu mỗi trang của văn bản (trùng với số trang PDF).

Các phần ontology dùng nhiều nhất:

| Phần | Nội dung | Trang |
| --- | --- | --- |
| Điều 4 | Thứ tự hiệu lực của hệ thống báo hiệu (tầng 6) | 7 |
| Điều 15 | Hiệu lực của biển báo (làn áp dụng) | 17 |
| Điều 21–26 | Biển báo cấm; **Điều 26: vị trí đặt và phạm vi hiệu lực** (tầng 4) | 20–23 |
| Điều 31–34 | Biển hiệu lệnh; Điều 34: hiệu lực | 26–28 |
| Điều 41 | Biển phụ | 32–33 |
| Phụ lục B | Ý nghĩa, sử dụng từng biển cấm (P, DP) | 80–97 |
| Phụ lục D | Biển hiệu lệnh, gồm R.420/R.421 (D.17, D.18) | 115–129 |
| Phụ lục F | Biển phụ S.501–S.510 | 151–157 |
