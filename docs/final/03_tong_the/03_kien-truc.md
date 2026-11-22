<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 3). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="kien-truc" class="section tab" hidden="">

## Kiến trúc hệ thống

Đi ngược từ đầu ra: hệ thống kết luận gì, ASP cần fact gì, ai tạo từng fact, đi qua kênh nào.

### 3.1 Các quyết định đã chốt (22/11/2026)

<div class="tbl">

| \# | Quyết định | Nội dung |
|----|----|----|
| D1 | Đầu ra | Vùng hiệu lực + quy định theo làn; 4 loại vi phạm (tab 1); không có tốc độ |
| D2 | Hợp đồng fact | Bảng 3.3 |
| D3 | Phân loại D / H / I | Bảng 3.4; VLM trả lời Q1–Q7 |
| D4 | Perception | P1–P10 (tab 4) |
| D5 | Bằng chứng cho VLM | Bảng ở tab 6 |
| D6 | Hệ quy chiếu | Frame gốc; trục s từ VO với thang đo từ depth MoGe; hệ thế giới W; ID theo tiền tố |

</div>

### 3.2 Luồng tổng

```mermaid

flowchart LR
  V[Video RGB] --> P5[P5 Hình học đườngMoGe-2, Mask2Former, VO]
  V --> P1[P1 BiểnYOLO26-M + tracker]
  V --> P9[P9 Xedetector + tracker W + ReID]
  P5 --> P6[P6 Làn]
  P5 --> P7[P7 Vị trí biển]
  P1 --> P7
  P1 --> P3[P3 OCRv6 det/rec + VietOCR]
  P1 --> P2[P2 Biển ghép]
  P3 --> P2
  P1 --> P4[P4 Biển phụ]
  P5 --> P8[P8 Nút giao / ngõ hẻm]
  P5 --> P9
  P6 --> P9
  P1 --> P10[P10 Ngữ cảnh]
  P9 --> P10
  P2 & P3 & P4 & P6 & P7 & P8 & P9 & P10 --> ST[(Kho thực thểID, frame, s, sym, geo, feat, crop)]
  ST -->|fact D, H| ASP[Ontology + ASP]
  ST -->|Q1–Q7: sym/geo chữ + token latent| HUB[Latent hub] --> VLM[Qwen3.5-4B]
  VLM -->|IR JSON có ID| VAL[Validator] --> ASP
  ASP --> OUT[Vùng hiệu lực · quy định theo làn · Violation / Compliant / Abstain · trace]
```

### 3.3 Hợp đồng fact cho ASP

Khoảng cách là số nguyên đơn vị 0,1 m (`s_scale = 10`). Mỗi fact có xác suất; giá trị T / F / U theo mục 2.4.

<div class="tbl">

| Predicate | Nghĩa | Loại | Bên tạo | Dùng cho |
|----|----|----|----|----|
| `regulation(R,Code)` | Quy định và mã | H | P1 | Vùng |
| `param(R,K,V)` | Tham số (số trên biển) | H | P3 | Vùng |
| `supp(R,Kind,Value)` | Nội dung và nghĩa biển phụ | I (VLM đọc) + H (OCR kiểm đồng thuận) | VLM Q3, P3, P4 | Vùng |
| `panel(R,I,Value,VehTypes)` | Ô thứ I | H (số) + I (loại xe) | P2, P3, VLM Q2 | Làn |
| `panel_lane(R,I,L)` | Ô I ↔ làn L | D / I | Code (Mệnh đề 6), VLM Q1 | Làn |
| `applies_to_ego_road(R)` | Biển áp cho phần đường của mình | D / I | P7, VLM Q4 | Vùng |
| `pass_s(R,S)` | Xe mình qua biển tại s | D | P7 | Vùng |
| `event(E,S,Conf)` | Có chỗ mở (nút giao / ngõ hẻm) | H | P8 | Vùng |
| `event_kind(E,junction|alley)` | Loại chỗ mở | I | VLM Q5 | Vùng |
| `end_sign(E,Code,S)`, `same_family(E,R,S)` | Biển kết thúc / biển cùng họ | H + D | P1, code | Vùng |
| `lanes(Sbin,N)`, `lane_dir(Sbin,L,Dir)` | Số làn và chiều theo đoạn s | H + D | P6 | Làn |
| `ego_enters(R,T)` | Xe mình qua điểm đi vào | D | P5, P7 | Vi phạm |
| `vehicle(V,Class)` | Loại xe theo `vehicle_types` | H | P9 | Vi phạm |
| `veh_at(V,T,S,Lat)` | Vị trí | D | P9 + P5 | Vi phạm |
| `veh_lane(V,T,L)` | Làn của xe (xác suất) | D | P9 + P6 | Vi phạm |
| `veh_stationary(V,T0,T1)` | Đứng yên liên tục, cùng ID | D | P9 | Vi phạm |
| `veh_parked(V)` / `veh_stopped_only(V)` | Đỗ hay chỉ dừng | I | VLM Q6 | Vi phạm |
| `exception(V,R,Kind)` | Ngoại lệ | I | VLM Q7 (+P10) | Vi phạm |

</div>

### 3.4 Hệ quy chiếu và ID

<div class="tbl">

| Thứ | Định nghĩa | Bên tạo | Hiện trạng |
|----|----|----|----|
| Thời gian | Chỉ số frame gốc; t = frame / fps | Đọc video | <span class="pill p-have">có</span> |
| Hệ thế giới W | Gốc tại camera ở frame 0; trục y hướng xuống (theo OpenCV) | P5 (VO) | <span class="pill p-part">có, ngoài package</span> |
| Thang đo | Độ dài bước VO từ điểm 3D theo mét của MoGe (tab 4, P5) | P5 | <span class="pill p-miss">chưa</span> (đang dùng tốc độ overlay) |
| Trục s | Độ dài cung của quỹ đạo đã làm trơn, kèm σ | P5 | <span class="pill p-miss">pipeline đang dùng tốc độ hằng số</span> |
| ID | `S` biển, `P` ô, `U` biển phụ, `E` sự kiện, `L` ranh giới làn, `V` xe, `ego`. Duy nhất trong video, không đổi giữa các bước | Kho thực thể | <span class="pill p-part">có cho S, E</span> |

</div>

### 3.5 Kho thực thể (giao diện chung)

    {
      "id": "P2", "type": "panel", "parent": "S3",
      "source": {"module": "P2.panels", "version": "0.1.0", "model_sha": "…"},
      "frames": [212, 215, 218],
      "sym": {"content": {"number": 0.94, "pictogram": 0.04, "arrow": 0.02},
              "ocr_digits": [["60", 0.91], ["80", 0.06]], "order": 2, "n_panels": 3},
      "geo": {"s": 41.2, "lat": 6.8, "height": 2.4, "sigma_s": 1.1},
      "feat_ref": {"file": "feat/P2.npz", "keys": ["yolo_roi_256x2x2", "ctc_ptilde"]},
      "crops": ["crops/P2_f215.jpg"]
    }

Mọi module chỉ giao tiếp qua kho này, với khóa chung là frame, s và ID. Fact loại D và H được sinh bằng code từ kho. Fact loại I đi qua VLM, rồi qua validator.

</div>
