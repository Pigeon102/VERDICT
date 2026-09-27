# geometry/ — trạng thái đường của xe (X4)

Video chỉ có RGB, không có GPS/CAN. Zone chỉ cần **thứ tự** và **khoảng cách tương đối** trên trục dọc đường s ("sự kiện kết thúc nằm sau biển bao nhiêu mét"), nên X4 đo độ đúng thứ tự và sai số tương đối, không đo pose tuyệt đối.

| File | Việc | Trạng thái |
| --- | --- | --- |
| `ego_s.py` | `estimate(video, method)` → danh sách `EgoState(frame, s, sigma)`; `constant_speed` là baseline để test đường ống; `s_at(states, frame)` | `constant_speed` xong; `vo_depth`, `ground_plane` TODO (tuần 5–6) |
| `sign_position.py` | s của biển = s tại frame cuối của track (lúc biển ra khỏi khung hình) | Xấp xỉ M1; hiệu chỉnh theo chiều cao box là TODO |

Output: `ego_s.csv` (`frame,s,sigma`). σ được đưa vào ASP gián tiếp qua độ tin cậy sự kiện; dải bất định của zone tính ở `eval` (ZoneIoU tách lõi chắc chắn và dải bất định).

**Import:** `schemas`. **Dùng bởi:** `events`, `scene`. **Người:** B. **Test:** `tests/test_geometry_events.py`.
