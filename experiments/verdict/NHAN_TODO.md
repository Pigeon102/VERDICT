# Việc cần Nhân xử lý (cập nhật 30/11)

> **Trạng thái 30/11 (tối): Nhân đã làm xong cả 7 mục.** Agent đã áp mọi quyết định bằng `scripts/streetview_apply_checks.py` (idempotent; mọi thay đổi ghi trong trường `review_checks` của từng nhãn), chấm lại toàn bộ run và cập nhật `RESULTS.md` (mục "Thay đổi 30/11", điểm 3). Còn lại cho lần sau: 18 mục review_28 đang `skip` / `unsure` (nhiều mục có ghi chú gợi ý mã, ví dụ MOVI1573 s12 "130", MOVI1557 s1 "P103b"), và quan hệ MOVI1569 s3 / r1 (chưa chắc).

Nguyên tắc:

- Làm theo thứ tự dưới đây; mỗi việc ghi rõ **file nào, làm gì, xong thì push gì**.
- Khi push xong, báo Nhựt: agent sẽ gộp quyết định vào nhãn, chạy lại `make_tables.py` + `verify_results.py` (không cần chạy lại VLM) và cập nhật `RESULTS.md`.
- **Không sửa tay** `results.json`, `RESULTS_TABLES.md` hay các file sinh tự động khác.

| # | Việc | Ảnh hưởng tới paper | Số mục | Ước lượng |
| --- | --- | --- | --- | --- |
| 1 | Duyệt nhãn xe vi phạm | Chưa có số nào cho phần vi phạm cho tới khi xong | 77 vùng (ưu tiên 30) | 1,5–2 giờ |
| 2 | 28 mục `needs_human` còn lại | Độ chính xác mã, quan hệ; Zone IoU gần như không đổi | 28 | 30–45 phút |
| 3 | Biển có thể thiếu nhãn ở test | Recall, false zone; tối đa 1–2 vùng | 4 chắc + 4 có thể | 30 phút |
| 4 | 4 vùng kết thúc ở "biển cùng họ" | Điểm kết thúc của 4 vùng (2 test) | 4 | 15 phút |
| 5 | 3 điểm agent không đồng ý với nhãn đã duyệt | Điểm đi ngang / "áp" của 3 biển | 3 | 15 phút |
| 6 | Kiểm 16 cặp quan hệ | Độ tin cậy nhãn quan hệ | 16 | 15 phút |
| 7 | Đối chiếu văn bản QCVN 41:2024 cho 5 mã | Kiểm chứng ontology (O3c) | 5 | 30 phút |

---

## 1. Nhãn xe vi phạm

**File:** `labels/violations/review_sheet.csv` (mở bằng Excel / LibreOffice / Google Sheets, giữ UTF-8). Mỗi dòng là một vùng cấm dừng / đỗ (P.130, P.131a) của val + test; agent (Sonnet) đã đề xuất trước.

**Ảnh:** `labels/violations/sheets/<tên trang>.jpg` (cột `sheets` ghi tên). Mỗi trang 6 khung hình, cách nhau 3 s, thời gian `t=` in ở góc trái trên.

**Quy tắc** (giống agent, ghi trong `labels/violations/proposals.json` → `protocol`):

- **Vi phạm** = xe **khác** đang ở **lề phía biển** (cột `side`), trong vùng:
  - **P.130** (cấm dừng và đỗ): xe dừng hoặc đỗ;
  - **P.131a** (cấm đỗ): chỉ xe **đỗ** (đứng yên, không có người lái sẵn sàng / đỗ trước cửa hàng). Xe dừng có người ngồi = không tính.
- Bỏ qua: lề bên kia, xe đang chạy hoặc đứng chờ đèn trong làn, xe đỗ hẳn trong sân / trong nhà, xe mình.
- Một xe thấy ở nhiều khung = một xe (ghi thời gian thấy đầu và cuối).

**Điền vào các cột** (để trống nghĩa là đồng ý với agent):

| Cột | Giá trị |
| --- | --- |
| `human_verdict` | `yes` / `no` / `unsure`: vùng có ít nhất một vi phạm không |
| `human_side` | `left` / `right`, chỉ khi cột `side` (bên của biển) sai |
| `human_vehicles` | khi danh sách xe của agent sai, ví dụ `motorbike 3 parked 1404-1420; car 1 stopped 1450-1452` (loại, số lượng, trạng thái, t đầu–t cuối) |
| `human_note` | ghi chú tuỳ ý |
| `reviewed` | đánh `x` khi xong dòng đó (cả khi đồng ý với agent) |

**Thứ tự** (cột `priority`, file đã sắp sẵn):

1. `1 side?` (6 vùng): agent thấy xe đỗ ở lề **trái** trong khi nhãn ghi biển bên **phải** (MOVI1584 r1, r2, m1, s4; MOVI1589 r1) và MOVI1592 m1 thiếu bên đường. Xem lại biển thật sự ở bên nào; nếu nhãn `side` sai thì điền `human_side`.
2. `1 unsure` (24 vùng): agent chưa chắc.
3. `2 visibility` (13 vùng): nhìn kém, số xe máy chỉ là ước lượng.
4. `3` (34 vùng): agent chắc chắn; chỉ cần xem nhanh rồi đánh `x`.

**Xong:** push `labels/violations/review_sheet.csv`. Nếu chạy lại `python scripts/violations_review_sheet.py make` thì phần đã điền được giữ.

---

## 2. 28 mục `needs_human` còn lại

**Danh sách:** `labels/streetview_v3/review_28/unsure_items.json` (75 / 103 mục đã duyệt và áp vào nhãn ngày 30/11).

**Công cụ** (cần thư mục video `data/` và Python có OpenCV):

```
py scripts/streetview_unsure_tool.py serve --items labels/streetview_v3/review_28/unsure_items.json --videos data --port 8773
```

Mở http://localhost:8773. Phím:

- **Enter / Y** = mã của model đúng;
- **1** = mã thay thế agent gợi ý; nút số = chọn mã khác;
- **X** = không phải biển; **D** = trùng biển bên cạnh; **U** = vẫn chưa chắc; **S** = bỏ qua;
- mũi tên = đổi frame; W / A / S / D = dịch vùng phóng to; + / − = phóng to / thu nhỏ.

Gợi ý:

- **18 mục là P.130 hay P.131a.** P.131a (cấm đỗ): nền xanh, viền đỏ, **một** vạch chéo đỏ. P.130 (cấm dừng và đỗ): **chữ X** đỏ. Không nhìn ra thì bấm U.
- 10 mục ngoài phạm vi bài (P.103a / P.104, P.106a / P.104, P.123a / b, P.124a / b / c).

**Xong:** push `labels/streetview_v3/review_28/inventory_review_human.csv`.

---

## 3. Biển có thể thiếu nhãn ở test

VLM đơn báo biển ở các vị trí này, agent xem video thấy biển thật nhưng đáp án chưa có (`experiments/verdict/audit_vlm_unmatched_review.json`).

**Chắc chắn thiếu:**

| Vị trí | Clip | Frame (khoảng) | Mã | Ghi chú của agent |
| --- | --- | --- | --- | --- |
| L5 | MOVI1582 | f343–443, đi ngang khoảng f450 | P.102 | bên phải, cạnh kênh, có biển xanh bên dưới |
| L9 | MOVI1584 | f4351–4401, đi ngang khoảng f4430 | P.102 | bên trái, ở nút giao |
| L14 | MOVI1586 | f728–1130 | P.131a | bên phải, vỉa hè |
| L21 | MOVI1587 | f2807–2832 | P.102 | góc trái, có biển tên đường bên dưới |

**Có thể là biển đã có nhãn** (VLM báo sớm 15–20 s), nhờ kiểm:

| Vị trí | Clip | Frame | Mã |
| --- | --- | --- | --- |
| L15 / L16 | MOVI1586 | f2396–3026 | P.102 trên dải giữa phía trước (cùng cột với biển xanh có vạch) |
| L19 | MOVI1587 | khoảng f199 | P.131a, cột ở nút giao |
| L20 | MOVI1587 | f1572–1622 | agent thấy biển cấm rẽ, không thấy P.102 / P.127 như VLM báo |

**Cách thêm:** thêm một mục trong `labels/streetview_v3/annotations/<clip>.json` → `regulations`, theo định dạng các mục khác: `id` mới, `sign`, `sign_frame`, `frame_start` (frame đi ngang), `side`, `applies_to_ego_road`, `end` (với P.131a), `label_source: "human-nhan"`.

**Xong:** push các file annotation đã sửa.

---

## 4. Bốn vùng kết thúc ở "biển cùng họ"

Ontology và quy tắc 28/11 nói P.130 / P.131a chỉ hết ở nút giao, DP.135 hoặc vị trí quy định dừng đỗ. Gặp lại biển cùng loại là **chồng lấp**, vùng vẫn chạy tới nút giao. 4 vùng sau đang ghi `end.reason = same_family_sign`:

| Tập | Biển | Mã |
| --- | --- | --- |
| val | MOVI1572 m3 | P.130 |
| val | MOVI1572 s14 | P.131a |
| test | MOVI1586 m1 | P.131a |
| test | MOVI1592 m1 | P.131a |

**Quyết:** sửa `end` về nút giao đầu tiên (frame + `reason: "intersection"`), **hoặc** ghi lý do vì sao biển cùng họ thật sự kết thúc vùng (khi đó cần sửa ontology).

---

## 5. Ba điểm agent không đồng ý với nhãn đã duyệt

1. **MOVI1544 r1** (P.127 trên giàn biển, f504): frame đi ngang đang là f629, nhưng giàn ra khỏi mép trên khoảng f525–530. Với giàn treo, lấy frame đi ngang theo chân giàn hay theo lúc giàn ra khỏi mép trên?
2. **MOVI1555 n3** (P.127 trên giàn): đang là f3565; agent thấy giàn ra khỏi mép trên khoảng f3515.
3. **MOVI1595 r3** (P.131a): đang ghi "không áp" (theo làn); agent thấy biển quay mặt về xe trên cột lề phải (f500–700), nên nghĩ là "có áp".

**Sửa** trong file annotation tương ứng nếu đồng ý.

---

## 6. Kiểm 16 cặp quan hệ

**File:** `experiments/verdict/relations_check.csv`. Mỗi dòng là một cặp biển và quan hệ sinh tự động (chồng lấp / bổ sung).

Điền `human_ok` = `y` (đúng) / `n` (sai) và `note` nếu sai. Script sinh lại file sẽ giữ phần đã điền.

---

## 7. Đối chiếu văn bản QCVN 41:2024 cho 5 mã

**File:** `ontology/entries/P.130.yaml`, `P.131a.yaml`, `P.127.yaml`, `P.102.yaml`, `DP.135.yaml`.

Với mỗi file, kiểm:

- `extent.kind` và `extent.ends_at` (điều kiện hết hiệu lực);
- `source.clauses` / `source.pages` / `source.quote` khớp văn bản gốc (`docs/refs/`).

Đúng thì đổi `verified: false` → `verified: true`; sai thì sửa và ghi vào `review_notes`.

Kiểm sau khi sửa:

```
python -m pytest tests/test_ontology.py tests/test_asp_zone.py tests/test_ontology_check.py
```
