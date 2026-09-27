# scene/ — Scene Observation Graph

`graph.build(tracks, groups, ocr, events, states, class_map)` gom output của perception, geometry và events thành một đồ thị có id:

| Node | Thuộc tính |
| --- | --- |
| `S<track>` biển chính | `codes` top-k (mã QCVN, xác suất), `s`, `crops`, `group_id` |
| `SUB<track>` biển phụ | `code`, `lines` OCR, `parsed`, `crops` |
| `E<n>` sự kiện | `type`, `s`, `conf`, `crop`, `attrs` |

| Cạnh | Nghĩa |
| --- | --- |
| `S --has_subsign--> SUB` | Biển phụ gắn dưới biển chính (từ `perception.grouping`) |
| `S --before--> E` | Sự kiện nằm sau biển trên trục s (`video_end` luôn tính là sau, để MLLM luôn có lựa chọn "zone mở") |

Id node là id bằng chứng: Regulatory IR trích dẫn chúng trong `evidence` và `termination.event`, validator kiểm chúng có trong gói. Với **I4-oracle**, graph được dựng từ nhãn đúng D8 theo cùng định dạng, nên `packet.builder` không cần biết nguồn.

**Import:** `schemas`, `geometry`. **Dùng bởi:** `packet`, `pipeline`. **Người:** B. **Test:** `tests/test_scene_packet.py`.
