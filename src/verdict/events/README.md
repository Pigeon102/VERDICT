# events/ — sự kiện kết thúc zone (X5)

Thu thập mọi **ứng viên** sự kiện có thể kết thúc một quy định, đặt trên trục s. Ưu tiên recall: MLLM chọn một sự kiện trong số ứng viên, ASP bác lựa chọn nếu có sự kiện hợp lệ và chắc chắn nằm sớm hơn.

| File | Việc | Trạng thái |
| --- | --- | --- |
| `collect.py` | `from_tracks`: mỗi biển đã track thành một sự kiện có kiểu = mã QCVN (DP.135, R.421…), thêm `same_family_sign` khi gặp biển cùng họ lần hai; `video_end`; `merge` sắp theo s và đánh id `E1, E2…` | Xong, có test |
| `intersection.py` | Sự kiện giao lộ: `peaks` + `from_scores` biến chuỗi điểm theo frame thành sự kiện; bộ phân loại học từ D6 là TODO | Chọn đỉnh xong; model TODO (tuần 5–7) |
| `features.py` | Đặc trưng theo frame (CLIP/DINOv2, tín hiệu vạch kẻ từ UFLDv2) | TODO |

Loại sự kiện hợp lệ lấy từ ontology (`schema.yaml` → `event_types` + mã biển trong `ends_at`). Output: `events.jsonl` (`schemas.io.Event`).

**Import:** `schemas`, `geometry`. **Dùng bởi:** `scene`, `pipeline`. **Người:** B. **Test:** `tests/test_geometry_events.py`.
