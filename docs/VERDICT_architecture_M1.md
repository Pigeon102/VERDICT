# VERDICT — Kiến trúc M1 (đã chốt)

> **Lịch sử (22/11/2026):** file này viết khi dự án còn chia M1 / M2 thành hai giai đoạn. Nay vùng hiệu lực và kết luận tuân thủ làm chung. Xem [final/01_proposal.md](final/01_proposal.md) và [final/05_ke_hoach.md](final/05_ke_hoach.md).

Chốt ngày 26/09/2026. Bản nháp đầy đủ, gồm cả phần để dành cho M2, nằm ở file `architecture` ở thư mục gốc.

```text
RGB → Scene Observation → Regulatory IR → Ontology → ASP → Regulatory Zone
```

Contribution của M1 không nằm ở encoder mới. Nó nằm ở cách biến bằng chứng thị giác thành một biểu diễn quy định **có cấu trúc, có provenance và kiểm chứng hình thức được**.

## Bốn quyết định đã chốt

1. **Không có MRT / typed Q-Former trong M1.** MLLM dùng cách E0: crop RGB + các khối có kiểu + Scene Observation Graph + subgraph QCVN, chạy zero/few-shot. Với ~300 episode (D8) và ~120 quy định gold, E0 là kiến trúc của M1 chứ không phải baseline tạm.
2. **Temporal localization không phải cổng lọc frame trước detector.** Nó chỉ dùng để tìm sự kiện kết thúc zone (X5) và giảm công gán nhãn.
3. **MLLM chỉ sinh Regulatory IR**, không sinh code ASP.
4. **Chuỗi kiểm chứng là Ontology → ASP.** `termination.event` trong IR là bắt buộc, để giữ provenance và để ASP kiểm được lựa chọn của MLLM.

## Sơ đồ

```mermaid
flowchart TB
    V["RGB dashcam"] --> P["Regulatory perception<br/>detect + track + VietOCR"]
    V --> EV["Sự kiện kết thúc<br/>X5"]
    V --> EGO["Ego road state<br/>s có σ"]
    P --> SOG["Scene Observation Graph"]
    EV --> SOG
    EGO --> SOG
    ONT["Ontology QCVN 41:2024"] --> SUB["Subgraph QCVN liên quan"]
    SOG --> PK["Gói bằng chứng E0"]
    SUB --> PK
    PK --> M["MLLM parser"]
    M --> IR["Regulatory IR"]
    IR --> OV["Ontology validator"]
    OV -->|hợp lệ| ASP["ASP: zone + kiểm chứng"]
    OV -->|không hợp lệ| AB["Abstain + lý do"]
    ASP --> Z["Regulatory Zone + trace"]
    ASP --> AB
```

## Thành phần

| Thành phần | Đầu vào | Đầu ra | Cách làm | Thí nghiệm | Người |
| --- | --- | --- | --- | --- | --- |
| Regulatory perception | Frame RGB | Track biển chính + biển phụ, crop nét nhất, chữ đã chuẩn hoá | YOLO26-M + tracker ultralytics + VietOCR + grammar | X1, X2 | B |
| Sự kiện kết thúc | Frame RGB + track từ X1 | Sự kiện ứng viên: nút giao (kèm loại), biển hết cấm, R.420/R.421, biển cùng họ | TemporalMaxer/ActionFormer trên feature cache; biển lấy từ X1 | X5 | B |
| Ego road state | Frame RGB | s_t và σ_t (độ bất định) | Visual odometry + Depth Anything 3 | X4 | B |
| Scene Observation Graph | Output 3 thành phần trên | Node: biển, biển phụ, sự kiện; cạnh: `has_subsign`, `located_at(s)`, `visible_at(t)`, `before/after` | Script ghép, không học | — | B |
| Subgraph QCVN | Mã biển ứng viên từ detector | Nghĩa, biển phụ hợp lệ, `ends_at`, ưu tiên | Truy vấn ontology, không học | — | A |
| Gói bằng chứng E0 | Scene Observation Graph + subgraph QCVN | Crop ảnh + JSON có kiểu, mỗi mục có id | Theo `evidence_packet.schema.json` | — | A (schema), B (dựng) |
| MLLM parser | Gói bằng chứng | Regulatory IR | MLLM open-weight 3–8B, đầu ra ràng buộc theo schema, zero/few-shot | X3 | B |
| Ontology validator | Regulatory IR | IR hợp lệ, hoặc lý do bị loại | Kiểm tra kiểu và logic (bên dưới) | X3, X6 | A |
| ASP | IR hợp lệ + fact ontology | Zone, trace, abstain có lý do | clingo | X6 | A (rule), B (chạy) |

## Regulatory IR

```json
{
  "regulation_id": "R17",
  "semantic": {"sign": "P.123a", "type": "no_left_turn"},
  "scope": {"lane": ["unknown"], "vehicle": ["all"]},
  "condition": {"time": {"from": "07:00", "to": "09:00"}},
  "start": {"event": "S17", "offset_m": 0},
  "termination": {"type": "intersection", "event": "E1"},
  "evidence": ["S17", "SUB17", "E1"],
  "confidence": 0.91
}
```

`termination.event` phải là một id có trong gói bằng chứng, hoặc `open` (video kết thúc trước khi gặp sự kiện kết thúc), hoặc `unknown`.

## Ontology validator kiểm gì

| Loại | Kiểm tra |
| --- | --- |
| Ngữ nghĩa | Mã biển có trong ontology; `type` khớp với mã biển; loại xe, loại điều kiện nằm trong enum |
| Biển phụ | Loại biển phụ được phép đi với biển chính đó; giá trị đúng kiểu (giờ, mét) |
| Kết thúc | `termination.type` nằm trong `ends_at` của họ biển; `termination.event` tồn tại trong gói và đúng loại đã khai |
| Logic | Điểm bắt đầu trước điểm kết thúc; không tự mâu thuẫn giữa các trường |
| Provenance | Mọi id trong `evidence` đều có trong gói |

IR không qua validator thì không vào ASP; hệ thống abstain và ghi lý do.

## ASP làm gì

- Tính zone: từ `start` đến `termination.event`, dựa trên s của các sự kiện.
- Kiểm lại lựa chọn kết thúc của MLLM: có sự kiện hợp lệ nào sớm hơn mà confidence cao không.
- Abstain khi thiếu tiền đề bắt buộc hoặc khi s tại biên zone có σ quá lớn.
- Xuất trace chỉ về bằng chứng và điều khoản trong ontology.

## Ego road state trong M1

Chỉ cần s_t và σ_t. Zone là khoảng trên trục s tương đối so với xe, nên không cần GPS. Tốc độ, hướng và các thành phần khác của ego state thuộc M2. Ở M2, tốc độ phải đi kèm độ bất định, và vi phạm tốc độ sẽ abstain khi độ bất định lớn.

## Đánh giá

| Thí nghiệm | Mục đích |
| --- | --- |
| X3, I0–I4 | Đóng góp của từng phần trong gói bằng chứng; I3/I4 phải thắng I2 (mức MapDR) |
| X3, I4-oracle | Gói dựng từ nhãn đúng (D8): tách lỗi perception khỏi lỗi suy luận, ngang setting của MapDR |
| X6, A / C / G / E | Zone theo frame vs theo s; MLLM phán thẳng vs IR + ASP; có/không có validator + ASP; có/không có abstain |

## Để dành cho M2

| Hạng mục | Mở khi nào |
| --- | --- |
| E1/E2: encoder học được, typed Q-Former | Pipeline M1 đã sinh được dữ liệu silver đủ lớn và E0 chạm trần |
| Vòng chiếu zone ngược về ảnh để VLM tự kiểm | Có hình học mặt đường đủ tin cậy; phải có ablation chứng minh có ích |
| Nhánh agent / hành vi và kết luận vi phạm | Sau khi M1 xong |
| Vạch kẻ đường, đèn giao thông trong regulatory perception | Sau M3 của kế hoạch (P2) |
| Định vị toàn cục (bản đồ, OpenStreetMap) | Khi cần s theo mét thật hoặc thông tin loại đường |
