# packet/ — gói bằng chứng cho MLLM (X3, novelty chính)

`builder.build(graph, sign_id, onto, variant)` dựng `EvidencePacket` cho **một** ứng viên quy định (một nhóm biển). Mỗi mức thêm một khối thông tin, để ablation X3 đo đóng góp của từng khối:

| Biến thể | Nội dung gói | So sánh |
| --- | --- | --- |
| I0 | Chuỗi frame thô (`i0_num_frames`) | MLLM end-to-end |
| I1 | + crop biển chính và biển phụ | Tác dụng của detect + track |
| I2 | + top-k mã detector + OCR đã chuẩn hoá | Ngang mức thông tin của MapDR |
| I3 | + `s_sign` + timeline sự kiện sau biển (≤ `max_events`) | Đóng góp của biểu diễn theo trục s |
| I4 | + subgraph QCVN, timeline lọc theo `ends_at` của các mã top-k (+ `video_end`), đầu ra ràng buộc | Đầy đủ VERDICT |
| I4-oracle | Như I4, graph dựng từ nhãn đúng D8 | Tách lỗi perception khỏi lỗi suy luận |

Lọc timeline ở I4 dùng **hợp** `ends_at` của top-k mã, không chỉ mã top-1, để lỗi phân loại detector không xoá mất sự kiện đúng.

Schema gói do ontology sinh (`ontology/build/evidence_packet.schema.json`, giao diện I1 giữa A và B).

**Import:** `schemas`, `ontology`. **Dùng bởi:** `mllm`, `validator`, `reasoning`, `pipeline`. **Người:** B. **Test:** `tests/test_scene_packet.py`.
