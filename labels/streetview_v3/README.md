# Nhãn streetview v3 (bản duyệt lượt 1)

Đây là nhãn vùng hiệu lực cho drive streetview: 61 clip, 3 chuỗi, gồm 81 quy định.
- **Nguồn nhãn:** 2 agent Sonnet đề xuất, thêm 1 agent bổ sung biển bị sót; Claude duyệt lượt 1. **Chưa có người duyệt.**
- **Biên bản duyệt lượt 1:** [REVIEW_DONE.md](REVIEW_DONE.md). Mỗi quyết định gộp, loại hoặc sửa nằm trong trường `review` của quy định tương ứng.
- **Code đọc nhãn:** `verdict.eval.streetview` (`load_labels`, `gold_rows`, `excluded`). Cấu hình chuỗi ở `configs/datasets/streetview.yaml`.

| Nội dung | Số lượng |
| --- | --- |
| Vùng làm đáp án | 46: P.131a 21, P.130 19, P.127 6 |
| Biển P.102 không có vùng | 29 |
| Đã gộp hoặc loại | 6 |

## Việc cần người làm: duyệt 21 mục

Kết quả dùng làm số "độ đồng thuận giữa nhãn mô hình và nhãn người" trong paper.

1. Mở [checklist.csv](checklist.csv). Mỗi dòng là một quy định. Gồm 15 mục chọn ngẫu nhiên (`group = random`) và 6 mục mới thêm hoặc đã sửa (`changed_or_new`).
2. Mở ảnh ở cột `sheet` (thư mục `sheets/`). Mỗi ảnh có:
   - `sign`: frame thấy biển rõ nhất;
   - `pass`: frame xe đi ngang biển, tức lúc biển vừa ra khỏi ảnh;
   - `end-50` và `end`: frame trước điểm kết thúc 50 frame, và frame kết thúc. Với P.102 thì thay bằng `pass+25`, vì P.102 không có vùng.
3. Nếu ảnh không đủ để quyết, mở video gốc (`data/streetview_subset/videos/<clip>.mp4`) và tua tới đúng frame. Tốc độ khoảng 24,9 fps; riêng MOVI1561–1563 khoảng 20,4 fps.
4. Điền 4 cột, mỗi cột ghi `y` (đúng), `n` (sai) hoặc `?` (không quyết được):
   - `code_ok`: mã biển đúng chưa (P.102 / P.127 / P.130 / P.131a).
   - `pass_ok`: frame `pass` có lệch quá khoảng 1 giây (25 frame) so với lúc xe thật sự ngang biển không. Lệch quá thì ghi `n`.
   - `end_ok`: chỉ với biển có vùng. Xét `end` có phải nút giao đầu tiên trên đường mình đi sau biển không, hoặc biển hết hiệu lực. Bỏ trống với P.102.
   - `applies_ok`: biển có đúng là áp / không áp cho phần đường xe mình đang đi.
5. Dòng nào có `n`: ghi giá trị đúng vào `fix_note` (ví dụ `end = MOVI1544 f2780`). **Không** sửa file JSON trong `annotations/`; mình sẽ cập nhật JSON từ checklist.

## Quy ước dùng khi gán (hỏi lại nếu không đồng ý)

- **Vùng của biển cấm theo đoạn** (P.127, P.130, P.131a):
  - bắt đầu khi xe đi ngang biển;
  - kết thúc ở nút giao đầu tiên trên đường mình đi, hoặc ở biển hết hiệu lực / biển cùng loại mới.
- **Chỗ đường nhánh nhập vào hoặc rẽ ra được tính là nút giao.** Đây là quyết định mới, ví dụ MOVI1544 f2490 và MOVI1555 f3920. Có thể sai so với cách hiểu của văn bản QCVN; nếu thấy sai thì ghi vào `fix_note`.
- **Xe dừng đèn đỏ:** điểm kết thúc là lúc xe qua vạch dừng.
- **P.102 không bao giờ có vùng.** Biển này chỉ cấm đi vào đường mà nó quay mặt về.
