# Đặc tả VERDICT M1 (bản chốt đề xuất)

Ngày 25/10/2026. **Trạng thái: bản nháp chờ hai thành viên duyệt.** Khi đã duyệt, các phần đánh dấu **[chốt]** không đổi nữa; mọi việc sau đó chỉ là thực nghiệm ra số.

Tài liệu này trả lời, theo đúng thứ tự xử lý:
- mỗi bước làm gì, bằng phương pháp nào, benchmark những model nào;
- vùng hiệu lực được biểu diễn ra sao (khung lý thuyết);
- scene graph và gói bằng chứng chứa gì;
- đưa bằng chứng vào VLM theo những cách nào, và nhóm muốn claim điều gì;
- validator và ASP chạy từng bước thế nào;
- chấm điểm bằng metric gì cho từng khối.

Nguồn tham khảo đầy đủ nằm ở mục 13. Khảo sát trước đó về chữ và embedding ở `docs/research/01_dua_perception_vao_vlm.md`.

---

## 1. Luồng tổng

```mermaid
flowchart TB
  V["Video dashcam (đoạn quay liên tục)"] --> PRE["B1. Tiền xử lý: cắt đoạn, tìm dải telemetry"]
  PRE --> TEL["B2. Đọc telemetry: tốc độ, giờ (nếu có)"]
  PRE --> DET["B3. Detector chung: biển chính + biển phụ (theo loại)"]
  DET --> TRK["Tracker + ghép biển phụ với biển chính"]
  TRK --> READ["B4. Đọc biển phụ: OCR cho chữ, phân loại cho hình"]
  PRE --> EVT["B5. Sự kiện: nút giao, ngõ hẻm, chỗ dừng đỗ"]
  TRK --> EVT2["Sự kiện từ biển: biển hết cấm, biển cùng họ"]
  TEL --> SG["B6. Scene graph (schema mục 6)"]
  READ --> SG
  EVT --> SG
  EVT2 --> SG
  TRK --> SG
  SG --> PK["B7. Gói bằng chứng cho từng biển (mục 7)"]
  ONTO["Ontology QCVN 41:2024"] -.-> PK
  PK --> VLM["B8. VLM điền IR"]
  VLM --> VAL["B9. Validator"]
  ONTO -.-> VAL
  VAL --> ASP["B10. ASP: vùng hiệu lực, trạng thái quy định, giải thích"]
  ONTO -.-> ASP
  ASP --> EVAL["B11. Chấm điểm (mục 11)"]
```

---

## 2. B1–B2. Tiền xử lý và telemetry

**[chốt] Nguyên tắc:** khoảng cách và giờ chỉ lấy từ thông tin in trên dashcam (tốc độ, đồng hồ). Không có thì để trống và **không xét** những gì phụ thuộc vào chúng. Không ước lượng khoảng cách từ hình ảnh trong M1.

Hệ quả cho claim: đầu vào là "video RGB, gồm cả telemetry in trên hình khi có". Khi báo cáo phải ghi rõ điều này.

| Việc | Cách làm | Ghi chú |
| --- | --- | --- |
| Cắt đoạn | Phát hiện chỗ dựng video (đổi cảnh đột ngột, đồng hồ trên hình nhảy quá 2 s) | Vùng hiệu lực không kéo qua ranh giới đoạn |
| Tìm dải telemetry | Trung vị và phương sai từng pixel qua khoảng 200 frame: vùng đứng yên, tương phản cao là dải chữ. Xác nhận tay một lần cho mỗi kênh, lưu làm mẫu | |
| Đọc | OCR vùng đó ở 2–5 fps (PP-OCRv5 hoặc Tesseract, chỉ cho phép ký tự số, `:`, `/`, `km/h`), rồi regex theo từng trường | Ứng viên benchmark: Tesseract, PP-OCRv5, VLM nhỏ trên crop |
| Lọc | Tốc độ 0–150 km/h; thay đổi tốc độ dưới khoảng 15 km/h mỗi giây; đồng hồ phải tăng khoảng 1 s mỗi giây video. Sau đó lọc trung vị | Dải chữ thường chỉ cập nhật 1 lần/giây; số nguyên nên sai khoảng ±0,5 km/h |
| Quãng đường | s = Σ v·Δt, với **Δt lấy theo timestamp của video (pts), không theo số frame**, vì video YouTube có thể có tốc độ khung hình không đều | Không đọc được tốc độ thì s = ∅ |
| Giờ đồng hồ | clock(τ) từ dải chữ | Đồng hồ camera hay bị lệch; chỉ dùng cho điều kiện S.508 |

Tiền lệ: pháp chứng dashcam bằng OCR (Daraghmi & Shawahna, Sensors 2023) và iWatchRoad (arXiv 2508.10945). Lỗi hay gặp: dấu `:` bị đọc thành `.`, vị trí và định dạng dải chữ khác nhau giữa các camera.

---

## 3. B3–B4. Biển chính và biển phụ

### 3.1 Phát hiện chung một detector [chốt]

Một detector duy nhất phát hiện cả biển chính lẫn biển phụ. Biển phụ được chia lớp **theo loại nội dung**, để bước sau biết đọc bằng cách nào:

| Lớp | Ví dụ | Đọc bằng |
| --- | --- | --- |
| Biển chính theo mã QCVN | P.130, P.127 (+ tham số) | Có sẵn trong lớp detector |
| `plate_text_distance` | S.501 "300 m", S.502 "cách 200 m" | OCR + ngữ pháp |
| `plate_text_time` | S.508 "6:00-22:00", "ngày chẵn" | OCR + ngữ pháp |
| `plate_arrow` | S.503 hướng tác dụng | Bộ phân loại hình (tập đóng các hướng) |
| `plate_vehicle_pictogram` | S.505a loại xe | Bộ phân loại hình (tập đóng các loại xe theo QCVN) |
| `plate_text_other` | S.509 thuyết minh | OCR, giữ nguyên chuỗi |
| `plate_multi_panel` | Biển phụ nhiều tầng, chữ lẫn hình | Tách tầng rồi xử lý từng tầng; khó thì gửi crop cho VLM |

**Ghép biển phụ với biển chính:** theo hình học trong từng frame. Biển phụ phải nằm ngay dưới hoặc cạnh biển chính, cùng cột, chồng ngang ít nhất 50% bề rộng, khoảng hở nhỏ hơn khoảng một chiều cao biển. Sau đó bỏ phiếu theo track.

Tiền lệ:
- tìm biển phụ tương đối với biển chính đã phát hiện (Wenzel et al., IEEE IV 2016);
- bộ dữ liệu ATSD có ID nhóm nối biển phụ với biển chính.

**Chưa có bộ dữ liệu biển phụ tiếng Việt nào; đây là một đóng góp có thể nêu.**

| | Mặc định | Ứng viên benchmark |
| --- | --- | --- |
| Detector | YOLO26-m, ảnh 1280, suy luận chia ô (SAHI) cho biển xa | RF-DETR-S/M, DEIMv2-S |
| Ghép | Luật hình học + bỏ phiếu theo track | MLP nhỏ trên đặc trưng cặp; một hộp "cụm biển" bao cả biển chính và biển phụ |
| Pre-label | SAM 3, YOLOE / YOLO-World, Grounding DINO / OWLv2 với prompt "biển báo", "tấm biển chữ nhật dưới biển báo" | |

### 3.2 Đọc nội dung biển phụ [chốt hướng, benchmark phương án]

**Loại biển do detector đưa ra quyết định nhánh xử lý:**
- **Chữ:** OCR (VietOCR, hoặc bộ nhận dạng Latin của PP-OCRv5; bộ mặc định của PP-OCRv5 không có tiếng Việt), rồi ngữ pháp có sẵn (`ocr_grammar.py`) chuyển thành giá trị có kiểu.
- **Hình, mũi tên:** bộ phân loại nhỏ (EfficientNet, ConvNeXt-T, hoặc probe tuyến tính trên DINOv2) trên tập đóng. Dữ liệu huấn luyện sinh từ hình vẽ trong QCVN cộng crop thật.
- **VLM chỉ là phương án dự phòng** cho crop độ tin cậy thấp và biển nhiều tầng, buộc trả lời theo danh sách đóng.

Lý do không đưa thẳng cho VLM: các benchmark cho thấy VLM đọc biển kém.
- MVV (ICCV 2025 Workshop): DINOv2 thắng mọi VLM trong nhận dạng chi tiết biển giao thông.
- TrafficSignEval (arXiv 2604.10436): VLM tốt nhất chỉ khoảng 68%.
- OCRBench v2: đa số mô hình đa phương thức dưới 50/100.

**"Đưa thẳng cho VLM" vẫn là một nhánh benchmark để so sánh.**

| Phương án | Nội dung |
| --- | --- |
| P1 (mặc định) | Chia theo loại: OCR cho chữ, phân loại cho hình, VLM dự phòng |
| P2 | Chỉ VLM đọc crop (Qwen3-VL-8B, InternVL3.5-8B, Vintern-1B) |
| P3 | PaddleOCR-VL đầu cuối |
| P4 | OCR + phân loại, không VLM |

Biểu diễn kết quả: mỗi biển phụ cho ra một **giá trị có kiểu** đúng với trường `modifies` của ontology. Ví dụ: `{field: "time_window", value: [{"from":"06:00","to":"22:00"}]}` hoặc `{field: "vehicle_scope", value: ["truck"]}`. Kèm chuỗi gốc (nếu là chữ) và độ tin cậy.

---

## 4. B5. Tìm sự kiện kết thúc

| Sự kiện | Phương pháp mặc định | Ứng viên benchmark | Dữ liệu |
| --- | --- | --- | --- |
| Biển hết cấm (DP.133/134/135, R.421) | Từ detector biển chính, mốc là lúc xe đi ngang biển | – | D1 |
| Biển mới cùng họ | Suy ra từ track biển: cùng `family` trong ontology, xuất hiện sau | – | – |
| **Nút giao** (vào, ra) | Đặc trưng SigLIP 2 từng frame (2–3 fps), đầu phân loại theo thời gian (CNN 1D / GRU / ActionFormer); huấn luyện trước trên Honda Scenes rồi tinh chỉnh trên dữ liệu Việt Nam | Zero-shot SigLIP 2; VLM trả lời có/không trên 3–5 frame mỗi giây; CNN+LSTM kiểu IntersectNet | Honda Scenes (~80 giờ, nhãn đang đến gần / đang vào / đã qua nút giao 3-4-5 nhánh), D6 |
| **Ngõ hẻm, lối vào** | Cùng mô hình trên, lớp riêng `side_alley`; thêm tín hiệu phân đoạn Mapillary Vistas v2 (Driveway, Curb Cut, vạch dừng, vạch qua đường) và bề rộng lối rẽ | | D6 (gán tách riêng ngõ hẻm) |
| Vị trí quy định dừng đỗ | Biển P và biển phụ từ detector; phân đoạn "Parking" của Mapillary Vistas v2; VLM kiểm trên keyframe | | D6 |
| Hết độ dài S.501 | Suy ra: lúc s(τ) − s(τ_bắt_đầu) ≥ L | Chỉ khi có s | – |
| Hết đoạn | Frame cuối của đoạn | – | – |

Các lớp của bộ tìm nút giao: `approach_junction`, `in_junction`, `side_alley`, `none`. Từ đó sinh sự kiện **vào nút giao** và **ra khỏi nút giao**. Tiền lệ: CLIP tinh chỉnh đạt F1 91,1% trên Honda Scenes (arXiv 2501.05566); độ chính xác phụ thuộc nhiều vào góc nhìn camera (Ballardini et al., Sensors 2021).

---

## 5. Khung lý thuyết vùng hiệu lực [chốt]

### 5.1 Nền hình thức

Dùng **Event Calculus**, theo dạng RTEC (Artikis et al., arXiv 1505.05364):
- quy định là một **fluent**, được **khởi tạo** bởi sự kiện "đi ngang biển";
- fluent **giữ nguyên** (quán tính) cho tới khi bị **chấm dứt** bởi sự kiện kết thúc đầu tiên.

Định nghĩa "broken" của RTEC (khoảng kết thúc ở thời điểm đầu tiên sau khi bắt đầu mà fluent bị chấm dứt) chính là quy tắc "điểm kết thúc hợp lệ đầu tiên" của Điều 26. Event Calculus đã có cách dịch sang ASP (Lee & Palla, JAIR 2012).

Các phần còn lại lấy từ logic pháp lý:
- **ưu tiên:** quan hệ superiority / `Override` của LegalRuleML, và logic mặc định có ưu tiên của Catala;
- **luật kéo dài và luật tức thời:** "persistent" và "transient" (Governatori et al., JURIX 2005);
- **tách nguồn khỏi hiệu lực:** biển là nguồn, quy định là hiệu lực (Lanelet2).

Chưa tìm thấy công trình nào áp Event Calculus cho phạm vi hiệu lực của biển báo. Đây là một điểm mới có thể nêu.

### 5.2 Trục quan sát

- Trục chính là **frame** f ∈ {0, …, N−1} với timestamp t(f). Mọi thứ tự và mọi định nghĩa dựa trên f.
- Quãng đường s: F → ℝ≥0 ∪ {∅}, chỉ có khi đọc được tốc độ; khi có thì không giảm.
- Giờ đồng hồ clock(f) ∈ giờ ∪ {∅}.

### 5.3 Sự kiện (tức thời, gắn với một frame)

| Sự kiện | Mốc |
| --- | --- |
| `SignPassed(σ)` | Frame xe **đi ngang** biển, **không phải** frame thấy biển lần đầu |
| `JunctionEntered(j)`, `JunctionExited(j)` | Vào và ra khỏi nút giao |
| `AlleyPassed(a)` | Đi ngang ngõ hẻm, lối vào |
| `StopAreaPassed(p)` | Vị trí quy định dừng đỗ |
| `EndSignPassed(σ, family)` | Đi ngang biển hết cấm |
| `DistanceElapsed(r)` | Suy ra: frame đầu tiên mà s(f) − s(f₀) ≥ L_r; chỉ khi s có |
| `ClipStart`, `ClipEnd` | Đầu và cuối đoạn |

Mỗi sự kiện mang độ tin cậy p ∈ [0, 1] và các frame làm bằng chứng.

### 5.4 Quy định

r = ⟨id, nguồn σ, họ φ, các khía cạnh A, nội dung κ, kiểu k, tham số, điều kiện C, tầng ưu tiên π⟩

- **Họ φ:** nhóm biển thay thế nhau (ví dụ `speed_limit`), lấy từ trường `family` của ontology.
- **Khía cạnh A:** tốc độ, dừng đỗ, vượt, rẽ trái, quay đầu, đi vào...
- **Nội dung κ:** quy phạm theo từng khía cạnh, ví dụ (tốc độ ≤ 50) hoặc (cấm dừng đỗ).
- **Kiểu k:**
  - kéo dài (persistent): `segment`, `distance`, `area`, `at_junction`;
  - tức thời (transient): `road_entry`, là một lệnh cấm gắn với sự kiện đi vào, không có vùng;
  - `marker`: không tạo quy định, chỉ sinh sự kiện kết thúc.
- **Điều kiện C:** khung giờ, loại xe, làn, hướng, lấy từ biển phụ; giữ tách khỏi vùng (mục 5.8).
- **Tầng π:** loại báo hiệu (người điều khiển > đèn > biển > vạch) × tạm thời/cố định.

### 5.5 Vùng hiệu lực

Với quy định kéo dài r, mốc bắt đầu f₀ = frame của `SignPassed(σ_r)`, cộng khoảng cách S.502 nếu có (S.502 có mà s = ∅ thì bắt đầu ở trạng thái "không xác định").

Tập sự kiện kết thúc theo kiểu, **đây là bảng được chốt theo Điều 26**:

| Kiểu | Term(k, r) |
| --- | --- |
| segment | `JunctionEntered`, `EndSignPassed` (mã nằm trong `ends_at`), biển cùng họ mới, `StopAreaPassed` (P.130, P.131), `DistanceElapsed` (nếu có S.501) |
| distance | `DistanceElapsed`, `EndSignPassed` (DP.135), biển cùng họ mới |
| area | `EndSignPassed` (R.421). **Nút giao không có trong tập này** |
| at_junction | `JunctionExited` của nút giao đầu tiên sau biển |

- **[chốt] `AlleyPassed` không bao giờ có trong Term.** Đây là một fact phủ định ghi rõ trong lý thuyết, không phải bỏ sót.
- f_end(r) = min{ f > f₀ : có e ∈ Term(k, r) xảy ra tại f, với p(e) ≥ θ }.
- Z(r) = [f₀, f_end), và lý do kết thúc là loại của sự kiện đạt min.

### 5.6 Trạng thái kết thúc và kiểm duyệt (censoring)

Mỗi vùng có `endStatus` ∈:
- `observed(lý do)`: thấy sự kiện kết thúc;
- `right_censored`: tới `ClipEnd` vẫn chưa thấy. Biết vùng kéo dài **ít nhất** tới N, **không** ghi là "kết thúc ở hết video";
- `interval_censored[lo, hi]`: kiểu `distance` mà s = ∅, nên chỉ biết khoảng có thể;
- `left_censored`: tại `ClipStart`, trạng thái của mọi họ biển là **không biết**, không phải "không có quy định".

### 5.7 Thay thế khác ghi đè [chốt]

- **Thay thế:** mỗi họ φ là một **fluent một giá trị**. Biển mới cùng họ, xuất hiện sau, khởi tạo giá trị mới và chấm dứt giá trị cũ (quy tắc 2 của RTEC). Vùng cũ **không bao giờ quay lại**.
- **Ghi đè:** cả hai quy định cùng đang có hiệu lực. Quan hệ ưu tiên ≻ ⊆ R × R × A, **theo từng khía cạnh**, quyết định cái nào thực sự áp dụng. Khi quy định ghi đè hết vùng, quy định bị ghi đè **tự có hiệu lực trở lại, không cần biển mới**.
  - Ví dụ: P.127 trong khu R.420 chỉ ghi đè khía cạnh tốc độ (Phụ lục D.17).
- **Phép thử phân biệt** (phải có trong unit test): sau khi quy định kia hết, quy định cũ có quay lại không. Ghi đè thì có, thay thế thì không.

### 5.8 Phạm vi khác điều kiện áp dụng [chốt]

applicable(r, f, ctx) = active(r, f) ∧ C_r(ctx, clock(f))

- **Logic ba giá trị:** điều kiện ra `không xác định` khi không đọc được giờ hoặc không biết loại xe.
- Điều kiện **không bao giờ làm ngắn hay kết thúc vùng**; nó chỉ lọc quy định nào tính tại mỗi frame.
- Tiền lệ: Overture tách `between` (vị trí) khỏi `when` (điều kiện); LegalRuleML tách tính áp dụng khỏi hiệu lực.

### 5.9 Trạng thái quy định theo thời gian

Với mỗi khía cạnh a và frame f, đặt Cand = { r : applicable(r, f) ∈ {đúng, không xác định}, a ∈ A_r }. Loại khỏi Cand những r bị quy định khác thắng theo ≻ ở khía cạnh a. Kết quả S(f, a) là một trong bốn giá trị:
- **quy định r:** còn đúng một quy định và chắc chắn áp dụng;
- **UNKNOWN:** phụ thuộc điều kiện không xác định, hoặc đang ở đoạn bị kiểm duyệt trái;
- **CONFLICT:** còn từ hai quy định trở lên, không so được ưu tiên, nội dung khác nhau. **Không tự chọn**; đây là lỗi kiểu Catala;
- **DEFAULT(a):** không có quy định nào và không bị kiểm duyệt trái (ví dụ tốc độ mặc định theo luật, để sang M2).

Ưu tiên là **thứ tự bộ phận**, không phải thứ tự toàn phần (rulebooks, Censi et al. ICRA 2019).

### 5.10 Độ bất định (bản chốt)

- Suy luận tất định trên các sự kiện có p ≥ θ.
- Sự kiện có θ_low ≤ p < θ được giữ lại để báo cáo **dải bất định**: vùng lõi tới sự kiện không chắc đầu tiên, dải kéo tới sự kiện chắc chắn.
- Dùng logic ba giá trị và biên kiểm duyệt như trên.
- Mở rộng sau M1: Event Calculus xác suất (Skarlatidis et al.).

### 5.11 Cách đọc luật còn mơ hồ

Theo kiểu "Alternatives" của LegalRuleML: mỗi cách đọc có tên, chốt một cách, ghi lại các cách còn lại.
- **ALT-26.9:** ngõ hẻm không làm kết thúc lệnh cấm. Chốt là "không kết thúc", vì sau ngõ hẻm không cần đặt lại biển.
- **ALT-B.27:** biển tốc độ mới cùng họ thay biển cũ. Chốt là "thay"; đây là giả định mô hình hoá.

### 5.12 Chia việc giữa VLM và ASP [chốt]

| VLM quyết định (sự thật, cần nhìn) | ASP quyết định (luật) |
| --- | --- |
| Biển là mã nào trong top-k | Biển có vùng hiệu lực không, kiểu gì |
| Biển phụ nói gì, thuộc biển nào | Biển phụ có được phép không |
| Sự kiện nào có thật, nút giao thật hay ngõ hẻm, có nằm trên đường xe đi không | Sự kiện nào là điểm kết thúc hợp lệ đầu tiên |
| Đề xuất điểm kết thúc | Điểm luật suy ra có trùng điểm VLM đề xuất không; trạng thái quy định; ưu tiên |

**Hai đường ra cùng một kết quả:**
- VLM đề xuất điểm kết thúc;
- ASP tự suy ra điểm kết thúc từ các sự kiện VLM đã xác nhận.

Trùng thì nhận; lệch thì abstain kèm lý do.

---

## 6. B6. Schema scene graph [chốt cấu trúc]

```jsonc
{
  "schema": "verdict-scene/2",
  "clip": {"id": "yt_abc_0001", "source": {"video_id": "abc", "t_start": "00:12:30", "t_end": "00:19:10"},
           "fps_nominal": 30, "n_frames": 12000, "pts": "timestamps.npy"},
  "telemetry": {"speed_available": true, "clock_available": true, "overlay_box": [12, 680, 420, 712],
                "unit": "km/h", "source_model": "ppocrv5@x"},
  "ego": [{"f": 0, "t": 0.0, "v_kmh": 32, "s_m": 0.0, "clock": "07:41:05"}],     // s_m, clock có thể là null
  "signs": [{
    "id": "S1", "track": {"frames": [310, 395], "best_crop": "crops/S1.jpg"},
    "codes": [{"code": "P.130", "p": 0.92}, {"code": "P.131a", "p": 0.05}],          // top-k
    "params": {}, "f_passed": 402, "provenance": {"model": "yolo26m-qcvn@v2", "conf": 0.92}
  }],
  "plates": [{
    "id": "SUB1", "of": "S1", "pair_conf": 0.88, "type": "plate_text_time",
    "track": {"frames": [312, 394], "best_crop": "crops/SUB1.jpg"},
    "read": {"method": "vietocr", "raw": "6h-22h", "conf": 0.81},
    "value": {"code": "S.508", "field": "time_window", "value": [{"from": "06:00", "to": "22:00"}]}
  }],
  "events": [
    {"id": "J2", "type": "junction_entered", "f": 1180, "p": 0.90, "evidence_frames": [1150, 1185],
     "provenance": {"model": "siglip2-temporal@v1"}},
    {"id": "A1", "type": "alley_passed", "f": 760, "p": 0.74},
    {"id": "E9", "type": "end_sign_passed", "code": "DP.135", "f": 1630, "p": 0.95, "sign": "S7"},
    {"id": "END", "type": "clip_end", "f": 11999, "p": 1.0}
  ],
  "edges": [["S1", "has_plate", "SUB1"], ["S7", "is_end_sign_for", "S1"]]   // thứ tự theo f là ngầm định
}
```

Quy tắc:
- mọi đối tượng có `id`, khoảng frame, độ tin cậy và `provenance` (model nào, phiên bản nào);
- trường không có thì để `null`, không bịa;
- vị trí chính là `f`, còn `s_m` là phụ;
- phần chung cho mọi biển (ego, telemetry) để ở cấp clip.

---

## 7. B7. Gói bằng chứng và cách đưa vào VLM

### 7.1 Nội dung gói (cái gì) [chốt]

Với mỗi biển S:
1. **Crop:** biển chính, các biển phụ; tuỳ mức, thêm frame quanh lúc đi ngang biển.
2. **Danh tính:** top-k mã kèm xác suất, tham số.
3. **Biển phụ:** loại, chuỗi gốc, giá trị có kiểu, độ tin cậy.
4. **Dòng thời gian:** các sự kiện sau f_passed, xếp theo f, kèm ID, loại, thời gian tương đối (giây), khoảng cách tương đối (mét, nếu có), độ tin cậy.
5. **Quan hệ tính sẵn:** ví dụ "J2 là nút giao đầu tiên sau S1", "A1 là ngõ hẻm, nằm trước J2".
6. **Luật của biển (từ ontology):** kiểu hiệu lực, Term(k), biển phụ được phép, điều khoản.

Các mức I0–I4 (đã có) bật dần các phần trên: I0 chỉ frame; I1 + crop; I2 + danh tính + biển phụ; I3 + dòng thời gian; I4 + quan hệ + luật.

### 7.2 Cách đưa vào (như thế nào): các nhánh benchmark

| Nhánh | Cách đưa | Ghi chú |
| --- | --- | --- |
| R1 Ngôn ngữ tự nhiên | Gói viết thành đoạn văn | Đầu vào dễ đọc nhất với người |
| R2 Ngôn ngữ có cấu trúc | JSON (hiện tại); thêm YAML, Markdown | Báo kết quả trên ít nhất 3 cách viết (FormatSpread khuyên vậy) |
| R3 Đánh dấu lên ảnh | R2 + vẽ ID lên frame (Set-of-Mark) hoặc đánh số frame (NumPro) | Kiểu marker làm dao động 10–20 điểm; thử ít nhất 3 kiểu |
| R4 Embedding | ID dạng chữ + token embedding cho mỗi đối tượng qua MLP | Cần căn chỉnh trên dữ liệu tổng hợp |
| R5 Latent | Chuyên gia VLM (ví dụ đọc biển phụ) gửi hidden state / KV cho VLM suy luận | Phụ lục thử nghiệm |
| Biến thể độ tin cậy | Không có / top-1 + điểm / top-k + xác suất / top-k + mức chữ ("cao, vừa, thấp") / cổng tất định trong ASP | Trục chính của claim (mục 7.3) |

### 7.3 Claim nhóm nhắm tới (giả thuyết kiểm chứng được)

**Claim nền (từ đề xuất ban đầu):** gói bằng chứng theo dòng thời gian dọc đường, cộng luật từ ontology và ASP kiểm chứng, giúp VLM nhỏ xác định vùng hiệu lực tốt hơn so với VLM chạy một mình trên frame thô. Kiểm bằng I0 so với I4 + ASP, trên nhiều VLM.

**Claim chính đề xuất: truyền độ bất định từ perception sang VLM.** Chưa có nghiên cứu có kiểm soát nào cho chuỗi perception → VLM. Gồm hai giả thuyết:

- **H1. VLM chỉ dùng độ tin cậy sau khi được huấn luyện; cổng tất định là đối thủ mạnh.**
  - **Giả thuyết:**
    - zero-shot, đảo ngẫu nhiên các độ tin cậy trong gói gần như không đổi đáp án;
    - sau LoRA trên dữ liệu tổng hợp có nhiễu được kiểm soát, VLM thực sự dựa vào chúng;
    - khi top-1 sai, top-k kèm xác suất thắng cả top-1 lẫn một cổng ngưỡng đặt trong ASP.
  - **Bác bỏ nếu:**
    - sau LoRA, đảo độ tin cậy chỉ làm lệch dưới 1 điểm;
    - hoặc top-k kèm xác suất không hơn cổng ASP trên dữ liệu thật.
  - **Cơ sở:**
    - danh sách top-k giúp +9,3 điểm trên dữ liệu lái xe (Hu et al., CVPR 2026);
    - cổng tất định dùng độ tin cậy lại hơn việc ghi độ tin cậy vào prompt (Naderi et al., Interspeech 2024);
    - LLM suy luận kém với xác suất ghi trong đề bài (BLInD).
- **H2. Chữ lấn át ảnh.**
  - **Giả thuyết:**
    - giá trị sai nhưng có độ tin cậy cao trong gói (ví dụ OCR đọc sai) làm VLM theo gói hơn 70% số lần;
    - LoRA trên dữ liệu có xung đột (độ tin cậy thấp, ảnh trái với chữ) sửa được ít nhất một nửa mà không giảm quá 2 điểm khi gói đúng.
  - **Bác bỏ nếu:** tỉ lệ theo gói sai dưới 40%, hoặc sửa được dưới 25%.
  - **Cơ sở:**
    - LLaVA-NeXT-7B theo chữ sai 85,5% số lần;
    - SFT đưa Qwen2-VL-7B từ 50,8 lên 82,7 khi chữ bị làm hỏng (Deng et al., CVPR 2025).

**Giả thuyết phụ** (mục kiểm tra độ bền vững):
- **H3. Định dạng:** zero-shot các định dạng lệch nhau ít nhất 5 điểm; sau LoRA trên nhiều định dạng còn dưới 2 điểm; cách viết ID ("E3", "event_3", "[3]") có ảnh hưởng.
- **H4. Đánh dấu:** vẽ ID lên frame thêm dưới 2 điểm và dao động theo kiểu marker lớn hơn mức tăng; riêng đánh số frame giúp xếp thứ tự thời gian.
- **H5. Latent / embedding:** làm mất ID và con số nếu không giữ neo dạng chữ (XBridge: entity F1 khoảng 30% khi không có neo). Để làm phụ lục.

**Thiết lập chung:**
- một model gốc cố định (ví dụ Qwen3-VL-8B, hoặc model 4B lượng tử 4-bit + LoRA trên RTX 3090);
- ít nhất 3 cách viết gói, 3 seed;
- huấn luyện và chạy ablation có kiểm soát nhiễu trên episode tổng hợp từ ontology + ASP;
- khoảng 300 episode thật chỉ để kiểm tra cuối.

---

## 8. B8. VLM

**Vai trò:** điền IR (mục 5.12). Không viết luật, không viết giải thích.

**Đầu ra:** IR JSON theo schema sinh từ ontology, ép bằng decode có ràng buộc (xgrammar trong vLLM).

Danh sách benchmark, **cần đối chiếu model card và hỗ trợ trong vLLM trước khi chốt**:

| Model | Cỡ | Ra mắt |
| --- | --- | --- |
| Qwen3.5 | 4B, 9B | 03/2026 |
| Qwen3-VL | 4B, 8B | 10/2025 |
| Gemma 4 | E4B (26B-A4B nếu vừa 24 GB) | 04/2026 |
| LLaVA-OneVision-1.5 | 4B, 8B | 09/2025 |
| InternVL3.5 | 8B | 2025 |
| Vintern-1B (tiếng Việt) | 1B | 2024 |
| Qwen2.5-VL | 7B | 02/2025, làm mốc cũ |

Ma trận chạy: mỗi model × {I0 không ràng buộc, I0 có schema, I2, I4, I4 + ASP, I4-oracle + ASP}.
- **Đợt lọc:** mọi model, chỉ I4 và I4 + ASP, trên episode tổng hợp + 30–50 episode gán nhanh.
- **Đợt đầy đủ:** 2–3 model × đủ ma trận × các nhánh mục 7.2.

---

## 9. B9. Validator: kiểm theo thứ tự

1. **Cú pháp:** JSON đúng schema. Có decode ràng buộc nên gần như luôn đạt; không đạt thì `abstain: no_ir`.
2. **Mã biển:** có trong ontology (`unknown_sign`); không phải biển kết thúc (`sign_has_no_zone`).
3. **Bằng chứng:** mọi ID trong `evidence` và trong `termination` có trong gói. **Đổi `unknown_evidence` từ cảnh báo thành lỗi.**
4. **Biển phụ:** được phép với biển này (`supplement_not_allowed`).
5. **Điểm kết thúc:**
   - ID có thật hoặc là `open` / `unknown` / `length` (`unknown_event`);
   - loại khớp với sự kiện (`event_type_mismatch`);
   - loại nằm trong Term(k) của biển (`end_type_not_allowed`). Mục này bao cả biển cấm đi vào (Điều 26.3) và ngõ hẻm (Điều 26.9);
   - chọn `length` thì biển phải nhận S.501 (`length_not_allowed`).
6. **Cảnh báo, không chặn:**
   - mã biển không nằm trong top-k của detector;
   - tham số lệch với lớp detector;
   - có điều kiện giờ mà không thấy S.508;
   - có khoảng cách bắt đầu mà không thấy S.502;
   - độ dài lệch với giá trị đọc từ S.501.

Có lỗi thì quy định đó ra `abstain: validator:<mã lỗi>` và không đi vào ASP.

---

## 10. B10. ASP: hình thành và giải từng bước

### 10.1 Đầu vào (fact)

| Nguồn | Fact |
| --- | --- |
| Ontology (`facts.lp`) | `ends_at(Code, Type)`, `extent_kind(Code, Kind)`, `family(Code, F)`, `supp_allowed(Code, S)`, `terminates(EndCode, Code)`, `overrides(A, B, Aspect)` |
| Scene graph | `event(E, Type, F)`, `event_conf(E, P)`, `s_at(F, S)` (chỉ khi có), `clock_at(F, T)` (chỉ khi có), `clip_end(F)` |
| IR của VLM | `regulation(R)`, `reg_sign(R, Code)`, `passed(R, F0)`, `cond(R, Kind, Value)`, `confirmed(E)` hoặc `rejected(E)` (VLM xác nhận sự kiện), `chosen_end(R, E)` hoặc `chosen_open(R)` / `chosen_length(R)` / `chosen_unknown(R)` |

### 10.2 Các bước giải

1. **Khởi tạo:** `initiated(R, F0) :- regulation(R), passed(R, F0), not marker(R).`
2. **Ứng viên kết thúc:** `term_candidate(R, E, F)` khi loại của E thuộc Term(kind(R)), F > F0, E được VLM xác nhận và đủ tin cậy. Ngõ hẻm không bao giờ là ứng viên.
3. **Điểm kết thúc luật suy ra:** `rule_end(R, E, F)` là ứng viên có F nhỏ nhất (min theo frame). Với kiểu distance: thêm `DistanceElapsed` khi có s.
4. **So với VLM:**
   - `chosen_end(R, E)` trùng `rule_end` thì nhận;
   - VLM chọn sự kiện sau `rule_end` thì `abstain(earlier_valid_event_skipped)`;
   - VLM chọn sự kiện không thuộc Term thì `abstain(end_type_not_allowed)`;
   - VLM chọn "mở" mà có `rule_end` thì `abstain(open_but_valid_end_observed)`.
5. **Trạng thái kết thúc:**
   - có `rule_end` thì `observed(lý do)`;
   - không có thì `right_censored`;
   - kiểu distance mà không có s thì `interval_censored`.
6. **Thay thế:** biển cùng họ mới là một ứng viên kết thúc (đã nằm trong bước 2).
7. **Điều kiện áp dụng:** `applicable(R, F)` ba giá trị theo `cond` và `clock_at`.
8. **Ưu tiên:** `suppressed(R, Aspect, F)` khi có R' cùng khía cạnh, cùng đang hiệu lực, và `overrides(R', R, Aspect)` hoặc thắng theo tầng π.
9. **Trạng thái quy định:** `state(F, Aspect, R | unknown | conflict | default)`. Tính theo đoạn: chỉ đổi tại các frame có sự kiện, nên không phải tính cho từng frame.
10. **Giải thích:** in kèm các atom đã dẫn tới kết quả:
    - `initiated`, `term_candidate`, `rule_end`, `overrides`;
    - fact ontology và điều khoản tương ứng.

    Từ đó sinh câu giải thích bằng template. VLM không viết phần này.

### 10.3 So với code hiện tại (cần sửa)

- Đổi trục từ mét (`start_s`, `event(E, T, S)`) sang **frame**; mét chỉ dùng cho `DistanceElapsed`.
- Thêm `rule_end` (ASP tự suy ra điểm kết thúc) bên cạnh việc kiểm lựa chọn của VLM.
- Tách `JunctionEntered` / `JunctionExited`; kiểu at_junction kết thúc ở `JunctionExited`.
- Thêm `endStatus`, khái niệm họ biển một giá trị, trạng thái quy định, `CONFLICT`, logic ba giá trị cho điều kiện.
- Thêm phần xuất chuỗi suy diễn.
- Giữ 48 tình huống test hiện có, chuyển sang trục frame. Thêm test "ghi đè thì quay lại, thay thế thì không".

---

## 11. B11. Metric cho từng khối

| Khối | Metric chính | Metric phụ | Dữ liệu |
| --- | --- | --- | --- |
| Telemetry | Đúng nguyên trường; MAE tốc độ (km/h) | Sai số quãng đường (%) trên đoạn 200 m / 500 m / 1 km; MAE giờ (s); tỉ lệ frame đọc được | 300–500 crop dải chữ từ ít nhất 10 kênh |
| Detector | mAP50, mAP50-95 theo lớp | AP vật thể nhỏ; recall biển phụ ở độ chính xác cố định | D1, D2 |
| Ghép biển phụ | F1 cặp | Đúng cả cụm (biển chính + đủ biển phụ) theo track | 300–500 cặp |
| Đọc biển phụ | Đúng trường sau chuẩn hoá (khoảng cách, khung giờ, tập loại xe, hướng) | CER; tỉ lệ bịa trường; chia theo chiều cao crop (dưới 20 px, 20–40 px, trên 40 px) | D3 |
| Nút giao / ngõ hẻm | F1 sự kiện trong dung sai ±1 s | **Số nút giao báo nhầm trên mỗi km**; đúng nút giao so với ngõ hẻm; mAP theo tIoU | D6 |
| VLM (IR) | F1 từng trường; đúng ID sự kiện kết thúc | JSON hợp lệ; tỉ lệ abstain; độ nhạy với độ tin cậy (H1); tỉ lệ theo chữ sai (H2); độ lệch giữa các định dạng (H3) | D8, tổng hợp |
| Validator, ASP | Bắt đúng câu trả lời sai luật (precision, recall trên lỗi cố ý cài vào) | 48+ tình huống test; kiểm thử đột biến | Test |
| **Vùng hiệu lực (X6)** | (a) Ghép vùng theo biển; (b) **đúng trạng thái kết thúc** {lý do, bị kiểm duyệt}, với lỗi "kết thúc nhầm" và "bỏ sót kết thúc"; (c) **sai số điểm kết thúc theo dung sai** (kiểu SoccerNet, trung bình trên nhiều dung sai), chỉ tính khi cả hai đều thấy | (d) tIoU có xét kiểm duyệt, luôn báo kèm (b); (e) sai số điểm bắt đầu (frame); (f) **độ đúng trạng thái quy định theo từng frame / mIoU theo khía cạnh**; (g) thống kê độ dài vùng bằng Kaplan–Meier; (h) risk–coverage, AURC | D9 |
| Toàn hệ | Độ trễ mỗi biển, VRAM, số token prefill | | |

---

## 12. Quyết định đã chốt trong tài liệu này, và còn mở

**Chốt khi duyệt tài liệu:**
- khoảng cách chỉ từ telemetry, không có thì không xét;
- một detector cho cả biển chính và biển phụ theo loại;
- đọc biển phụ chia theo loại, VLM chỉ dự phòng;
- khung Event Calculus với trục frame;
- bảng Term(k);
- thay thế và ghi đè;
- tách phạm vi khỏi điều kiện;
- trạng thái quy định 4 giá trị;
- schema scene graph;
- nội dung gói bằng chứng;
- chia việc VLM / ASP;
- validator 6 bước;
- metric.

**Đã chốt từ nhóm (25/10, Nhân, `docs/02_nhat_ky_thi_nghiem.md`):** phạm vi M1 là **9 mã nhóm A + B**: P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a. Nhóm C (`at_junction`: P.123, P.124, P.137, P.139, P.103c) ra ngoài M1. Ontology vẫn giữ các mục này, nhưng không gán nhãn và không chấm điểm. Vì vậy hàng `at_junction` trong bảng Term(k) ở mục 5.5 không dùng trong M1.

**Còn mở:**
1. **P.101, P.102 trong phạm vi 9 mã.** Slide tuần 2 xếp chúng vào nhóm B, "hết ở nút giao kế tiếp". Ontology và Điều 26.3 nói đây là biển cấm đi vào: không có vùng hiệu lực, chỉ có ràng buộc tại điểm đi vào. Cần chốt một trong hai rồi sửa chỗ kia:
   - giữ chúng trong phạm vi nhưng chấm như ràng buộc tại một điểm;
   - hoặc chuyển chúng ra ngoài phạm vi vùng hiệu lực.
2. **Gán D8/D9 trên RoadBuddy.** Clip dài 5–15 s, nên phần lớn vùng hiệu lực sẽ là `right_censored`. Như vậy chấm được biển, biển phụ và việc "chưa kết thúc", nhưng gần như không chấm được điểm kết thúc. Đề xuất: dùng RoadBuddy để gán D8 và tập lọc; gold D9 cho điểm kết thúc lấy từ đoạn YouTube dài.
3. Ngưỡng θ, θ_low.
4. Danh sách VLM cuối cùng, sau khi đối chiếu model card.
5. Claim chính: H1 + H2 (đề xuất), hay chỉ claim nền.
6. Làn đường: chỉ làn của xe mình, hay thêm điều kiện tập làn (đề xuất: để M2).

---

## 13. Nguồn

**Khung hình thức:**
- RTEC: Artikis et al., arXiv 1505.05364; IEEE TKDE 2015
- Event Calculus: Kowalski & Sergot 1986; Shanahan 1999
- Dịch Event Calculus sang ASP: Lee & Palla, JAIR 43, 2012
- Event Calculus xác suất: Skarlatidis et al., arXiv 1207.3270
- LegalRuleML Core 1.0 (OASIS 2021)
- Norm Modifications in Defeasible Logic: Governatori et al., JURIX 2005
- Defeasible logic: Antoniou et al., ACM TOCL 2001
- Catala: Merigoux et al., arXiv 2103.03198
- Rulebooks: Censi et al., ICRA 2019, arXiv 1902.09355
- Lanelet2: Poggenhans et al., ITSC 2018, và tài liệu regulatory element
- ASAM OpenDRIVE 1.9.0 (Signals); CommonRoad; Overture Maps
- MapDR: Chang et al., CVPR 2025, arXiv 2410.23780
- Maierhofer et al., IEEE IV 2020 và 2022; Esterle et al., arXiv 2007.00330; Rizaldi & Althoff, ITSC 2015
- Allen 1983
- Suchan et al., arXiv 2012.14359

**Chấm điểm:**
- ActivityNet (CVPR 2015); THUMOS (arXiv 1604.06182)
- Alwassel et al., ECCV 2018
- SoccerNet-v2, arXiv 2011.13367
- Kaplan & Meier, JASA 1958

**Perception:**
- Wenzel et al., IEEE IV 2016
- ATSD (Data 2023); MTSD (arXiv 1909.04422); DFG (arXiv 1904.00649)
- YOLO26 (Ultralytics docs); RF-DETR (arXiv 2511.09554); DEIMv2 (arXiv 2509.20787)
- SAHI (arXiv 2202.06934); SAM 3 (arXiv 2511.16719); YOLOE (arXiv 2503.07465)
- VietOCR; PP-OCRv5 (arXiv 2507.05595); PaddleOCR-VL (arXiv 2510.14528)
- OCRBench v2 (arXiv 2501.00321); MVV (arXiv 2508.02047); TrafficSignEval (arXiv 2604.10436)
- Honda Scenes (arXiv 1905.12708); HDD (arXiv 1811.02307); Mapillary Vistas v2
- SigLIP 2 (arXiv 2502.14786); ActionFormer (arXiv 2202.07925); CLIP trên Honda Scenes (arXiv 2501.05566)
- Ballardini et al., Sensors 2021
- Daraghmi & Shawahna, Sensors 2023; iWatchRoad (arXiv 2508.10945)
- VLSP 2025 MLQA-TSR (arXiv 2510.20381); VinText (CVPR 2021); Vintern-1B (arXiv 2408.12480)

**Cách đưa bằng chứng:**
- FormatSpread (arXiv 2310.11324)
- He et al. (arXiv 2411.10541)
- Promptception (arXiv 2509.03986)
- Rosenthal et al. (arXiv 2511.22341)
- When Punctuation Matters (arXiv 2508.11383)
- Caption This, Reason That (arXiv 2505.21538)
- Words or Vision (arXiv 2503.02199)
- Naderi et al. (arXiv 2407.21414)
- HyPoradise (arXiv 2309.15701)
- Seeing Clearly, Reasoning Confidently (arXiv 2602.19615)
- BLInD (arXiv 2402.09614)
- Set-of-Mark (arXiv 2310.11441)
- List Items One by One (arXiv 2404.16375)
- Visually Prompted Benchmarks Are Surprisingly Fragile (arXiv 2512.17875)
- NumPro (arXiv 2411.10332)
- Latent và embedding:
  - Cache-to-Cache (arXiv 2510.03215)
  - LatentMAS (arXiv 2511.20639)
  - Vision Wormhole (arXiv 2602.15382)
  - XBridge (arXiv 2608.11676)
  - CIPHER (arXiv 2310.06272)
  - Communicating Activations (arXiv 2501.14082)

Các con số trích từ những bài trên do agent đọc tự động, nên **cần mở PDF kiểm lại trước khi đưa vào báo cáo hay slide**.
