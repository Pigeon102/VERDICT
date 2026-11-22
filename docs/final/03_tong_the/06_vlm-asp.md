<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 6). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="vlm-asp" class="section tab" hidden="">

## VLM và ASP

### 6.1 Bảy câu hỏi cho VLM (chỉ fact loại I)

<div class="tbl">

| Q | Khi nào hỏi | JSON trả về | Bằng chứng (sym/geo chữ + token latent) | Ảnh |
|----|----|----|----|----|
| Q1 | Mệnh đề 6 không quyết định được π | `{"mapping":[{"panel":"P1","lane":"L1"},…] | "unknown","evidence":[…]}` | P2 (ô, sơ đồ làn trên biển), P6 (làn, loại vạch, bề rộng), P7 (kiểu đặt) | Crop biển; frame làn rõ nhất |
| Q2 | Ô có nội dung "hình xe" | `{"panel":"P2","vehicle_types":["truck","bus"],"evidence":[…]}` | P2, P3 | Crop ô |
| Q3 | **Mọi biển phụ** (VLM là bộ đọc chính của R2 / R3) | `{"supp":"U4","lines":["6:00 - 9:00",…],"kind":"time_window","value":[{"from":"06:00","to":"09:00"},…]}` | P4 (biển phụ thuộc biển chính nào). **Không đưa chuỗi OCR** (đã thấy lỗi chép chữ); OCR chỉ dùng để kiểm đồng thuận sau | Crop biển phụ, phóng tới ≥ 448 px chiều cao |
| Q4 | P7 không chắc biển có áp cho đường mình | `{"sign":"S3","applies":true|false|"unknown"}` | P1, P7 (kiểu đặt, pháp tuyến, tỉ lệ mặt sau), P5, P6 | Crop + frame |
| Q5 | Mỗi chỗ mở E của P8 | `{"event":"E2","kind":"junction|alley|unknown"}` | P8 (thuộc tính), P5 | Frame quanh E |
| Q6 | Xe đứng yên trong vùng P.131a | `{"vehicle":"V7","state":"parked|stopped|unknown"}` | P9 (thời gian đứng yên, khoảng cách tới lề, làn, lớp `Parking`) | Crop xe |
| Q7 | Xe đứng yên trong vùng P.130 / P.131a | `{"vehicle":"V7","exception":"none|bus_stop|red_light|congestion|unknown"}` | P10, P9 | Frame quanh xe |

</div>

Mọi câu trả lời có trường `evidence` (danh sách ID). Validator từ chối nếu:

- ID không có trong gói bằng chứng;
- giá trị ngoài miền cho phép;
- mâu thuẫn với fact loại D (ví dụ gán ô cho làn không tồn tại).

### 6.2 `asp/verdict.lp` (phác thảo, viết sau khi Nhân chốt ngoại lệ)

    % ---- giá trị ba trị từ xác suất và ngưỡng (Mệnh đề 1)
    val(F, t) :- fact(F, P), thr(F, T), P >= T.
    val(F, f) :- fact(F, P), thr(F, T), P <= 1000 - T.          % xác suất x1000
    val(F, u) :- premise(F), not val(F, t), not val(F, f).

    % ---- trong vùng
    in_zone(V, R, T) :- veh_at(V, T, S, _), zone(R, S0, S1), S0 <= S, S < S1,
                        lane_ok(V, R, T).
    lane_ok(V, R, T) :- zone(R, _, _), not lane_rule(R).
    lane_ok(V, R, T) :- lane_rule(R), panel_lane(R, I, L), veh_lane(V, T, L).

    % ---- P.130 cấm dừng và đỗ
    viol(V, R, T0, T1) :- regulation(R, p130), veh_stationary(V, T0, T1),
                          in_zone(V, R, T0), in_zone(V, R, T1),
                          not exception_any(V, R), decisive_known(V, R).

    % ---- P.131a cấm đỗ: cần thêm veh_parked
    viol(V, R, T0, T1) :- regulation(R, p131a), veh_stationary(V, T0, T1),
                          in_zone(V, R, T0), val(parked(V), t),
                          not exception_any(V, R), decisive_known(V, R).

    % ---- R.412 làn dành riêng
    viol(V, R, T, T)   :- regulation(R, Code), reserved_for(Code, C), in_lane_of(V, R, T),
                          vehicle(V, C2), C2 != C, decisive_known(V, R).

    % ---- P.127c đi sai làn theo loại xe
    viol(V, R, T, T)   :- regulation(R, p127c), vehicle(V, C), veh_lane(V, T, L), in_zone(V, R, T),
                          panel_lane(R, I, L), not panel_allows(R, I, C), decisive_known(V, R).

    % ---- P.101 / P.102 xe mình đi vào
    viol(ego, R, T, T) :- regulation(R, Code), road_entry(Code), ego_enters(R, T),
                          val(applies(R), t).

    % ---- từ chối có lý do
    abstain(V, R, F) :- candidate(V, R), premise_of(V, R, F), val(F, u).
    decisive_known(V, R) :- candidate(V, R), not abstain(V, R, _).
    compliant(V, R)  :- candidate(V, R), decisive_known(V, R), not viol(V, R, _, _).

<div class="note">

**Cần Nhân chốt từ văn bản:**

- định nghĩa "dừng xe" và "đỗ xe" (Luật TTATGT), dùng cho Q6;
- các ngoại lệ hợp lệ của P.130 / P.131a;
- thời gian đứng yên tối thiểu để tính là "dừng";
- R.412e (làn buýt vạch đứt: xe khác được đi nhưng phải nhường), cần một luật riêng.

</div>

### 6.3 Test ASP

- Mỗi luật vi phạm có ít nhất 4 kịch bản fact viết tay:
  - vi phạm;
  - tuân thủ;
  - từ chối (thiếu từng tiền đề quyết định, mỗi tiền đề một kịch bản);
  - ngoại lệ.
- Kiểm tra đột biến (`scripts/asp_mutation_check.py` đã có): bỏ một điều kiện trong luật thì ít nhất một test phải thất bại.

</div>
