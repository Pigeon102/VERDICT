# Nhãn streetview v3 (bản duyệt lượt 1)

Đây là nhãn vùng hiệu lực cho drive streetview: 61 clip, 3 chuỗi, gồm 127 quy định.
- **Nguồn nhãn:**
  - Lượt 1: 2 agent Sonnet đề xuất, thêm 1 agent bổ sung biển bị sót; Claude duyệt.
  - Lượt 2: chạy detector E1 trên cả drive, xem các track không khớp nhãn nào, rồi 2 agent gán bổ sung các vùng bị sót (id `m*`, `label_source` = `sonnet-proposal-D`).
  - Lượt 3: Nhân duyệt 31 mục checklist và frame đi ngang biển của 90 vùng (xem bên dưới).
- **Biên bản duyệt:** [REVIEW_DONE.md](REVIEW_DONE.md). Mỗi quyết định gộp, loại hoặc sửa nằm trong trường `review` của quy định tương ứng.
- **Biển phụ quan sát được:** ghi trong trường `supplements_observed`. Ở 720p phần lớn không đọc được chữ.
- **Code đọc nhãn:** `verdict.eval.streetview` (`load_labels`, `gold_rows`, `excluded`). Cấu hình chuỗi ở `configs/datasets/streetview.yaml`.

| Nội dung | Số lượng |
| --- | --- |
| Vùng làm đáp án | 80: P.131a 50, P.130 25, P.127 5 |
| Biển không có vùng | 34: 28 P.102 (`road_entry`) và 6 biển áp cho đường hoặc làn khác (`not_ego_road`) |
| Không chắc | 5, không chấm điểm |
| Đã gộp hoặc loại | 10 |

Số liệu trên tính **sau khi Nhân duyệt** (27/11, [REVIEW_NHAN.md](REVIEW_NHAN.md)). Kết quả duyệt đã đưa vào JSON bằng `scripts/streetview_apply_human_review.py`:

- **`frame_start`** là frame xe đi ngang chân cột biển (định nghĩa của Nhân):
  - 69 vùng dùng frame Nhân chọn (`pass_source: human`);
  - các vùng còn lại lấy lúc biển ra khỏi ảnh cộng 28 frame;
  - giá trị cũ giữ ở `pass_frame_leave_image`.
- **Độ đồng thuận nhãn model với người** trên 31 mục checklist:

| Hạng mục | Đúng / số mục quyết được |
| --- | --- |
| Mã biển | 30/30 |
| Áp / không áp cho đường mình | 27/30 |
| Điểm kết thúc | 16/20 |

  Frame đi ngang biển lệch có hệ thống, trung vị khoảng 27 frame, do khác định nghĩa nên đã chuyển sang dùng định nghĩa của Nhân.
- **4 điểm kết thúc Nhân đánh `n` nhưng chưa ghi giá trị đúng** được đánh dấu `end_disputed`. Khi chấm điểm, báo cáo cả hai bản: có và không có các vùng này.

## Việc cần người làm: duyệt 31 mục

Kết quả dùng làm số "độ đồng thuận giữa nhãn mô hình và nhãn người" trong paper.

1. Mở [checklist.csv](checklist.csv). Mỗi dòng là một quy định, theo cột `group`:
   - `random`: 15 mục chọn ngẫu nhiên;
   - `changed_or_new`: 6 mục lượt 1 đã sửa hoặc mới thêm;
   - `round2_new`: 5 vùng gán bổ sung ở lượt 2;
   - `q4_negative`: 5 biển mà nhãn ghi là áp cho đường khác, hoặc không chắc. Đây là các ca khó nhất, cần xem kỹ.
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
