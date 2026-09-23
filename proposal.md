# VERDICT: Vision-Language Enforcement and Regulatory Zone Detection with Inferential Compliance Tracking

## 1. Tóm tắt đề tài

Đề tài VERDICT hướng tới xây dựng một hệ thống AI có khả năng chuyển đổi video giao thông từ camera thành một **phán quyết tuân thủ luật giao thông có căn cứ và giải thích được**.

Khác với các hệ thống Traffic Sign Recognition truyền thống, bài toán của VERDICT không dừng ở việc nhận diện “biển báo gì”, mà tập trung vào hai câu hỏi:

1. **Một quy định giao thông có hiệu lực ở đâu và trong khoảng không gian–thời gian nào?**
2. **Với bằng chứng quan sát được từ camera, phương tiện có thực sự vi phạm quy định đó hay không?**

Để giải quyết hai câu hỏi này, đề tài xây dựng một pipeline thống nhất gồm ba tầng chính:

$$
\textbf{Perception}
\rightarrow
\textbf{Regulatory Grounding}
\rightarrow
\textbf{Symbolic Compliance Verification}
$$

Trong đó, **Regulatory Zone** là đối tượng nghiên cứu trung tâm của tầng grounding: mỗi quy định được biểu diễn như một vùng hiệu lực gắn với tọa độ dọc đường, lane, điều kiện thời gian và ngữ cảnh liên quan. Hệ thống sử dụng biểu diễn road-centric/BEV như một lớp hình học trung gian để liên kết biển báo, làn đường và quỹ đạo phương tiện.

Ở tầng cuối, các thông tin thu được từ video được chuyển thành các fact có cấu trúc và đưa vào **Answer Set Programming (ASP)**. ASP thực hiện defeasible reasoning trên các quy tắc giao thông, xử lý các trường hợp luật chồng lấn, ngoại lệ và thiếu bằng chứng. Hệ thống không bắt buộc phải đưa ra phán quyết khi bằng chứng không đủ; thay vào đó, có thể trả về trạng thái **Abstain/Unknown** cùng với lý do và chuỗi bằng chứng.

Mục tiêu cuối cùng là xây dựng một hệ thống từ **video → regulatory state → vehicle trajectory → legal reasoning → explainable verdict**, thay vì chỉ tối ưu riêng lẻ cho từng bài toán detection, tracking hoặc VLM.

---

# 2. Động cơ và vấn đề nghiên cứu

Các hệ thống giao thông hiện nay thường được xây dựng xoay quanh các bài toán perception như Traffic Sign Recognition, object detection và multi-object tracking. Tuy nhiên, việc nhận diện đúng một biển báo chưa đồng nghĩa với việc hệ thống hiểu đúng quy định mà biển báo tạo ra.

Một biển báo chỉ có ý nghĩa pháp lý khi đồng thời biết được:

* nội dung của biển chính và biển phụ;
* biển áp dụng cho khu vực/làn đường nào;
* quy định bắt đầu từ đâu;
* quy định kết thúc ở đâu;
* quy định có điều kiện theo thời gian hoặc hoàn cảnh hay không;
* phương tiện nào đang nằm trong phạm vi điều chỉnh;
* hành vi của phương tiện có vi phạm quy định hay không.

Do đó, VERDICT xem traffic-law understanding như một bài toán **grounded regulatory reasoning**, trong đó perception chỉ là bước tạo bằng chứng cho một quá trình suy luận tiếp theo.

Đặc biệt, proposal tập trung vào hai khoảng trống:

### 2.1. Regulatory Zone Grounding

Hệ thống TSR truyền thống thường xử lý theo từng frame. Biểu diễn theo frame khiến phạm vi hiệu lực của quy định phụ thuộc vào tốc độ xe, frame rate và thời điểm camera nhìn thấy biển.

VERDICT thay thế frame-centric representation bằng một **road-centric regulatory representation**. Thay vì nói:

$$
Rule\ active\ at\ frame\ t
$$

hệ thống biểu diễn:

$$
Rule\ active\ for\ s \in [s_{start},s_{end}]
$$

trên hệ tọa độ dọc đường \(s\).

Vì vậy, đối tượng nghiên cứu không còn là một biển báo đơn lẻ mà là:

$$
R = (Semantics, Zone, Scope, Conditions, Priority)
$$

trong đó:

* `Semantics`: nội dung và ý nghĩa của regulation;
* `Zone`: phạm vi không gian;
* `Scope`: lane/road segment/phương tiện chịu tác động;
* `Conditions`: điều kiện áp dụng;
* `Priority`: thứ bậc khi các quy định chồng lấn hoặc mâu thuẫn.

### 2.2. Evidence-aware Compliance Reasoning

Một VLM có thể nhận biết biển báo và thậm chí mô tả một cảnh giao thông, nhưng việc sinh trực tiếp một kết luận “vi phạm/không vi phạm” dễ tạo ra phán quyết khó kiểm chứng.

VERDICT tách **semantic understanding** và **legal decision-making**:

$$
Visual\ Evidence
\rightarrow
Structured\ Facts
\rightarrow
ASP\ Reasoning
\rightarrow
Verdict
$$

VLM không đóng vai trò “judge”. VLM chỉ chịu trách nhiệm chuyển thông tin thị giác phi cấu trúc thành fact có cấu trúc. Quyết định cuối cùng được thực hiện bởi tầng symbolic reasoning.

---

# 3. Mục tiêu

## Mục tiêu tổng quát

Xây dựng một framework AI có khả năng xác định phạm vi hiệu lực của quy định giao thông trong video, tái dựng trạng thái quy định theo không gian–thời gian, liên kết trạng thái đó với quỹ đạo phương tiện và thực hiện suy luận tuân thủ bằng Answer Set Programming.

## Các mục tiêu cụ thể

**M1 — Regulatory Zone Grounding**

Định nghĩa và xây dựng phương pháp xác định phạm vi hiệu lực của regulation trên road coordinate thay vì chỉ trên video frames.

**M2 — Structured Traffic Regulation Representation**

Xây dựng representation thống nhất cho biển chính, biển phụ, lane, vehicle, trajectory và regulatory zone.

**M3 — Visual-to-Symbolic Translation**

Sử dụng VLM để giải mã ngữ nghĩa của biển báo, đặc biệt là quan hệ giữa biển chính và biển phụ, sau đó chuyển thành các predicate có thể được kiểm chứng bằng logic.

**M4 — Defeasible Compliance Reasoning**

Xây dựng tầng ASP để suy luận trên regulation, trajectory và contextual facts, bao gồm xử lý ngoại lệ, thứ bậc ưu tiên và các regulation chồng lấn.

**M5 — Evidence-aware Abstention**

Cho phép hệ thống từ chối phán quyết khi evidence không đủ hoặc mâu thuẫn, thay vì buộc một mô hình học sâu phải đưa ra dự đoán.

**M6 — End-to-End Evaluation**

Đánh giá toàn bộ pipeline từ visual grounding đến final compliance verdict thay vì chỉ đánh giá từng component riêng lẻ.

---

# 4. Research Problem Formulation

Cho một video giao thông:

$$
V = \{I_1,I_2,\ldots,I_T\}
$$

hệ thống cần xây dựng một biểu diễn thế giới:

$$
W = \{Objects, Lanes, Trajectories, Signs, Signals\}
$$

sau đó suy ra tập regulatory states:

$$
\mathcal{R} =
\{R_1,R_2,\ldots,R_N\}
$$

Mỗi regulation được biểu diễn bởi:

$$
R_i =
(Sem_i,
[s_i^{start},s_i^{end}],
L_i,
C_i,
P_i)
$$

và trajectory của phương tiện \(v\) được biểu diễn:

$$
\tau_v =
\{(s_t,l_t,a_t,\ldots)\}_{t=1}^{T}
$$

Bài toán compliance verification được định nghĩa:

$$
Verdict(v,R,\tau_v,E)
\rightarrow
\{Violation, Compliant, Abstain\}
$$

trong đó \(E\) là tập visual evidence và symbolic facts.

Một quyết định `Violation` chỉ được sinh khi các tiền đề cần thiết của regulation được chứng minh bởi evidence. Nếu các điều kiện quyết định chưa được xác định, hệ thống trả về `Abstain`.

```mermaid
flowchart LR
    V["V = {I1, I2, ..., IT}<br/>(traffic video)"] --> W["World representation W<br/>{Objects, Lanes, Trajectories, Signs, Signals}"]
    W --> R["Regulatory states<br/>R = {R1, R2, ..., RN}<br/>Ri = (Sem, [s_start,s_end], L, C, P)"]
    W --> TAU["Vehicle trajectory τv<br/>{(s_t, l_t, a_t, ...)}"]
    R --> VER["Verdict(v, R, τv, E)"]
    TAU --> VER
    E["Evidence E<br/>(visual + symbolic facts)"] --> VER
    VER --> OUT{"Violation /<br/>Compliant /<br/>Abstain"}
```

---

# 5. Pipeline tổng thể

Pipeline được tổ chức thành một chuỗi E2E:

```mermaid
flowchart TD
    V[Raw Traffic Video]
    V --> S1

    subgraph S1["1. Scene Reconstruction"]
        direction TB
        S1a["objects / lanes / signs<br/>traffic lights / motion"]
    end

    S1 --> S2

    subgraph S2["2. Road-centric Representation"]
        direction TB
        S2a["camera → road / BEV"]
        S2b["ego-motion + depth"]
        S2c["longitudinal coordinate s<br/>+ lane assignment"]
        S2a --> S2b --> S2c
    end

    S2 --> S3A
    S2 --> S3B

    subgraph S3A["3A. Sign Semantics"]
        direction TB
        S3Aa["main sign +<br/>supplementary sign"]
        S3Ab["→ regulation facts"]
        S3Aa --> S3Ab
    end

    subgraph S3B["3B. Vehicle State"]
        direction TB
        S3Ba["detection + tracking"]
        S3Bb["trajectory"]
        S3Ba --> S3Bb
    end

    S3A --> S4
    S3B --> S4

    subgraph S4["4. Regulatory Zone Grounding"]
        direction TB
        S4a["sign location"]
        S4b["start / active zone / end"]
        S4c["lane scope"]
        S4d["temporal / contextual conditions"]
        S4a --> S4b --> S4c --> S4d
    end

    S4 --> S5

    subgraph S5["5. Regulatory State Construction"]
        direction TB
        S5a["active rules at (s, t)"]
        S5b["applicable to vehicle v"]
        S5a --> S5b
    end

    S5 --> S6

    subgraph S6["6. ASP Compliance Verification"]
        direction TB
        S6a["QCVN rules"]
        S6b["exceptions"]
        S6c["precedence"]
        S6d["defeasible reasoning"]
        S6a --> S6b --> S6c --> S6d
    end

    S6 --> S7

    subgraph S7["7. Verdict + Evidence"]
        direction TB
        S7a["COMPLIANT"]
        S7b["VIOLATION"]
        S7c["ABSTAIN / UNKNOWN"]
        S7d["+ explanation trace"]
    end
```

Đây là pipeline nghiên cứu chính của đề tài. Các model cụ thể chỉ là implementation choices bên trong từng stage.

---

# 6. Vai trò của từng component

## 6.1. Scene Reconstruction

Input:

$$
Video
$$

Output:

$$
Scene_t =
\{Objects_t,Lanes_t,Signs_t,Signals_t,Motion_t\}
$$

Nhiệm vụ là xây dựng mô tả cấu trúc của cảnh.

Các model detection/tracking khác nhau có thể được thay thế trong cùng interface này.

**Contribution không phải là một detector mới.**

Contribution là tạo ra structured scene representation đủ để phục vụ regulatory reasoning.

---

## 6.2. Road-centric / BEV Representation

BEV không được xem là contribution độc lập.

Vai trò của BEV là làm **geometric bridge** giữa perception và regulatory grounding.

Từ ảnh camera:

$$
(x_{pixel},y_{pixel})
$$

chuyển thành:

$$
(s,l)
$$

trong đó \(s\) là longitudinal road coordinate và \(l\) là lane/road-local coordinate.

BEV hoặc road-centric representation giúp biểu diễn các quan hệ:

$$
vehicle \rightarrow lane
$$

$$
sign \rightarrow lane
$$

$$
vehicle \rightarrow s
$$

$$
sign \rightarrow s
$$

Do đó BEV chỉ là **supporting representation** cho Regulatory Zone.

---

## 6.3. Sign Semantics

Input:

* sign crop;
* supplementary sign;
* surrounding visual context.

Output:

```text
sign(sign_01, no_left_turn)
supplement(sign_01, except_bus)
condition(sign_01, weekday)
```

VLM được dùng để giải mã semantics của biển, đặc biệt trong các trường hợp biển chính và biển phụ phải được hiểu cùng nhau.

VLM không được phép trực tiếp sinh final verdict.

---

## 6.4. Vehicle State Estimation

Detection + tracking tạo:

```text
vehicle(car_17)
lane(car_17, lane_2)
position(car_17, s=83)
trajectory(car_17, ...)
```

Thông tin này là đầu vào cho compliance verification.

Tracking không phải contribution riêng; nhiệm vụ của nó là cung cấp **temporally consistent state** cho tầng reasoning.

---

# 7. Core Contribution 1 — Regulatory Zone Grounding

Đây là contribution trung tâm thứ nhất của đề tài.

Thay vì nhận diện regulation trên từng frame, VERDICT định nghĩa regulation như một đối tượng có phạm vi hiệu lực trong road coordinate.

## 7.1. Regulatory Zone

Một zone:

$$
Z_i =
[s_i^{start}, s_i^{end}]
$$

được gắn với:

* regulation semantics;
* applicable lane;
* contextual condition;
* temporal condition;
* termination event;
* priority.

Ví dụ:

```text
regulation R1:
type = no_left_turn
start = s=120m
end = s=285m
lanes = {2,3}
condition = ...
```

## 7.2. S-anchored annotation

Dataset được annotate theo:

$$
s_{start},s_{end}
$$

thay vì chỉ:

$$
frame_{start},frame_{end}
$$

Điều này tạo ra benchmark có ý nghĩa vật lý đối với road scene.

## 7.3. Research output

Contribution không chỉ là dataset.

Nó gồm:

1. định nghĩa formal cho Regulatory Zone;
2. annotation protocol;
3. road-coordinate representation;
4. grounding algorithm;
5. evaluation protocol.

---

# 8. Core Contribution 2 — Visual-to-Symbolic Regulatory Reasoning

Đây là contribution trung tâm thứ hai.

Hệ thống chuyển từ:

$$
Visual\ Observation
$$

sang:

$$
Logical\ Facts
$$

Ví dụ:

```text
sign(sign_01, no_left_turn).
located(sign_01, s=120).
applies_to(sign_01, lane_2).
vehicle(car_17, lane_2).
vehicle_turn(car_17, left).
zone_active(sign_01, car_17).
```

Sau đó ASP sử dụng các facts trên cùng với các rule được formalize từ QCVN 41.

Mục tiêu không phải tạo ra một “black-box legal classifier”, mà tạo ra một **verifiable reasoning process**.

---

# 9. Answer Set Programming và Defeasible Reasoning

ASP là symbolic reasoning core của hệ thống.

Một regulation có thể được mô hình hóa dưới dạng rule:

```text
violation(V, R) :-
    applicable(V, R),
    performs_forbidden_action(V, R),
    not exception(V, R).
```

```mermaid
flowchart TD
    VO["Visual Observation<br/>(sign crop, context)"] --> VLM[VLM Parsing]
    VLM --> FACTS["Structured Facts<br/>sign(...), located(...), applies_to(...),<br/>vehicle(...), vehicle_turn(...), zone_active(...)"]
    FACTS --> ASP["ASP Reasoning<br/>(clingo)"]
    RULES["QCVN 41 Rules<br/>+ Exceptions + Priority"] --> ASP

    ASP --> CHECK1{"applicable(V,R)?"}
    CHECK1 -- no --> NOVIOL[Not applicable]
    CHECK1 -- yes --> CHECK2{"performs_forbidden_action(V,R)?"}
    CHECK2 -- no --> COMPLIANT[Compliant]
    CHECK2 -- yes --> CHECK3{"exception(V,R)?"}
    CHECK3 -- yes --> COMPLIANT
    CHECK3 -- no --> VIOLATION[Violation]
```

Khi có exception hoặc rule có priority cao hơn, hệ thống sử dụng defeasible reasoning để quyết định rule nào được áp dụng.

Ví dụ conceptual:

```text
default:
    vehicle_not_allowed_to_turn_left(V).

exception:
    emergency_vehicle(V).

therefore:
    turn_left(V) is not a violation
    when emergency_vehicle(V) is established.
```

Điểm quan trọng là reasoning được thực hiện trên **grounded visual facts**, thay vì để LLM tự suy luận pháp lý trong một lần forward pass.

---

# 10. Abstention như một phần của reasoning

Abstention không phải một classifier phụ.

Nó là một trạng thái hợp lệ của legal reasoning:

$$
\boxed{
Verdict \in
\{Violation, Compliant, Abstain\}
}
$$

Ví dụ camera không xác định được lane của phương tiện:

```text
vehicle(car_17, lane=unknown)
```

Hệ thống không tự động giả định lane.

Nếu lane là một tiền đề bắt buộc để chứng minh violation:

$$
Violation(car_{17})
$$

không được phép suy ra.

Kết quả:

```text
Abstain(car_17,
        reason = insufficient_lane_evidence)
```

Nhờ vậy, uncertainty ở perception được chuyển thành **explicit epistemic uncertainty** ở tầng quyết định.

```mermaid
flowchart TD
    START["Evidence collected<br/>(perception + facts)"] --> Q1{"Đủ tiền đề bắt buộc<br/>để chứng minh violation?"}
    Q1 -- "Thiếu (vd: lane = unknown)" --> ABSTAIN["Abstain(v, reason=insufficient_evidence)"]
    Q1 -- "Đủ" --> Q2{"performs_forbidden_action(V,R)<br/>và not exception(V,R)?"}
    Q2 -- "Có" --> VIOLATION["Violation(v)"]
    Q2 -- "Không" --> COMPLIANT["Compliant(v)"]
```

---

# 11. Regulatory State

Một đóng góp quan trọng của pipeline là xây dựng một **Regulatory State** thay vì xử lý từng sign độc lập.

Tại vị trí \(s\) và thời điểm \(t\), hệ thống duy trì:

$$
S_{reg}(s,t)
=
\{R_1,R_2,\ldots,R_n\}
$$

là tập các regulation đang active.

Ví dụ:

```text
s = 145m

ACTIVE REGULATIONS
------------------
R1: no_left_turn
    scope = lane_2
    source = sign_01

R2: speed_limit_40
    scope = lane_1,2,3
    source = sign_02
```

Sau đó vehicle \(v\) được evaluate against:

$$
S_{reg}(s_v,t)
$$

Đây chính là cầu nối giữa **Regulatory Zone** và **ASP**.

```mermaid
flowchart LR
    ZONE["Regulatory Zones<br/>Z_i = [s_start, s_end]"] --> RS["S_reg(s,t) = {R1, R2, ..., Rn}<br/>(active regulations)"]
    VEH["Vehicle v tại (s_v, t)"] --> EVAL["Evaluate v against S_reg(s_v, t)"]
    RS --> EVAL
    EVAL --> ASP2["ASP / Defeasible Reasoning"]
```

---

# 12. Mối quan hệ giữa các contribution

Toàn bộ proposal có thể rút gọn thành:

```mermaid
flowchart TD
    P[Perception]
    P --> SE[Scene entities]
    P --> SS[Sign semantics]

    SE --> RC["Road-centric space<br/>/ BEV / s-axis"]
    SS --> RC

    RC --> RG[Regulatory Grounding]
    RG --> RS[Regulatory State]
    RS --> ASP["ASP / Defeasible Reasoning"]

    ASP --> VD[Verdict]
    ASP --> AB[Abstention]

    VD --> ET[Evidence Trace]
```

Có thể xem:

* **Perception** tạo evidence.
* **BEV** tạo geometric representation.
* **VLM** tạo semantic representation.
* **Regulatory Zone** tạo legal scope.
* **Regulatory State** xác định rule nào đang active.
* **ASP** thực hiện reasoning.
* **Abstention** bảo vệ quyết định khi evidence không đủ.

---

# 13. Đóng góp khoa học

Đề tài đề xuất bốn đóng góp chính.

### Contribution 1 — Regulatory Zone Formulation

Định nghĩa traffic regulation như một **spatial-temporal grounded object** thay vì một frame-level label, cùng với representation và annotation dựa trên road coordinate.

### Contribution 2 — Vietnamese Traffic Regulation Benchmark

Xây dựng dataset/benchmark đa tầng chứa sign, supplementary sign, lane, vehicle, trajectory và regulatory zone, cho phép đánh giá xuyên suốt từ visual grounding đến compliance reasoning.

### Contribution 3 — Visual-to-Symbolic Compliance Verification

Thiết kế pipeline chuyển visual observations thành symbolic facts và sử dụng ASP để reasoning trên các regulatory constraints thay vì dự đoán trực tiếp verdict bằng black-box AI.

### Contribution 4 — Evidence-aware Abstention

Đề xuất cơ chế cho phép hệ thống trả về `Abstain/Unknown` khi bằng chứng không đủ hoặc mâu thuẫn, đồng thời cung cấp reasoning trace cho quyết định.

---

# 14. Research Questions

## RQ1 — Regulatory Grounding

**How can traffic regulations be formally represented and grounded as continuous spatial-temporal zones in road-centric coordinates rather than frame-level labels?**

Câu hỏi này kiểm tra tính hợp lệ của Regulatory Zone representation.

---

## RQ2 — Regulatory State

**Does explicit construction of a spatial-temporal regulatory state improve compliance verification compared with direct end-to-end visual prediction?**

So sánh:

$$
Video \rightarrow VLM \rightarrow Verdict
$$

với:

$$
Video
\rightarrow
Regulatory\ State
\rightarrow
ASP
\rightarrow
Verdict
$$

---

## RQ3 — Symbolic Reasoning

**Can defeasible Answer Set Programming reliably verify traffic compliance from visually grounded facts while handling overlapping rules, exceptions and rule priority?**

---

## RQ4 — Evidence and Abstention

**Can evidence-aware abstention reduce false legal decisions when visual observations are incomplete, occluded or ambiguous?**

---

## RQ5 — Geometric Representation

**To what extent does road-centric/BEV representation improve regulatory-zone grounding and vehicle-to-regulation association?**

BEV ở đây là một research factor để ablation, không phải contribution độc lập.

---

# 15. Evaluation Framework

Đánh giá được chia thành bốn tầng.

## 15.1. Perception

* Detection: mAP / precision / recall
* Tracking: MOTA / HOTA / IDF1
* Lane/geometry: lane accuracy / localization error

## 15.2. Regulatory Grounding

Đánh giá:

* Start-point error
* End-point error
* Zone IoU
* Lane-scope accuracy
* Temporal-condition accuracy

Một metric quan trọng:

$$
ZoneIoU =
\frac{|Z_{pred}\cap Z_{gt}|}
{|Z_{pred}\cup Z_{gt}|}
$$

## 15.3. Compliance Verification

* Accuracy
* Precision / Recall / F1
* False Violation Rate
* False Compliance Rate

## 15.4. Decision Reliability

* Abstention rate
* Error among non-abstained decisions
* Coverage vs. accuracy
* Evidence completeness
* Explanation consistency

Một mục tiêu quan trọng là:

$$
Accuracy(accepted\ decisions)
\uparrow
$$

khi coverage giảm một cách có kiểm soát.

---

# 16. Ablation Studies

Để chứng minh contribution, thí nghiệm không nên xoay quanh việc model A tốt hơn model B, mà xoay quanh **các giả thuyết của framework**.

```mermaid
flowchart TD
    subgraph A["Ablation A: Frame-centric vs S-anchored"]
        A1["Frame-based Zone"]
        A2["S-anchored Zone"]
        A1 <-.compare.-> A2
    end

    subgraph B["Ablation B: Regulatory Zone value"]
        B1["Video → Detection → VLM → Verdict"]
        B2["Video → Regulatory Zone → ASP → Verdict"]
        B1 <-.compare.-> B2
    end

    subgraph C["Ablation C: Symbolic verification"]
        C1["VLM → Direct Verdict"]
        C2["VLM → Facts → ASP → Verdict"]
        C1 <-.compare.-> C2
    end

    subgraph D["Ablation D: Defeasible reasoning"]
        D1["ASP + simple rules"]
        D2["ASP + exceptions + priority"]
        D1 <-.compare.-> D2
    end

    subgraph E["Ablation E: Abstention"]
        E1["Always decide"]
        E2["Decide / Abstain"]
        E1 <-.compare.-> E2
    end

    subgraph F["Ablation F: Geometry"]
        F1["Perspective view"]
        F2["Road-centric / BEV"]
        F1 <-.compare.-> F2
    end
```

### Ablation A — Frame-centric vs. S-anchored

```text
Frame-based Zone
        vs.
S-anchored Zone
```

Mục tiêu: kiểm tra Regulatory Zone representation.

### Ablation B — Không có Regulatory Zone

```text
Video → Detection → VLM → Verdict
```

so với:

```text
Video → Regulatory Zone → ASP → Verdict
```

Mục tiêu: chứng minh Zone có giá trị.

### Ablation C — Không có ASP

```text
VLM → Direct Verdict
```

so với:

```text
VLM → Facts → ASP → Verdict
```

Mục tiêu: chứng minh symbolic verification.

### Ablation D — ASP nhưng không có Defeasible Reasoning

```text
ASP + simple rules
```

so với:

```text
ASP + exceptions + priority
```

Mục tiêu: kiểm tra khả năng xử lý regulation chồng lấn/mâu thuẫn.

### Ablation E — Không có Abstention

```text
always decide
```

so với:

```text
decide / abstain
```

Mục tiêu: đo độ tin cậy trong điều kiện visual evidence thiếu.

### Ablation F — Perspective view vs. Road-centric/BEV

So sánh chất lượng lane association và zone grounding.

---

# 17. Kiến trúc model

Các model cụ thể được xem là **replaceable backbones**, không phải contribution.

Pipeline implementation có thể lựa chọn:

| Chức năng        | Vai trò                                                 |
| ---------------- | ------------------------------------------------------- |
| Object Detection | Detect vehicle/sign/traffic light                       |
| Tracking         | Xây dựng vehicle trajectory                             |
| Lane/Geometry    | Road structure                                          |
| Depth/Ego-motion | Chuyển camera observation sang road-centric coordinates |
| BEV/IPM          | Spatial representation                                  |
| VLM              | Sign + supplementary-sign semantic parsing              |
| ASP/clingo       | Regulatory reasoning                                    |

Do đó việc thay thế một detector, VLM hoặc tracker bằng model mới không làm thay đổi kiến trúc nghiên cứu.

Điểm này cho phép proposal cập nhật backbone theo SOTA trong quá trình triển khai mà không phải thay đổi research question.

---

# 18. Expected System Output

Đầu ra của hệ thống không chỉ là:

```text
Violation = True
```

mà phải có dạng:

```text
Vehicle:
    car_17

Regulation:
    no_left_turn

Regulatory Zone:
    [s = 120m, s = 285m]

Applicable Lane:
    lane_2

Observed Behavior:
    left_turn

Relevant Evidence:
    sign_01
    lane_2
    trajectory(car_17)

Reasoning:
    R1 applies to car_17
    left_turn violates R1
    no valid exception found

Verdict:
    VIOLATION
```

Trong trường hợp evidence không đầy đủ:

```text
Verdict:
    ABSTAIN

Reason:
    vehicle lane could not be determined
```

Mục tiêu của hệ thống là biến một prediction thành một **verifiable decision with evidence**.

```mermaid
flowchart TD
    IN["Vehicle: car_17<br/>Trajectory + Evidence"] --> RULE["Regulation: no_left_turn<br/>Zone: [s=120m, s=285m], Lane: lane_2"]
    RULE --> OBS["Observed Behavior: left_turn"]
    OBS --> REASON["Reasoning:<br/>R1 applies to car_17<br/>left_turn violates R1<br/>no valid exception found"]
    REASON --> V1["Verdict: VIOLATION"]

    RULE -.-> MISS["Evidence không đầy đủ<br/>(vd: lane could not be determined)"]
    MISS --> V2["Verdict: ABSTAIN<br/>Reason: vehicle lane could not be determined"]
```

---

# 19. Expected Scientific and Practical Outcomes

Đề tài kỳ vọng tạo ra:

1. Một formal problem formulation cho Regulatory Zone Grounding.
2. Một dataset/benchmark giao thông Việt Nam có annotation theo road-centric regulatory zone.
3. Một pipeline end-to-end từ video đến compliance verdict.
4. Một visual-to-symbolic interface giữa VLM và ASP.
5. Một framework defeasible compliance reasoning cho traffic regulations.
6. Một cơ chế evidence-aware abstention.
7. Một benchmark đánh giá không chỉ perception mà cả regulatory grounding và final decision quality.

---

# 20. Research Positioning

VERDICT không đặt mục tiêu trở thành một detector hoặc VLM mới.

Đề tài tập trung vào **integration ở mức reasoning**:

$$
\boxed{
Pixels
\rightarrow
World State
\rightarrow
Regulatory State
\rightarrow
Legal Decision
}
$$

Ba lớp chính của hệ thống là:

$$
\boxed{
Perception
\rightarrow
Regulatory Grounding
\rightarrow
Symbolic Verification
}
$$

Trong đó:

**Regulatory Grounding** trả lời:

> “Quy định này có hiệu lực ở đâu, khi nào và áp dụng cho ai?”

**Symbolic Verification** trả lời:

> “Với regulation đang active và trajectory quan sát được, phương tiện có vi phạm hay không?”

Nếu không đủ evidence:

> “Hệ thống có nên từ chối phán quyết hay không?”

Đây là nền tảng của VERDICT.
