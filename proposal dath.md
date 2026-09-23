[https://github.com/iamdinhthuan/Traffic-sign-VietNam-recognition](https://github.com/iamdinhthuan/Traffic-sign-VietNam-recognition)  
[https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs/versions/4](https://www.kaggle.com/datasets/maitam/vietnamese-traffic-signs/versions/4)  
[https://universe.roboflow.com/nl-gt2le/vnts-merge/browse?queryText=\&pageSize=50\&startingIndex=0\&browseQuery=true](https://universe.roboflow.com/nl-gt2le/vnts-merge/browse?queryText=&pageSize=50&startingIndex=0&browseQuery=true)  
[https://universe.roboflow.com/vietnam-traffic-sign-detection/vietnam-traffic-sign-detection-2i2j8/dataset/5](https://universe.roboflow.com/vietnam-traffic-sign-detection/vietnam-traffic-sign-detection-2i2j8/dataset/5)  
[https://huggingface.co/datasets/OpenHay/zalo-ai-2025-training-data-v2](https://huggingface.co/datasets/OpenHay/zalo-ai-2025-training-data-v2)  
[https://help.mapillary.com/hc/en-us/articles/360003021152-Types-of-map-data](https://help.mapillary.com/hc/en-us/articles/360003021152-Types-of-map-data)

dùng data của zalo, không public data là được

Đúng, sau khi search kỹ hơn thì mình nghĩ **“data map” của M1 đã có thể chốt khá cụ thể**. Điểm quan trọng là **không có một dataset nào đủ cho M1**; mình nên ghép 4 nguồn với 4 vai trò khác nhau:

$$
\boxed{
\text{Public VN Sign Data}
+
\text{VN Dashcam Video}
+
\text{Unlabeled RGB Video}
+
\text{Small Human Gold Zone Set}
}
$$

và tuyệt đối không cố biến một dataset hiện có thành “VERDICT dataset” bằng pseudo-label.

---

# 1. Trước hết: data VN hiện có thực sự ở đâu?

Mình tìm được 3 nhóm đáng dùng.

## A. VN traffic-sign images có bbox — dùng ngay cho detector

### 1. VNTS — Vietnam Road Signs Dataset

Đây là nguồn mình sẽ ưu tiên cho **detector bootstrap**.

Bản Kaggle hiện mô tả khoảng **3.200 ảnh**, ảnh chụp biển báo ở Việt Nam, có bounding box XYWH. License được ghi là **CC BY-SA 4.0**. ([Kaggle][1])

Ngoài ra có một bản Roboflow VNTS khoảng **10.940 ảnh**, đã có train/valid/test và nhiều format annotation như YOLO/COCO/VOC. ([Roboflow][2])

Có một dataset Hugging Face khác là **Traffic-sign-detection-VietNam**, khoảng **10.157 ảnh**, 82 class, annotation YOLO; riêng train/val/test lần lượt khoảng 8,125 / 1,016 / 1,016 ảnh. ([Hugging Face][3])

=> Đây là **nguồn image-level detection**.

---

## B. Dataset VN có nhiều class hơn, nhưng vẫn chưa giải temporal

Một dataset Kaggle “Vietnamese Traffic Signs” hiện ghi khoảng **5.276 crop images**, 39 classes, được tạo từ một object-detection dataset. Nó phù hợp classification nhưng **không nên lấy làm primary detection dataset** vì ảnh đã được crop khỏi background. ([Kaggle][4])

Có một repository khác mô tả bộ dữ liệu GoPro quay tại TP.HCM trong 3 ngày/3 đêm, 1920×1080, 30 FPS, sau đó lọc và trích frame; họ báo cáo khoảng **11.577 ảnh, hơn 46 classes**. Đây là bằng chứng rất hữu ích rằng **VN dashcam-like traffic-sign data đã từng được thu thập**, nhưng nó là project dataset chứ không phải benchmark chuẩn hóa cho Zone. ([GitHub][5])

---

# 2. Cực kỳ đáng chú ý: Zalo AI Challenge 2025 có đúng loại video mình cần

Đây là phát hiện mình cho rằng **thay đổi đáng kể chiến lược data của M1**.

RoadBuddy của Zalo AI Challenge 2025 được xây dựng chính cho **“Understanding the Road through Dashcam AI”**, tức video dashcam Việt Nam và câu hỏi về traffic signs, signals, road situations, traffic regulations. ([CMC Telecom][6])

Các bản dữ liệu công khai trên Hugging Face hiện có:

### RoadBuddy Training Data V2

* 3.843 extracted frames
* 7 frame / clip
* khoảng 1.490 QA samples
* clip dài khoảng **5–15 giây**
* tiếng Việt
* urban/highway, day/night, nhiều điều kiện. ([Hugging Face][7])

### Public Test V2

* 1.274 extracted frames
* khoảng 405 QA samples
* 5–15 giây/clip
* có traffic signs, traffic signals, lane markings, speed restrictions, traffic-rule compliance. ([Hugging Face][8])

Đặc biệt, chính Zalo AI Challenge mô tả RoadBuddy là bài toán **dashcam AI**, và challenge đã phát hành training/public-test data. ([Zalo AI Challenge 2025][9])

### Nhưng:

RoadBuddy **không phải Zone Benchmark**.

Nó cho ta:

$$
RGB\ temporal\ data
+
traffic\ semantic\ QA
$$

chứ không cho:

$$
sign\ bbox
+
zone\ start/end
$$

Vì vậy mình sẽ dùng nó làm **VN temporal seed/benchmark phụ**, không dùng nó làm Gold Zone.

---

# 3. Một nguồn nữa rất đáng cân nhắc: Mapillary tại Việt Nam

Mapillary hiện tự động extract traffic-sign detections từ street-level imagery và cho phép tải map-data; hệ thống hỗ trợ hơn **1.500 traffic-sign classes** từ hơn 100 quốc gia. ([Mapillary][10])

Quan trọng hơn, Mapillary có:

* image detections;
* geotag;
* traffic-sign map features;
* có thể tải GeoJSON/map data. ([Mapillary][11])

### Nhưng mình sẽ không dùng Mapillary làm Gold.

Nó rất hợp cho:

$$
\boxed{Large\ scale\ unlabeled/weakly\ labeled\ VN\ street\ imagery}
$$

và candidate mining.

Nó không thay thế được frontal dashcam dataset của mình.

---

# 4. Vì vậy Data Plan của M1 nên thành 4 tầng

Mình sẽ freeze:

```mermaid id="j7ydm8"
flowchart TB
    A["DATA SOURCES"]

    A --> B["D1 — Public VN Sign Images"]
    A --> C["D2 — VN Dashcam Videos"]
    A --> D["D3 — Large Unlabeled Street / Video"]
    A --> E["D4 — Human Gold Zone Set"]

    B --> F["Detector Training"]
    C --> G["Temporal Localization"]
    D --> G
    D --> F

    F --> H["Perception Proposal"]
    G --> H

    H --> I["Zone Candidate Generation"]
    I --> E

    E --> J["Gold Zone Benchmark"]
```

---

# 5. Cụ thể từng data source dùng cho stage nào?

Đây là bảng mình nghĩ bạn nên giữ nguyên trong thesis/project plan.

| Stage                   | Dataset                  | Có gì           | Làm gì                    |
| ----------------------- | ------------------------ | --------------- | ------------------------- |
| Detector pretrain       | VNTS / HF VN sign        | bbox + class    | RF-DETR / RT-DETRv4       |
| Detector cross-domain   | VN public + dashcam seed | bbox            | domain adaptation         |
| Temporal localization   | RoadBuddy + own dashcam  | RGB sequences   | sign/event temporal model |
| Geometry                | own dashcam              | RGB video       | lane + road coordinate    |
| Zone bootstrap          | own dashcam + detector   | sign + sequence | candidate zone            |
| Zone Gold               | own dashcam              | human verified  | start/end/termination     |
| Large-scale pseudo data | Mapillary / unlabeled VN | street imagery  | proposal mining           |
| Final M1 test           | own Gold                 | fully verified  | Zone benchmark            |

---

# 6. Detector: mình sẽ không bắt bạn label từ zero

Pipeline chính:

```mermaid id="s83rwq"
flowchart LR
    A["VNTS / Public VN bbox"] --> B["RF-DETR"]
    A --> C["RT-DETRv4"]

    B --> D["Public benchmark"]
    C --> D

    D --> E["Dashcam seed subset"]

    E --> F["Fine-tune RF-DETR"]
    E --> G["Fine-tune RT-DETRv4"]

    F --> H["Dashcam detector"]
    G --> H
```

Hai model này được giữ song song ở benchmark.

RF-DETR hiện có benchmark công khai rất mạnh; ví dụ RF-DETR-L được nhà phát triển báo cáo 56.5 AP50:95 trên COCO và 6.8 ms latency trên T4.

RT-DETRv4 cũng có benchmark/model sizes rõ ràng và là hướng detector hiện đại đáng đưa vào baseline.

**Nhưng các số COCO này chỉ là reference**. Thesis phải đo lại trên **VNTS và dashcam VN**.

---

# 7. Dataset VN sign có một vấn đề: class taxonomy không đồng nhất

Đây là chỗ cần làm preprocessing trước khi train.

Một dataset có:

> 82 classes. ([Hugging Face][3])

Dataset khác:

> 39 classes. ([Kaggle][4])

VNTS Roboflow có taxonomy riêng. ([Roboflow][2])

Vì vậy không merge raw labels.

Ta phải tạo:

```mermaid id="v20v0i"
flowchart LR
    A["Dataset A classes"] --> D["Master Sign Ontology"]
    B["Dataset B classes"] --> D
    C["Dataset C classes"] --> D

    D --> E["Common training taxonomy"]
```

Ví dụ:

```text
P.102
P.102
No_Entry
No Entry
```

→ canonical:

```text
VN_P102
```

Nhưng **phần regulatory semantics vẫn giữ code QCVN riêng**.

---

# 8. Temporal localization: RoadBuddy rất hợp cho bootstrap

RoadBuddy có đúng dạng:

$$
7\ frames/clip
$$

và clip 5–15 giây. ([Hugging Face][7])

Nó chưa có bbox temporal annotation, nhưng ta có thể tạo:

### Level 0

Lấy các QA liên quan tới traffic sign để xác định clip có sign/event.

### Level 1

Human annotate rất ít:

```text
sign appears
sign clear
sign disappears
```

### Level 2

Train temporal model.

```mermaid id="rb2drw"
flowchart LR
    A["RoadBuddy + Own Videos"] --> B["Sparse temporal annotation"]
    B --> C["Frame features"]
    C --> D["Temporal Encoder"]
    D --> E["Sign probability"]
    D --> F["Start / End"]
```

---

# 9. Nhưng RoadBuddy không đủ cho final temporal benchmark

Đây là điểm cần ghi rõ.

RoadBuddy clips ngắn và được trích 7 frame/clip. ([Hugging Face][7])

Để học **precise temporal boundaries**, mình vẫn cần:

$$
\boxed{Own\ continuous\ dashcam\ recordings}
$$

Ví dụ mỗi recording:

* 5–20 phút;
* RGB only;
* 30 FPS hoặc tương tự;
* frontal;
* route khác nhau.

Sau đó RoadBuddy dùng để bootstrap / external validation.

---

# 10. Own Dashcam Data phải là core source của M1

Mình nghĩ đây là **không tránh được**.

Không cần cực lớn.

Mình muốn:

$$
\boxed{
20-50\ hours\ raw\ RGB\ dashcam
}
$$

làm target ban đầu, rồi subset thành:

$$
500-1,000\ regulatory\ episodes
$$

Tại sao không cần 500 giờ?

Vì M1 không cần học “self-driving”.

Ta cần học:

> sign → spatial extent.

Đây là rare-event dataset, nên **episode diversity quan trọng hơn raw hours**.

---

# 11. Own dashcam data phải được sampling có chủ đích

Không quay ngẫu nhiên 20 giờ rồi hy vọng có đủ.

Phải target:

```text
simple sign
supplementary sign
distance-limited
intersection-ended
direction-specific
lane-related
multiple signs
sign occlusion
night
rain
urban
highway
dense traffic
```

Đây là **scenario-driven sampling**.

---

# 12. Mình nghĩ có thể tận dụng YouTube nhưng chỉ cho unlabeled mining

Ví dụ:

```mermaid id="w2bp5l"
flowchart LR
    A["Public VN Dashcam Videos"]
    B["Mapillary VN"]
    C["Own Dashcam"]

    A --> D["Unlabeled RGB Corpus"]
    B --> D
    C --> D

    D --> E["Temporal Mining"]
    E --> F["Candidate Episodes"]
```

Nhưng YouTube cần xem kỹ license/usage rights từng source; mình **không coi nó là mặc định cho dataset công bố**.

Nó chỉ có thể là:

> internal unlabeled training data.

---

# 13. Geometry data không cần thêm dataset riêng

Đây là tin tốt.

Mình không nghĩ cần tìm một “Vietnam BEV dataset”.

Vì M1 geometry chủ yếu là:

$$
RGB
\rightarrow
road\ coordinate
$$

Nên dùng chính own dashcam:

```text
RGB
→ lane
→ depth/geometry
→ normalized road coordinate
```

Human chỉ cần xác định anchor:

```text
sign position
intersection position
lane
```

---

# 14. Human annotation effort nên đặt ở đâu?

Đừng chia đều effort.

Mình sẽ phân bổ:

```text
10% effort → object seed
10% effort → temporal seed
20% effort → geometry anchors
60% effort → regulatory zone Gold
```

Tại sao?

Vì detector/tracking/depth có foundation model hỗ trợ.

**Zone boundary không có model nào cho mình ground truth đáng tin.**

---

# 15. Cấu trúc dataset cuối cùng

```mermaid id="x5ag4h"
flowchart TB
    A["VERDICT-M1 Dataset"]

    A --> B["Raw Video"]
    A --> C["Frame / Sign Instances"]
    A --> D["Temporal Events"]
    A --> E["Road Geometry"]
    A --> F["Regulatory Zones"]

    B --> G["video_id"]
    
    C --> H["bbox"]
    C --> I["sign_id"]
    C --> J["sign_class"]

    D --> K["appearance"]
    D --> L["visibility"]
    D --> M["disappearance"]

    E --> N["lane"]
    E --> O["s coordinate"]

    F --> P["zone_start"]
    F --> Q["zone_end"]
    F --> R["end_reason"]
    F --> S["direction"]
```

---

# 16. Data versioning

Mình sẽ không để dataset một cục.

```text id="i4vuvs"
VERDICT_DATA/
│
├── 00_raw/
├── 01_public_import/
├── 02_temporal_seed/
├── 03_detection_seed/
├── 04_geometry/
├── 05_silver_zone/
├── 06_gold_zone/
└── 07_test/
```

### `00_raw`

Video nguyên bản.

### `01_public_import`

VNTS etc.

### `02_temporal_seed`

Sparse event annotations.

### `03_detection_seed`

Manual bbox.

### `04_geometry`

Lane + \(s,l\).

### `05_silver_zone`

Model-generated candidates.

### `06_gold_zone`

Human verified.

### `07_test`

Frozen forever.

---

# 17. Một nguyên tắc rất quan trọng: **Test data không bao giờ được auto-label**

Nếu model:

$$
RF-DETR
$$

được train trên silver dataset,

thì test:

$$
Gold_{test}
$$

phải độc lập.

Tương tự zone model.

Không có:

$$
model\rightarrow pseudo\ label\rightarrow test
$$

---

# 18. Cụ thể từng Phase M1 mình sẽ lấy data nào

## Phase 0 — Legal/ontology

**Data:**

QCVN 41:2024/BGTVT + Luật liên quan.

**Không cần model.**

Output:

```text
sign ontology
supplement ontology
zone termination ontology
```

QCVN 41:2024 có hiệu lực từ 01/01/2025 và thay QCVN 41:2019, nên đây phải là legal baseline.

---

## Phase 1 — Detector bootstrap

**Data:**

* VNTS;
* HF 82-class VN dataset;
* Roboflow VNTS.

**Model:**

* RF-DETR;
* RT-DETRv4.

**Metric:**

$$
mAP_{50}
$$

$$
mAP_{50:95}
$$

$$
Recall
$$

$$
Latency
$$

---

## Phase 2 — Temporal localization

**Data:**

* RoadBuddy;
* own dashcam.

RoadBuddy hiện có 3.843 frames training và 1.274 frames public-test trong các public HF derivatives, clips 5–15s. ([Hugging Face][7])

**Model:**

$$
2D\ backbone + TCN
$$

sau đó:

$$
2D\ backbone + Temporal\ Transformer
$$

**Metrics:**

$$
F1
$$

$$
Recall@K
$$

$$
TemporalIoU
$$

$$
BoundaryMAE
$$

$$
FrameReduction
$$

---

## Phase 3 — Dashcam sign adaptation

**Data:**

own dashcam + sparse bbox.

**Model:**

best of:

$$
RF-DETR
$$

$$
RT-DETRv4
$$

**Metric:**

dashcam-specific detection metrics.

---

## Phase 4 — Geometry

**Data:**

own dashcam.

**Model:**

* lane estimation;
* Depth Anything 3 / geometric baseline.

**Output:**

$$
(s,l)
$$

**Metrics:**

$$
LaneAcc
$$

$$
MAE_s
$$

$$
TemporalConsistency
$$

---

## Phase 5 — Zone candidate

**Data:**

outputs of phases 2–4.

**Baseline:**

$$
Z0=visible\ frames
$$

$$
Z1=sign+intersection\ heuristic
$$

**No additional annotation yet.**

---

## Phase 6 — Gold zone annotation

**Data:**

candidate episodes.

Human confirms:

```text
start
end
direction
termination reason
```

**Output:**

$$
GoldZone
$$

---

## Phase 7 — Zone model

Train:

$$
Temporal
$$

then:

$$
Temporal+Geometry
$$

Metrics:

$$
ZoneIoU
$$

$$
StartMAE
$$

$$
EndMAE
$$

$$
Acc@5m
$$

$$
Acc@10m
$$

---

# 19. Data matrix cuối cùng mình nghĩ nên archive thành bảng này

| Data           | RGB |      BBox | Temporal | Geometry |  Zone | Dùng cho            |
| -------------- | --: | --------: | -------: | -------: | ----: | ------------------- |
| VNTS Kaggle    |   ✓ |         ✓ |        ✗ |        ✗ |     ✗ | detector            |
| VNTS Roboflow  |   ✓ |         ✓ |        ✗ |        ✗ |     ✗ | detector            |
| HF 82-class VN |   ✓ |         ✓ |        ✗ |        ✗ |     ✗ | detector            |
| RoadBuddy V2   |   ✓ |         ✗ |        ✓ |        ✗ |     ✗ | temporal/bootstrap  |
| Mapillary VN   |   ✓ | weak/auto |     weak |  geo/map |     ✗ | large-scale mining  |
| Own dashcam    |   ✓ |    sparse |        ✓ |        ✓ |     ✓ | **core M1**         |
| Gold Zone set  |   ✓ |         ✓ |        ✓ |        ✓ | **✓** | **final benchmark** |

---

# 20. Một điểm mình muốn bạn lưu ý về RoadBuddy

Mình **không dùng RoadBuddy public test làm test của VERDICT**.

Nó là public test của một challenge khác và hiện license của các public Hugging Face derivatives được ghi là **CC-BY-NC-4.0**. ([Hugging Face][8])

Vì thế:

* dùng để nghiên cứu/internal benchmark: rất hữu ích;
* dùng để tạo training signal: tùy license/nguồn gốc;
* dùng để công bố lại thành VERDICT dataset: phải kiểm tra kỹ terms của challenge trước.

Đây là lý do mình vẫn muốn **own dashcam** là nguồn dữ liệu chính thức của VERDICT.

---

# 21. Nếu phải ưu tiên data ngay ngày mai

Mình sẽ làm theo thứ tự:

### **D1 — Chốt public detector data**

Download/normalize:

1. VNTS Roboflow ~10.9k;
2. HF 82-class ~10.1k;
3. Kaggle VNTS ~3.2k.

Các nguồn này đủ để **ngồi train RF-DETR + RT-DETRv4 ngay**. ([Roboflow][2])

### **D2 — Lấy RoadBuddy**

Dùng làm **temporal bootstrap**, không coi là Zone GT. ([Hugging Face][7])

### **D3 — Thu own frontal dashcam**

Đây là data quan trọng nhất.

### **D4 — Label cực ít**

Tạo:

$$
Seed_{Temporal}
+
Seed_{Detection}
+
Seed_{Geometry}
$$

### **D5 — Chạy model**

Không chờ Gold Zone.

### **D6 — Dùng prediction để sinh candidate**

Rồi human chỉ verify zone.

---

# 22. Và mình nghĩ đây là “data architecture” cuối cùng của M1

```mermaid id="0vgdrz"
flowchart TB

    subgraph EXT["EXTERNAL / EXISTING DATA"]
        A["VN Traffic Sign Datasets<br/>VNTS / HF / Roboflow"]
        B["Zalo RoadBuddy<br/>VN Dashcam"]
        C["Mapillary / other VN street imagery"]
    end

    subgraph OWN["VERDICT OWN DATA"]
        D["Raw Frontal RGB Dashcam"]
        E["Seed Annotations"]
        F["Gold Regulatory Zone"]
    end

    A --> G["Detector Development"]
    B --> H["Temporal Development"]
    C --> H
    C --> G

    D --> H
    D --> E

    E --> G
    E --> H

    G --> I["Sign Detection"]
    H --> J["Sign/Event Localization"]

    I --> K["Sign Instances"]
    J --> K

    D --> L["RGB Geometry"]
    L --> M["Road-centric s,l"]

    K --> N["Zone Candidate"]
    M --> N

    N --> O["Human Regulatory Verification"]
    O --> F

    F --> P["Zone Grounding Training"]
    F --> Q["Frozen Gold Test"]

    P --> R["M1 Model"]
    R --> Q

    Q --> S["M1 Results"]
```

---

## Chốt quan điểm của mình

**Data VN cho perception thì hiện tại đủ để bắt đầu ngay.** Có ít nhất VNTS/Kaggle, Roboflow VNTS và một bản HF 82-class có bbox rõ ràng. ([Kaggle][1])

**Data VN cho temporal dashcam cũng đã có một nguồn công khai đáng dùng là RoadBuddy 2025**, nhưng nó chưa phải Zone dataset. ([Hugging Face][7])

**Data VN cho Regulatory Zone thì mình chưa tìm thấy một benchmark công khai phù hợp** từ các nguồn mình đã kiểm tra. Đây chính là khoảng trống khiến **own dashcam + Gold Zone annotation** trở thành phần bắt buộc nếu muốn claim contribution M1.

Và vì vậy, chiến lược hợp lý nhất không phải:

$$
\text{Tìm một dataset hoàn hảo}
$$

mà là:

$$
\boxed{
\underbrace{\text{Existing VN bbox data}}_{\text{detector}}
+
\underbrace{\text{RoadBuddy}}_{\text{temporal bootstrap}}
+
\underbrace{\text{Own RGB dashcam}}_{\text{core}}
+
\underbrace{\text{Small Gold Zone set}}_{\text{research benchmark}}
}
$$

Mình nghĩ đây là **điểm đã đủ chín để chuyển sang một việc rất cụ thể**: lập một **Data Acquisition & Annotation Plan cho M1**, tức chọn chính xác dataset nào tải về, dataset nào bỏ, license nào được dùng, cần bao nhiêu giờ own dashcam, bao nhiêu episode seed/gold, và với mỗi dataset thì mapping class/annotation vào schema VERDICT thế nào. Đây nên là tài liệu đầu tiên bạn archive trước khi viết code/model.

