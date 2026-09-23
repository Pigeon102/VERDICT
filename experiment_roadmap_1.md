Đúng, và mình nghĩ chỗ temporalization cần **đổi formulation để giảm annotation cost**, chứ không nên biến nó thành “ngồi annotate start/end của từng biển trên toàn bộ video”.

Về detector, mình đồng ý mở rộng **RF-DETR + RT-DETRv4 + D-FINE + YOLO**. Tuy nhiên mình chưa tìm được nguồn chính thức đủ rõ để xác nhận một model mang tên **“D-FINEv2”** độc lập; các nguồn chính thức mình kiểm tra hiện vẫn xác nhận D-FINE family và D-FINE-N/S/M/L/X, trong khi RT-DETRv4 và YOLO26 có release/benchmark 2026 rõ ràng. Vì vậy trước khi ghi “D-FINEv2” vào proposal, nên xác định đúng checkpoint/repo mà bạn đang nói tới. RF-DETR hiện công bố benchmark COCO/RF100-VL, RT-DETRv4 công bố S/M/L/X, còn YOLO26 là dòng Ultralytics mới từ tháng 1/2026. ([Roboflow][1])

## 1. Detector benchmark: giờ nên làm 4 model

Mình sẽ đưa vào một **detector bake-off**:

$$
\boxed{
RF\text{-}DETR
\quad vs \quad
RT\text{-}DETRv4
\quad vs \quad
D\text{-}FINE
\quad vs \quad
YOLO26
}
$$

Và cố định **cùng dataset, cùng split, cùng image size, cùng budget train**.

Không chạy mỗi model 5 size ngay. Vòng 1 chỉ:

```text
RF-DETR-M
RT-DETRv4-M
D-FINE-M
YOLO26-M
```

Sau khi chọn winner mới chạy L/X.

RF-DETR-M hiện được nhà phát triển báo cáo 54.7 COCO AP50:95; D-FINE-M 55.1; RT-DETRv4-M 53.7; YOLO26-M 53.1 trên COCO, nhưng đây chỉ là benchmark gốc của từng tác giả, không phải kết quả trên traffic signs Việt Nam. ([Roboflow][1])

### Metrics của mình

Bắt buộc:

$$
mAP_{50},\quad mAP_{50:95}
$$

$$
Precision,\ Recall,\ F1
$$

$$
Latency,\ FPS
$$

và mình thêm:

$$
Recall_{small-sign}
$$

Đây mới là số liệu bạn đem đi meet.

---

# 2. Nhưng temporalization: mình sẽ không label interval ngay

Đây là chỗ mình nghĩ nên thay đổi thiết kế.

Mục tiêu M1 của temporal module thực chất là:

> **“Cho video dài, chọn ra những frame/đoạn video đáng để annotation.”**

Nó **không cần ngay từ đầu học chính xác `start/end` của zone**.

Mình sẽ tách:

$$
\boxed{
Temporal\ Relevance\ Localization
}
$$

khỏi:

$$
\boxed{
Regulatory\ Zone\ Boundary
}
$$

Hai bài toán khác nhau.

---

# 3. Temporal task v1: “Signness” thay vì “start/end”

Mỗi frame:

$$
I_t
$$

model trả:

$$
p_t=P(\text{traffic sign relevant}\mid I_t)
$$

Output:

```text
frame 001 → 0.02
frame 002 → 0.03
frame 003 → 0.14
frame 004 → 0.61
frame 005 → 0.93
frame 006 → 0.91
frame 007 → 0.42
```

Sau đó lấy top-K hoặc threshold.

Đây đủ để trả lời:

> **Frame nào nên đưa cho annotator?**

---

# 4. Nhãn của temporal model có thể cực rẻ

Mình đề xuất **3 loại annotation**, không phải full frame labeling.

## Type A — Point label

Annotator chỉ click:

> frame nào biển nhìn thấy rõ nhất?

Ví dụ:

```text
sign_event_17:
anchor_frame = 423
```

Chỉ **1 label / event**.

---

## Type B — Sparse positive frames

Lấy 3 frame quanh anchor:

```text
421 = positive
423 = positive
425 = positive
```

và một vài negative:

```text
390 = negative
450 = negative
```

Thành:

$$
\text{sparse frame supervision}
$$

---

## Type C — Gold interval

Chỉ trên một tập rất nhỏ:

```text
start = 418
end = 431
```

Dùng cho **evaluation**, không dùng để tạo toàn bộ training set.

Đây là chỗ tiết kiệm rất lớn.

---

# 5. Vậy training data của temporal model sẽ ra sao?

```mermaid id="e85ovx"
flowchart LR
    A["Raw Dashcam Video"] --> B["Sparse Sampling"]

    B --> C["Point / Sparse Labels"]

    C --> D["Temporal Model"]

    D --> E["Frame Relevance Score"]

    E --> F["Candidate Intervals"]

    F --> G["Human Review"]

    G --> H["Gold Temporal Benchmark"]
```

Training:

$$
\boxed{\text{sparse labels}}
$$

Evaluation:

$$
\boxed{\text{small dense gold set}}
$$

Không cần dense annotation toàn bộ corpus.

---

# 6. Thậm chí có thể tận dụng detector để tạo pseudo-label

Đây mới là chỗ rất hay.

Sau khi chạy detector tốt nhất:

$$
D(I_t)
$$

nếu nhiều frame liên tiếp đều detect cùng một sign:

```text
t=400 : sign conf 0.81
t=401 : sign conf 0.85
t=402 : sign conf 0.88
t=403 : sign conf 0.91
...
t=420 : sign conf 0.19
```

Ta tạo pseudo temporal interval:

$$
[400,419]
$$

Như vậy:

$$
\boxed{
Detector
\rightarrow
Pseudo\ Temporal\ Labels
}
$$

Human chỉ kiểm tra những trường hợp uncertain.

---

# 7. Temporal label pipeline nên là hybrid

```mermaid id="hm47eu"
flowchart TB
    A["Raw Video"] --> B["Sparse Human Anchors"]

    A --> C["Detector at low FPS"]
    C --> D["Sign Confidence Sequence"]

    B --> E["Temporal Candidate"]
    D --> E

    E --> F["Tracker / Temporal Smoothing"]

    F --> G["Pseudo Interval"]

    G --> H{"Confidence?"}

    H -->|High| I["Silver Label"]
    H -->|Low| J["Human Review"]

    I --> K["Temporal Training Set"]
    J --> K
```

Đây là cách mình sẽ làm.

---

# 8. Vì vậy annotation cost giảm rất mạnh

Ví dụ có:

$$
1,000\ sign\ events
$$

### Full annotation

Mỗi event 30 frames:

$$
30,000\ labels
$$

### Anchor-based

Chỉ:

$$
1,000\ points
$$

### Anchor + sparse

Khoảng:

$$
3,000-5,000\ labels
$$

### Gold

Chỉ:

$$
100-200\ events
$$

annotate dense interval để evaluate.

Chênh lệch cực lớn.

---

# 9. Temporal model nên bắt đầu đơn giản

Mình vẫn giữ:

```mermaid id="01q839"
flowchart LR
    A["RGB frames"] --> B["Image Backbone"]
    B --> C["Frame Features"]
    C --> D["Temporal Encoder"]
    D --> E["Sign relevance"]
```

Hai baseline:

### T1

TCN

### T2

Temporal Transformer

Không cần VideoMamba ở vòng đầu.

---

# 10. Temporal task thực ra có 2 metric khác nhau

## Metric A — “Có bắt được sign không?”

$$
F1,\ Precision,\ Recall
$$

## Metric B — “Giảm được bao nhiêu frame cần xem?”

$$
Coverage@K
$$

hoặc:

$$
Recall@20\%
$$

Ví dụ:

> Model chỉ giữ 20% frames nhưng vẫn giữ 94% sign events.

Đây là số liệu rất mạnh cho proposal.

---

# 11. Và mình sẽ thêm metric thứ ba: annotation efficiency

$$
AER =
1-\frac{N_{reviewed}}{N_{all}}
$$

Ví dụ:

$$
AER=90\%
$$

nghĩa là human chỉ cần review 10% frames.

Nhưng phải đi cùng:

$$
EventRecall=96\%
$$

thì mới chứng minh nó hữu ích.

---

# 12. Một điều rất quan trọng: RoadBuddy không đủ để chứng minh temporal localization chính xác cao

RoadBuddy có các clip dạng 7 frame/clip, nên nó tốt cho **bootstrap temporal relevance**, nhưng độ phân giải thời gian thấp nếu bạn muốn học chính xác appearance/disappearance boundary.

Vì vậy mình sẽ dùng:

$$
RoadBuddy
\rightarrow
Temporal\ prototype
$$

nhưng:

$$
Own\ continuous\ dashcam
\rightarrow
Final\ temporal\ benchmark
$$

Điều này tránh việc ép RoadBuddy làm task mà data của nó không được thiết kế cho.

---

# 13. Cái mình muốn chạy ngay bây giờ

### Experiment T0 — Không cần train

Lấy video → chạy detector ở FPS thấp.

Ví dụ:

$$
30fps \rightarrow 2fps
$$

Tính:

$$
sign\ confidence(t)
$$

sau đó xem:

> dùng detector trực tiếp để chọn frame thì giữ được bao nhiêu sign event?

Đây là **temporal heuristic baseline**.

---

# 14. Experiment T1 — Sparse-supervised TCN

Label rất ít:

```text
anchor frame
+
3–5 positive/negative frames/event
```

Train:

$$
ImageEncoder + TCN
$$

So với T0.

---

# 15. Experiment T2 — Temporal Transformer

Giữ **exact same labels**.

Chỉ thay:

$$
TCN
\rightarrow
Temporal\ Transformer
$$

Nếu T2 chỉ tăng rất ít:

→ không đáng phức tạp.

Nếu tăng rõ:

→ giữ T2.

---

# 16. Experiment T3 — Annotation reduction

Đây là experiment mình rất muốn có trong meeting.

So:

```text
Random 10% frames
```

với:

```text
Temporal model top 10%
```

và đo:

$$
EventRecall
$$

Nếu:

| Method               | Frames reviewed | Event Recall |
| -------------------- | --------------: | -----------: |
| Random               |             10% |          58% |
| Detector heuristic   |             10% |          86% |
| Temporal TCN         |             10% |          93% |
| Temporal Transformer |             10% |          95% |

thì story cực rõ:

> Temporal localization is useful for scalable annotation.

---

# 17. Sau đó mới làm Zone

Temporal output:

```text
sign candidate interval
```

→ detector:

```text
sign bbox
```

→ geometry:

```text
sign position s
```

→ zone:

```text
[start_s, end_s]
```

Tức:

```mermaid id="ssn0tj"
flowchart LR
    A["Video"] --> B["Temporal Localization"]
    B --> C["Relevant Interval"]

    C --> D["Traffic Sign Detector"]
    D --> E["Sign Instance"]

    E --> F["Road Geometry"]
    F --> G["Sign Position s"]

    G --> H["Zone Candidate"]
    H --> I["Human Verification"]
```

---

# 18. Đây là điểm mình nghĩ M1 bây giờ rất sạch

Có thể coi ba model là:

### Detector

**Where is the sign in the image?**

$$
RGB \rightarrow bbox
$$

### Temporal localization

**When should we inspect?**

$$
Video \rightarrow relevant\ frames
$$

### Zone grounding

**Where does the regulation hold on the road?**

$$
Sign + Geometry + Context
\rightarrow
[s_{start},s_{end}]
$$

Ba câu hỏi **khác nhau**.

---

# 19. Và detector bake-off cũng phục vụ temporalization

Thực ra có một dependency rất đẹp:

```mermaid id="sp5r8i"
flowchart TB
    A["RF-DETR"]
    B["RT-DETRv4"]
    C["D-FINE"]
    D["YOLO26"]

    A --> E["Best Detector"]
    B --> E
    C --> E
    D --> E

    E --> F["Pseudo Sign Confidence"]
    F --> G["Temporal Candidate Generation"]
    G --> H["Temporal Model"]
```

Do đó bạn **không cần training temporal model trước khi có detector baseline**.

---

# 20. Vì vậy thứ tự chạy experiment mình sẽ đổi thành

```mermaid id="w8w4iq"
flowchart TB
    A["E1 — Detector bake-off"]
    A --> B["Select best detector"]

    B --> C["E2 — Detector pseudo-temporal baseline"]

    C --> D["E3 — Sparse temporal labels"]
    D --> E["TCN"]

    D --> F["Temporal Transformer"]

    E --> G["E4 — Annotation reduction"]
    F --> G

    G --> H["E5 — Zone heuristic"]

    H --> I["M1 Zone Benchmark"]
```

---

# 21. Danh sách experiment “chạy ngay” mình sẽ chốt

| ID     | Experiment                 | Data                         | Model                                 | Output                 |
| ------ | -------------------------- | ---------------------------- | ------------------------------------- | ---------------------- |
| **E1** | Detector bake-off          | VN bbox dataset              | RF-DETR / RT-DETRv4 / D-FINE / YOLO26 | mAP/Recall             |
| **E2** | Cross-dataset              | 2 VN sign datasets           | winner detector                       | domain gap             |
| **E3** | Detector temporal baseline | RoadBuddy/own video          | detector + temporal smoothing         | event recall           |
| **E4** | Sparse temporal            | 100–300 clips + point labels | TCN                                   | F1/Recall              |
| **E5** | Temporal comparison        | same labels                  | TCN vs Transformer                    | F1/IoU                 |
| **E6** | Annotation reduction       | same videos                  | temporal model                        | Recall@10/20%          |
| **E7** | LocateAnything feasibility | 200–500 hand-labeled images  | LocateAnything vs detector            | Recall/Precision       |
| **E8** | Zone heuristic             | small gold set               | sign + road event heuristic           | ZoneIoU / boundary MAE |

---

# 22. Nếu meeting sắp tới và chỉ có thời gian chạy 4 experiment

Mình sẽ **không chạy Zone model học sâu ngay**.

Chạy đúng:

$$
\boxed{E1}
$$

**4-detector bake-off**

$$
\boxed{E3}
$$

**detector → temporal heuristic**

$$
\boxed{E4}
$$

**TCN với sparse annotation**

$$
\boxed{E6}
$$

**annotation reduction**

Sau 4 cái này, bạn đã có đủ material để nói:

> “Traffic-sign perception is feasible; the main challenge is temporal data efficiency and spatial regulatory grounding.”

Và đây là điểm rất hay: **temporal localization bây giờ không còn là một burden annotation riêng**. Nó trở thành một **data engine**, được supervision bởi sparse human anchors + detector pseudo-labels, rồi được đánh giá trên một Gold Temporal subset nhỏ.

Còn **full `start/end` annotation chỉ xuất hiện ở Gold subset**, và `zone start/end` mới là annotation đắt tiền mà ta dành human effort cho research core M1.

Một lưu ý cuối: RF-DETR hiện cũng công bố benchmark RF100-VL nhằm đo khả năng thích nghi domain, nên việc làm **cross-dataset / domain-shift experiment trên dữ liệu VN của mình** càng hợp lý; nhưng benchmark đó của Roboflow không thay thế cho test thực tế trên dashcam Việt Nam. ([Roboflow][1])

[1]: https://rfdetr.roboflow.com/learn/benchmarks/?utm_source=chatgpt.com "Benchmarks - RF-DETR"
