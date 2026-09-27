# Quyết định ontology đã tự kiểm (27/09/2026)

Năm câu hỏi mở của bản nháp ontology đầu tiên, được kiểm lại bằng văn bản gốc QCVN 41:2024/BGTVT ([docs/refs/](refs/README.md)) và ảnh thật trong dataset huấn luyện detector E1 ([star092304/Traffic-sign-detection-VietNam](https://huggingface.co/datasets/star092304/Traffic-sign-detection-VietNam), `classid.csv` + ảnh mẫu từng lớp). Mỗi quyết định đã được đưa vào entry tương ứng (dòng `ĐÃ KIỂM` trong `review_notes`); entry vẫn để `verified: false` cho tới khi người review đồng ý.

Tóm tắt:

| # | Câu hỏi | Chọn | Mức chắc chắn |
| --- | --- | --- | --- |
| 1 | P.103b / P.103c: cái nào là "cấm ô tô rẽ trái"? | **P.103c = rẽ trái**, P.103b = rẽ phải; lớp 74 → P.103c | Cao (hình vẽ trong văn bản) |
| 2 | P.127a hết hiệu lực ở đâu? | Ở điểm **sớm nhất** trong {nút giao tiếp giáp, R.421, DP.135} | Trung bình (hai điều khoản phải đọc chung) |
| 3 | Giữ `same_family_sign` cho P.127? | **Giữ**, đánh dấu là suy luận | Trung bình (suy từ B.27 e, không có câu trực tiếp) |
| 4 | Lớp `No bus` có phải P.107a? | **Có** | Cao (hình vẽ + ảnh mẫu có biển phụ số chỗ) |
| 5 | `Residential area` / `sparsely populated area` = R.420 / R.421? | **Có** | Cao (hình vẽ + tên tiếng Việt trong dataset) |

## 1. P.103b và P.103c

**Vấn đề.** Văn bản tự mâu thuẫn. Điều 22.1 (tr. 20) liệt kê "Biển số P.103(b,c): Cấm xe ô tô rẽ trái; Cấm xe ô tô rẽ phải", tức b = trái. Phụ lục B.3 b (tr. 81) viết "biển số P.103b "Cấm xe ô tô rẽ phải" hay biển số P.103c "Cấm xe ô tô rẽ trái"", tức b = phải.

**Bằng chứng.** Hình B.3 vẽ P.103b mũi tên rẽ **phải** và P.103c mũi tên rẽ **trái**:

![Hình B.3](assets/ontology_evidence/qcvn_hinh_B3_P103.png)

Hình vẽ và lời văn Phụ lục B.3 khớp nhau, nên Điều 22.1 chỉ liệt kê ngược thứ tự tên.

**Lớp detector 74** `No left turn for cars` (tiếng Việt trong `classid.csv`: "Cấm ô tô rẻ trái"). Trong 12 ảnh mẫu, 10 ảnh là mũi tên rẽ trái (P.103c). Hai ảnh đầu là cùng một cảnh (ảnh augment) với mũi tên rẽ phải (P.103b), tức nhãn bị gán nhầm:

![Lớp 74](assets/ontology_evidence/dataset_lop74_no_left_turn_for_cars.png)

**Chọn:** lớp 74 → **P.103c**. Ghi nhận nhiễu nhãn: P.103b không có lớp riêng và đôi khi bị gán vào lớp 74. Đối chứng lớp 17 `No Left Turn` (P.123a), cả 12 mẫu đều là mũi tên rẽ trái không có hình ô tô:

![Lớp 17](assets/ontology_evidence/dataset_lop17_no_left_turn.png)

## 2. P.127a (tốc độ tối đa về ban đêm) hết hiệu lực ở đâu

**Hai điều khoản:**
- Điều 26.8 (tr. 23): "Biển số P.125, P.126, **P.127(a,b,c)**, P.130, P.131(a,b,c) có hiệu lực đến nơi đường giao nhau tiếp giáp hoặc đến vị trí đặt biển hết cấm (các biển số DP.133, DP.134, DP.135, DP.127d)."
- Phụ lục B.27a a (tr. 91): "Biển **chỉ** có hiệu lực trong thời gian ghi trên biển và trong phạm vi từ vị trí đặt biển đến vị trí biển số R.421 "Hết khu đông dân cư"."

**Lập luận.** Điều 26.8 gọi đích danh P.127a, nên bỏ `intersection` sẽ trái Điều 26.8. B.27a dùng chữ "chỉ", tức là đặt một giới hạn trên (không vượt quá R.421), chứ không nói nút giao không kết thúc biển. Cách đọc duy nhất không mâu thuẫn với câu chữ nào: biển hết ở điểm đến sớm nhất trong các điểm kết thúc. Điều này cũng khớp Điều 26.9: sau mỗi nút giao phải đặt biển nhắc lại.

**Chọn:** `P.127a.extent.ends_at = [intersection, R.421, DP.135]`. Đây là **thay đổi** so với bản nháp trước, vốn bỏ `intersection`. DP.134 không được đưa vào vì B.34 b chỉ nói DP.134 chấm dứt P.127. Checkpoint không có lớp cho P.127a, nên hiện ảnh hưởng tới pipeline chỉ nằm ở ASP.

Test `asp/tests/legal/L05_night_speed_ends_at_r421.lp` đã được đổi theo: nếu có một nút giao chắc chắn nằm trước R.421 mà MLLM lại chọn R.421, thì ASP abstain với lý do `earlier_valid_event_skipped`. Thêm `L08` cho trường hợp chọn đúng nút giao.

**Rủi ro.** Nếu người review hiểu B.27a là ngoại lệ riêng (lex specialis: trong khu đông dân cư thì biển kéo tới R.421), chỉ cần bỏ `intersection` khỏi entry và đổi hai test này.

## 3. `same_family_sign` cho P.127

**Vấn đề.** Điều 26.8 không liệt kê "gặp biển tốc độ khác" là điểm kết thúc.

**Bằng chứng gián tiếp.** Phụ lục B.27 e (tr. 89): "Trong trường hợp chuyển tiếp từ giá trị tốc độ lớn xuống giá trị tốc độ nhỏ mà sự chênh lệch giữa hai giá trị tốc độ này lớn thì nên đặt biển tốc độ tối đa trung gian. Đoạn chuyển tiếp trung gian được quy định là không nhỏ hơn 250 m cho việc chuyển tiếp từ tốc độ 120 km/h xuống 100 km/h; …". Quy định về biển trung gian và độ dài đoạn chuyển tiếp chỉ có nghĩa nếu biển P.127 mới thay giá trị cũ ngay từ vị trí đặt biển. Ngoài ra, B.27a b và D.17 d cho thấy văn bản xử lý việc chồng biển tốc độ bằng quy tắc "gặp P.127 thì theo P.127".

**Chọn:** giữ `same_family_sign` trong `P.127.ends_at`, `family: speed_limit`, và ghi rõ trong `review_notes` rằng đây là **suy luận**, không phải quy định trực tiếp. Báo cáo ontology (mục 12) cũng liệt kê nó như một giả định mô hình. Biển nhắc lại cùng giá trị cũng kết thúc zone cũ và mở zone mới liền kề, nên kết quả vẫn liên tục.

## 4. Lớp `No bus` → P.107a

**Vấn đề.** Theo B.7a a (tr. 82), P.107a là "Cấm xe ô tô khách", và "Biển này không cấm xe buýt", trong khi tên lớp lại là "No bus" (`classid.csv`: "Cấm xe buýt").

**Bằng chứng.** Hình B.7a vẽ đúng biểu tượng xe buýt gạch chéo, nên người gán nhãn đặt tên theo hình vẽ. Ảnh mẫu lớp 44 là biển này kèm biển phụ "CẤM XE Ô TÔ > 16 CHỖ", đúng với cách dùng ở B.7a b ("cấm xe khách theo số chỗ ngồi thì sử dụng biển phụ ghi số chỗ ngồi"). QCVN 41:2024 không có biển "cấm xe buýt" riêng (Điều 22.1).

![Hình B.7a](assets/ontology_evidence/qcvn_hinh_B7a_P107a.png)

**Chọn:** lớp 44 → **P.107a**. Với pipeline: biển phụ số chỗ ngồi thu hẹp `vehicle_scope`; xe ghi hình (ô tô con) thường không thuộc phạm vi cấm.

## 5. `Residential area` / `sparsely populated area` → R.420 / R.421

**Bằng chứng.** `classid.csv` ghi tiếng Việt "Khu dân cư" (lớp 79) và "Khu ít dân cư" (lớp 80). Ảnh mẫu lớp 79 là biển nền xanh, hình thành phố màu trắng, giống Hình D.19 (R.420). Ảnh mẫu lớp 80 có thêm vạch đỏ chéo, giống Hình D.20 (R.421 "Hết khu đông dân cư"):

| Văn bản | |
| --- | --- |
| ![R.420](assets/ontology_evidence/qcvn_hinh_D19_R420.png) | ![R.421](assets/ontology_evidence/qcvn_hinh_D20_R421.png) |

Ảnh mẫu dataset (hàng 1: lớp 44; hàng 2: lớp 74; hàng 3: lớp 79; hàng 4: lớp 80):

![Lớp 44, 74, 79, 80](assets/ontology_evidence/dataset_lop44_79_80_74.png)

**Chọn:** lớp 79 → **R.420**, lớp 80 → **R.421**. Tên tiếng Anh "sparsely populated area" là cách dịch lỏng của "hết khu đông dân cư".

## Cách review

1. Xem bảng tóm tắt; với mỗi mục, mở PDF đúng trang đã dẫn.
2. Đồng ý thì trong entry tương ứng (`ontology/entries/P.103c.yaml`, `P.127a.yaml`, `P.127.yaml`, `P.107a.yaml`, `R.420.yaml`, `R.421.yaml`) xoá dòng `ĐÃ KIỂM`, xoá `class_mapping: draft`, đổi `verified: true`.
3. Không đồng ý thì sửa entry, rồi sửa test tương ứng trong `asp/tests/legal/`, chạy `make test` và `make ontology-report`.

Ảnh mẫu dataset là ảnh cắt từ dataset HF (CC-BY-4.0), dùng để minh hoạ việc ánh xạ lớp; hình biển cắt từ văn bản QCVN 41:2024.
