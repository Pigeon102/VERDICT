Đúng. Với architecture hiện tại, mình sẽ tách **2 nhánh này thành 2 module perception độc lập**, rồi sau đó mới hợp nhất ở Regulatory Zone Grounding.

## 1. Lane / Road Geometry

### Cần lấy thông tin gì?

Không cần ngay 3D/BEV đầy đủ. Mục tiêu M1 chỉ cần:

```text
RGB
 ↓
Lane detection
 ↓
lane boundaries / centerlines
 ↓
Road-centric projection
 ↓
(s, l)
 ↓
lane_scope
```

Output nên là:

```json
{
  "lanes": [
    {
      "lane_id": "L1",
      "left_boundary": "...",
      "right_boundary": "...",
      "centerline": "..."
    }
  ]
}
```

Sau projection:

```text
L1 ─────────────────────────────
L2 ─────────────────────────────
L3 ─────────────────────────────
          ↑
       ego lane
```

### Dataset

| Dataset         | Dùng cho                              | Giá trị với bạn |
| --------------- | ------------------------------------- | --------------- |
| **BDD100K**     | lane marking + drivable area          | ⭐⭐⭐⭐⭐           |
| **OpenLane-V2** | lane segment + 3D geometry + topology | ⭐⭐⭐⭐⭐           |
| CULane          | lane detection                        | ⭐⭐⭐⭐            |
| TuSimple        | lane detection                        | ⭐⭐⭐             |
| LLAMAS          | lane detection                        | ⭐⭐⭐             |

BDD100K đặc biệt tiện để benchmark ban đầu vì có **lane marking**, drivable area, lane direction/style; traffic light cũng nằm trong cùng dataset. ([GitHub][1])

OpenLane-V2 phù hợp hơn với **phần Regulatory Zone** vì họ đã có lane segments, 3D lane geometry và quan hệ giữa lane với traffic elements. ([GitHub][2])

### Model

Mình sẽ benchmark:

```text
Lane:
├── CLRNet
├── LaneAF
├── UFLD / UFLDv2
└── LaneSegNet   ← đáng chú ý cho lane-segment representation
```

Nhưng với thesis của bạn, **không cần phát minh lane detector mới**.

Mục tiêu experiment là:

> **Lane perception → road coordinate → lane scope**

Quan trọng nhất là metric cuối:

* Lane detection accuracy
* centerline/lane-boundary error
* lane ID consistency
* \(s,l\) projection error
* **lane-scope accuracy**

---

# 2. Traffic Light Detection + State

Nhánh này nên tách thành **2 task**:

```text
RGB
 │
 ▼
Traffic Light Detection
 │
 ▼
Traffic Light Crop
 │
 ▼
State Recognition
 │
 ├── RED
 ├── YELLOW
 ├── GREEN
 └── UNKNOWN
```

Không nên chỉ detect `traffic_light`.

Vì ASP cần fact kiểu:

```text
signal(s1, red).
```

chứ:

```text
traffic_light(s1).
```

### Dataset

**BDD100K** rất hợp để làm baseline đầu tiên. Annotation có:

* traffic light bbox
* `trafficLightColor = red / green / yellow / none`

và đồng thời có lane marking. ([GitHub][1])

**OpenLane-V2** cũng rất quan trọng vì nó annotate traffic lights + attributes và đặc biệt có quan hệ **lane ↔ traffic element**. Dataset mô tả trực tiếp traffic-light color như một attribute. ([GitHub][3])

Do đó mình sẽ dùng:

```text
BDD100K
   ↓
Traffic light detection + color baseline

OpenLane-V2
   ↓
Traffic light + lane association
```

Sau đó mới dùng **Vietnamese dashcam data của bạn** để fine-tune/domain adaptation.

---

# 3. Model nên chọn thế nào?

Đừng tạo quá nhiều model.

### Traffic light

Có thể reuse detector chính của thesis:

```text
RF-DETR / RT-DETRv4 / YOLO26
             ↓
       traffic light bbox
             ↓
       small crop classifier
             ↓
       red / yellow / green
```

Vì traffic light thường **rất nhỏ**, nên experiment cần đặc biệt report:

* mAP50
* mAP50:95
* small-object recall
* color accuracy
* confusion matrix: red/yellow/green
* end-to-end `correct detection + correct color`

OpenLane-V2 cũng nhấn mạnh traffic elements rất nhỏ trong ảnh front-view. ([GitHub][3])

### Lane

Mình ưu tiên:

```text
LaneSegNet / CLRNet
        ↓
lane segments
        ↓
road projection
        ↓
lane scope
```

Không nhất thiết phải chạy một model BEV nặng.

---

# 4. Quan trọng nhất: 2 nhánh này cuối cùng gặp nhau ở đâu?

Đây mới là phần hay của thesis:

```text
                  RGB
                   │
        ┌──────────┴──────────┐
        ↓                     ↓
   Traffic Light           Lane
     Detection             Detection
        ↓                     ↓
   Color / State         Lane Geometry
        │                     │
        ↓                     ↓
   Signal Regulation     Road Projection
        │                     │
        └──────────┬──────────┘
                   ↓
          Regulatory Zone
                   │
       ┌───────────┴───────────┐
       │                       │
    Regulation            Lane Scope
       │                       │
       └───────────┬───────────┘
                   ↓
      Structured Regulatory Facts
                   ↓
                  ASP
```

Ví dụ:

```text
Traffic light:
    RED

Lane geometry:
    L1, L2, L3

Projection:
    signal applies to L1,L2

→

regulation(r1, prohibit, proceed).
signal_state(r1, red).
lane_scope(r1, {L1,L2}).
```

ASP sau đó mới có thể hỏi:

```text
vehicle_lane(v1, L2).
vehicle_position(v1, s).
signal_state(r1, red).

→ applicable(r1,v1).
→ violation(v1,r1).
```

---

## 5. Dataset strategy mình khuyên dùng

Đừng cố tìm **một dataset Việt Nam duy nhất có tất cả**. Làm modular sẽ sạch hơn:

| Experiment                       | Dataset chính                    | Mục đích          |
| -------------------------------- | -------------------------------- | ----------------- |
| Sign detection                   | VN traffic-sign dataset          | detector          |
| OCR                              | VN signs / synthetic + crop      | text              |
| **Lane detection**               | BDD100K + OpenLane-V2            | lane geometry     |
| **Traffic light detection**      | BDD100K + OpenLane-V2            | bbox              |
| **Traffic light state**          | BDD100K + OpenLane-V2            | RGB state         |
| Lane ↔ traffic light association | **OpenLane-V2**                  | topology          |
| Road projection                  | OpenLane-V2 + calibration        | \((x,y)\to(s,l)\) |
| Regulatory Zone                  | **Vietnam dashcam**              | final M1          |
| ASP                              | M1 annotations + synthetic cases | M2                |

BDD100K có lợi thế là **lane + traffic light cùng xuất hiện trong cùng benchmark**, còn OpenLane-V2 đi xa hơn ở **lane/traffic-element topology**. ([GitHub][1])

### Và điểm mình sẽ làm khác cho thesis

**Không train lane/traffic-light detector trực tiếp để output Regulatory Zone.**

Tách thành:

$$
\boxed{
Perception
\rightarrow
Geometry/State
\rightarrow
Grounding
\rightarrow
Regulation
\rightarrow
ASP
}
$$

Như vậy bạn có thể chứng minh độc lập từng component trước, rồi mới chứng minh **lane + traffic light thực sự cải thiện Regulatory Zone và compliance reasoning**.

[1]: https://github.com/bdd100k/bdd100k/blob/master/doc/source/format.rst?utm_source=chatgpt.com "bdd100k/doc/source/format.rst at master · bdd100k/bdd100k · GitHub"
[2]: https://github.com/OpenDriveLab/OpenLane-V2/blob/master/docs/getting_started.md?utm_source=chatgpt.com "OpenLane-V2/docs/getting_started.md at master · OpenDriveLab/OpenLane-V2 · GitHub"
[3]: https://github.com/OpenDriveLab/OpenLane-V2/blob/master/docs/features.md?utm_source=chatgpt.com "OpenLane-V2/docs/features.md at master · OpenDriveLab/OpenLane-V2 · GitHub"
