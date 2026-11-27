# Biển phụ trong tập train detector (star092304)

Nguồn ảnh là [star092304/Traffic-sign-detection-VietNam](https://huggingface.co/datasets/star092304/Traffic-sign-detection-VietNam) (CC-BY-4.0, 640×640). Tập gốc không gán biển phụ.

## Cách tạo nhãn

1. Với mỗi biển chính rộng ít nhất 30 px, tìm vùng chữ ngay dưới biển bằng PP-OCRv6 small det (`scripts/supp_find_star092304.py`). Kết quả là 5.272 ứng viên.
2. Lọc theo hình học: chữ nằm giữa biển, ngay dưới biển, không rộng quá 1,8 lần bề rộng biển. Bỏ ảnh gần trùng. Còn 3.614 ứng viên (`candidates_f.json`).
3. Gom ảnh trùng theo hash của cả bức ảnh (`dup_map.json`, dạng id → id đại diện), còn 2.772 ứng viên.
4. Sonnet đọc chữ trên cả 2.772 crop (`labels_all.csv`).

## Các cột của `labels_all.csv`

| Cột | Nội dung |
| --- | --- |
| `plate` | `yes` / `no` / `cut` (biển phụ bị cắt mất một phần) |
| `text` | Các dòng ngăn bằng ` / `; ký tự không chắc ghi `?` |
| `readable` | `yes` / `partly` / `no` |
| `kind` | `time`, `vehicle`, `distance`, `direction`, `exception`, `warning_text`, `other` |
| `lang` | `vi` / `foreign` |

## Số liệu

| | Số lượng |
| --- | --- |
| Crop có biển phụ | 1.306 (880 `yes`, 426 `cut`) |
| Đọc rõ hoàn toàn | 679 |
| Tiếng Việt và đọc rõ | 610 crop, nhưng chỉ **35 nội dung khác nhau** |

Tập ảnh được cắt từ ít video, nên cùng một tấm biển phụ lặp lại ở nhiều frame và nhiều độ phân giải. Khi báo cáo phải tách hai mức:
- theo crop: độ bền theo độ phân giải;
- theo tấm biển phụ duy nhất: n nhỏ.

Muốn có crop thì chạy lại script; ảnh crop không đưa vào git.

Nhãn do model đọc, chưa có người duyệt.
