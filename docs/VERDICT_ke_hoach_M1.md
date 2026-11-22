# VERDICT — Kế hoạch triển khai M1

> **Lịch sử (22/11/2026):** file này viết khi dự án còn chia M1 / M2 thành hai giai đoạn. Nay vùng hiệu lực và kết luận tuân thủ làm chung. Xem [final/01_proposal.md](final/01_proposal.md) và [final/05_ke_hoach.md](final/05_ke_hoach.md).

Cập nhật: 25/09/2026 · Bản gốc có thể sửa và comment: https://claude.ai/code/artifact/7361a241-7dff-4180-bfb4-5b7dc40a3fb5

## Mục tiêu và phạm vi

Trong 12 tuần, nhóm chạy được pipeline M1 từ video dashcam đến regulatory zone có trace chứng minh, đánh giá trên một tập gold zone đóng băng, kèm các ablation chứng minh contribution.

Kết quả cuối cần có:

1. **Bước cốt lõi — đưa bằng chứng vào MLLM**: gói bằng chứng theo trục s (crop biển, OCR, lớp detector, timeline sự kiện, ứng viên ontology) → MLLM sinh fact và chọn điểm kết thúc zone, kèm con trỏ bằng chứng → ASP kiểm chứng. Đây là đóng góp chính; các phần còn lại phục vụ bước này.
2. **Ontology v1.0** cho khoảng 30–50 mã biển QCVN 41:2024 (biển cấm, hết cấm, khu đông dân cư, biển phụ S.501–S.509), biên dịch được ra ASP, schema gói bằng chứng, JSON schema đầu ra và bảng ánh xạ lớp detector.
3. **Bộ dataset có phiên bản**: detector biển chính, biển phụ, OCR biển phụ, đèn giao thông, temporal, own dashcam, episode quy định cho bước MLLM, và **tập gold zone** (test đóng băng, không bao giờ auto-label).
4. **Pipeline chạy end-to-end**: detect + track → nhóm biển → OCR → tọa độ s + sự kiện → gói bằng chứng → MLLM → ASP → zone + verdict hoặc abstain.
5. **Bảng kết quả**: ablation đầu vào I0–I4 của bước MLLM, ZoneIoU (tách lõi chắc chắn và dải bất định), risk–coverage, và các ablation A (frame vs s-anchored), C (MLLM phán thẳng vs fact + ASP), G (MLLM tự sinh zone vs có ASP kiểm chứng).

Ngoài phạm vi 12 tuần: compliance đầy đủ trên quỹ đạo xe khác (M2), BEV đầy đủ, train MLLM (chỉ dùng inference, không fine-tune trừ khi còn thời gian).

Giả định cần chốt:

- Mốc kết thúc là tuần 12 (khoảng 21/12/2026). Nếu hạn nộp khác, co giãn lịch theo tỉ lệ.
- Cần một server GPU mới (tối thiểu 1 GPU 24GB hoặc MIG 20GB như trước) từ tuần 2. Hiện chưa có.
- Own dashcam: nhóm tự quay được khoảng 3–5 giờ video đường VN có biển phụ và nút giao. Chỉ có video RGB, không có GPS hay log tốc độ.

## Bước cốt lõi: đưa bằng chứng vào MLLM

Đóng góp chính của M1 nằm ở cách biểu diễn bằng chứng đưa vào MLLM, không nằm ở detector hay OCR. MapDR đưa ảnh, chữ OCR và làn vào MLLM để trả lời "quy định áp cho làn nào". VERDICT đưa thêm trục đường s và các sự kiện dọc đường để trả lời "quy định hiệu lực tới đâu", và buộc MLLM trả lời trong tập đóng của ontology để ASP kiểm chứng được.

Kiến trúc M1 đã chốt ngày 26/09/2026 (chi tiết trong [`VERDICT_architecture_M1.md`](VERDICT_architecture_M1.md)): RGB → Scene Observation Graph → Regulatory IR → ontology validator → ASP → Regulatory Zone. Gói bằng chứng gồm phần liên quan của Scene Observation Graph và subgraph QCVN. M1 không dùng encoder học được (E1/E2); temporal localization chỉ dùng để tìm sự kiện kết thúc, không làm cổng lọc frame.

| | [MapDR — RuleVLM](https://arxiv.org/abs/2410.23780) | VERDICT |
| --- | --- | --- |
| Ảnh | 1 ảnh trước xe, ViT 256×256 | Crop biển chính + biển phụ nét nhất trong track, thêm 1 ảnh ngữ cảnh |
| Chữ | Kết quả OCR + vị trí chữ trên biển | OCR đã chuẩn hoá thành giá trị có kiểu (giờ, mét, loại xe) + confidence |
| Hình học | Đường tâm làn dạng chuỗi điểm 3D, qua encoder riêng + adapter | **Timeline dọc trục s**: vị trí biển, các sự kiện ứng viên (nút giao, biển hết cấm, biển cùng họ) kèm khoảng cách và confidence |
| Từ vựng đầu ra | 8 thuộc tính JSON do tác giả định nghĩa | Enum lấy từ ontology QCVN 41:2024, kèm định nghĩa ngắn, luôn có `unknown` |
| Đầu ra | Rule JSON + đồ thị rule↔làn | Fact + sự kiện nào kết thúc zone (chọn theo id trong gói) + con trỏ bằng chứng |
| Kiểm chứng | Không | ASP đối chiếu với luật kết thúc của ontology; lệch thì abstain có lý do |
| Huấn luyện | LoRA trên Qwen, 20 epoch, ViT đóng băng | Zero/few-shot trước; LoRA trên episode train nếu còn thời gian |

Gói bằng chứng cho một quy định ứng viên (ví dụ):

```json
{"candidate": "rc_07",
 "sign_group": {"main": {"crop": "f0412_c3.jpg", "detector_topk": [["P.123a", 0.91], ["P.123b", 0.05]]},
                "supplements": [{"crop": "f0412_c4.jpg", "type": "S.508", "ocr": "6h-22h",
                                 "parsed": {"from": "06:00", "to": "22:00"}, "conf": 0.88}]},
 "s_sign": 120.4,
 "timeline": [{"id": "e1", "type": "intersection", "s": 184.0, "conf": 0.62, "crop": "f0520.jpg"},
              {"id": "e2", "type": "DP.133", "s": 251.5, "conf": 0.94},
              {"id": "e3", "type": "video_end", "s": 402.0}],
 "ontology": {"P.123a": {"meaning": "Cấm rẽ trái", "ends_at": ["intersection", "DP.133", "DP.135"]}}}
```

Đầu ra của MLLM là **Regulatory IR**, ràng buộc theo schema: `semantic`, `scope` (làn, loại xe), `condition`, `start`, `termination` gồm `type` và `event` (một id trong timeline, `open` hoặc `unknown`; bắt buộc), `evidence` (các id đã dùng). IR đi qua **ontology validator** (kiểm kiểu, biển phụ hợp lệ, loại kết thúc có trong `ends_at`, id có trong gói) rồi mới vào ASP. MLLM không sinh code ASP.

MLLM được giao việc chọn sự kiện kết thúc vì đây là chỗ cần hiểu cảnh: luật ghi "hết hiệu lực tại nút giao", nhưng một lối rẽ vào hẻm nhỏ có tính là nút giao hay không thì phải nhìn ảnh mới biết. ASP kiểm tra lựa chọn đó: loại sự kiện có nằm trong `ends_at` của họ biển không, và có sự kiện hợp lệ nào sớm hơn mà confidence cao không. Không qua kiểm tra thì abstain kèm lý do.

Thí nghiệm lõi (X3) thay dần đầu vào để đo đóng góp của từng thành phần trong gói:

| Biến thể | Đầu vào MLLM | Ý nghĩa |
| --- | --- | --- |
| I0 | Chuỗi frame thô | MLLM end-to-end, không có cấu trúc |
| I1 | + crop biển chính và biển phụ | Tác dụng của detector + track |
| I2 | + OCR đã chuẩn hoá + lớp detector | Tương đương mức thông tin của MapDR (ảnh + chữ) |
| I3 | + timeline trục s | Đóng góp của biểu diễn road-centric |
| I4 | + ứng viên ontology, đầu ra ràng buộc, ASP kiểm chứng | Đầy đủ VERDICT |
| I4-oracle | Như I4, nhưng gói dựng từ nhãn đúng (D8) thay vì từ model | Tách lỗi perception khỏi lỗi suy luận; setting ngang MapDR (vốn dùng thành phần cho sẵn) |

Metric: F1 rút quy định (cùng cách đo precision/recall với MapDR để so sánh được), độ chính xác sự kiện kết thúc, ZoneIoU, và đường risk–coverage. Schema gói bằng chứng do Người A sinh từ ontology (giao diện I1); Người B viết bộ dựng gói và chạy thí nghiệm.

## Phân công và giao diện giữa hai người

**Người A** sở hữu dữ liệu và ý nghĩa pháp lý: dataset, nhãn, ontology, tập gold. **Người B** sở hữu mọi thứ chạy trên GPU: pipeline, model, thí nghiệm, bảng kết quả. Hai bên chỉ trao đổi qua 4 giao diện cố định bên dưới, nên mỗi người làm song song mà không chờ nhau.

```mermaid
flowchart LR
    A["Người A<br/>dataset + ontology"]
    B["Người B<br/>pipeline + model"]
    A -- "I1: ontology build" --> B
    A -- "I2: dataset manifest" --> B
    B -- "I3: pre-label / zone candidate" --> A
    A -- "I4: gold test (chỉ qua eval script)" --> B
```

| Giao diện | Chiều | Nội dung | Quy ước |
| --- | --- | --- | --- |
| I1 — Ontology build | A → B | `ontology/build/`: bảng ánh xạ lớp detector → mã QCVN, schema gói bằng chứng + schema đầu ra cho MLLM, fact ASP (`.lp`) | Có tag phiên bản (`onto-v0.x`); B chỉ dùng bản đã tag, không sửa tay file build |
| I2 — Dataset manifest | A → B | Mỗi dataset một thư mục chuẩn + `manifest.json` (nguồn, license, split, số ảnh/box, version, phiên bản ontology dùng khi gán) | B không sửa nhãn; lỗi nhãn báo lại cho A |
| I3 — Pre-label / candidate | B → A | Dự đoán của model (box, nhóm biển, sự kiện, zone candidate) theo format import được vào tool gán nhãn | Chỉ dùng cho train/dev; người sửa lại trước khi thành nhãn |
| I4 — Gold test | A → B | Tập gold zone D9, đóng băng | B chỉ chạy qua `eval/` để lấy số, không xem nhãn, không tune trên gold |

Khung làm việc chung: cả hai dùng repo `VERDICT`, mỗi người làm trên nhánh riêng và merge qua PR người kia review. Họp 30 phút hai lần mỗi tuần: đầu tuần chốt việc, cuối tuần demo kết quả và gắn tag phiên bản.

## A1 — Dataset (Người A)

Cần 9 dataset, nhưng chỉ own dashcam, biển phụ, episode quy định và tập gold là phải gán nhãn nhiều; phần còn lại là tải về và chuẩn hoá. Ưu tiên P0 là thứ chặn đường chính của M1; P2 làm khi còn thời gian.

| # | Dataset | Dùng cho | Nguồn | Việc cần làm | Khối lượng nhãn | Xong tuần | Ưu tiên |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D7 | Own dashcam | Nguồn chính của M1 | Nhóm tự quay | Quay 3–5 giờ theo tuyến đã khảo sát, 1080p30, **chỉ video RGB**; giữ nguyên overlay giờ/tốc độ nếu dashcam có | Không (chỉ cắt clip) | 3 | P0 |
| D1 | Biển chính | Detector | HF 82 lớp (đã dùng ở E1) + VNTS Roboflow + Kaggle VNTS | Ánh xạ lớp về mã QCVN theo ontology, gộp, loại ảnh trùng, chia split cố định | Không | 3 | P0 |
| D6 | Temporal | Nhánh sự kiện | Own dashcam (RoadBuddy chỉ tham khảo: clip 5–15 giây hiếm khi chứa trọn một zone) | Gán frame sự kiện kết thúc: đi qua nút giao (kèm loại: ngã tư lớn hay hẻm), biển hết cấm, R.420/R.421. Dùng lại tool gán nhãn, dựng lại contact sheet từ clip own dashcam | ~300 sự kiện | 4 | P0 |
| D2 | Biển phụ (box) | Detector biển phụ | Chưa có nguồn công khai: tự khai thác | Chạy detector D1 trên RoadBuddy + own dashcam + ảnh Mapillary VN, cắt vùng dưới biển chính, gán loại S.5xx | ~1.500–2.000 box | 5 | P0 |
| D3 | OCR biển phụ | OCR | Crop có chữ từ D2 (S.501, S.502, S.508, S.509) | Ghi lại nội dung chữ đúng như trên biển. Dùng làm tập đánh giá VietOCR; chỉ gán thêm để fine-tune nếu CER vượt ngưỡng | ~300 crop | 5 | P1 |
| D8 | Episode quy định | Dev, ví dụ few-shot và dữ liệu LoRA cho bước MLLM | Nhóm biển từ own dashcam | Mỗi quy định ứng viên: gói bằng chứng + đáp án đúng theo schema đầu ra, gồm sự kiện nào kết thúc zone. Không dùng tuyến đường của D9 | ~300 quy định | 7 | P0 |
| D9 | **Gold zone** | Test đóng băng của M1 | Episode từ own dashcam | Mỗi quy định: frame bắt đầu/kết thúc, lý do kết thúc (chọn từ ontology), phạm vi làn, điều kiện; 20% gán hai lần để đo độ đồng thuận | ~120 quy định | 9 | P0 |
| D4 | Đèn giao thông | Detector đèn riêng + màu đèn | BDD100K bản gốc (cần nhãn màu đèn; mirror YOLO đã dùng không có) | Tìm mirror có `trafficLightColor`, giữ độ phân giải gốc hoặc cắt tile | Không | 6 | P2 |
| D5 | Lane | Nhánh làn đường | CULane (45,7GB) + ~200 frame own dashcam để đánh giá | Tải từng file có kiểm tra thay vì một zip (bài học từ lần tải hỏng) | ~200 frame | 7 | P2 |

Quy tắc dữ liệu:

- **Không có GPS, chỉ có video RGB.** Tọa độ s ước lượng từ video (X4). Gold zone gán theo frame bắt đầu/kết thúc + lý do kết thúc; s của gold và của dự đoán tính bằng cùng một bộ ước lượng, nên sai số của s không làm lệch phép so sánh. Mốc đường (cột km), overlay trên màn hình dashcam hoặc bản đồ OpenStreetMap dùng để hiệu chỉnh s sau (P2).
- Khảo sát tuyến trước khi quay: ưu tiên đoạn có biển phụ, biển hết cấm, biển khu đông dân cư và nhiều nút giao, vì đây là nơi zone bắt đầu và kết thúc.
- **Test không bao giờ được auto-label.** Pre-label từ model (giao diện I3) chỉ dùng cho train/dev. Clip nào đã vào D9 thì không được xuất hiện trong bất kỳ tập train nào; chia split theo tuyến đường, không theo frame.
- Mỗi dataset có phiên bản theo các tầng `00_raw` → `07_test` như trong proposal, và ghi license trong `manifest.json`. RoadBuddy là CC-BY-NC: dùng nghiên cứu được, không phát hành lại.
- Dữ liệu gốc lưu ở nơi bền (Google Drive hoặc HF dataset private), không chỉ trên server GPU, vì server có thể hết hạn như lần trước.

## A2 — Ontology (Người A)

Ontology đi theo 3 phiên bản có tag, mỗi bản mở khoá một việc của Người B: **v0.1 (tuần 2)** cho bảng ánh xạ lớp detector, **v0.5 (tuần 4)** cho schema gói bằng chứng, schema đầu ra của MLLM và rule ASP, **v1.0 (tuần 8)** đóng băng trước khi gán gold zone. Sau v1.0 chỉ được sửa lỗi, không đổi ngữ nghĩa, vì mọi thay đổi sẽ làm tập gold mất giá trị.

| Bước | Tuần | Việc | Đầu ra | Xong khi |
| --- | --- | --- | --- | --- |
| O1 | 1 | Chốt phạm vi 30–50 mã: phủ hết 82 lớp detector, toàn bộ biển cấm P và hết cấm DP, R.420/R.421, biển phụ S.501–S.509. Viết schema YAML 6 tầng | `ontology/schema.yaml`, danh sách mã | B review và đồng ý schema |
| O2 | 1–3 | Trích xuất từng mã từ văn bản QCVN 41:2024: LLM soạn nháp, A kiểm từng mục với điều khoản gốc, ghi trích dẫn. B kiểm chéo riêng phần luật bắt đầu/kết thúc | `ontology/entries/*.yaml` | Mọi mục có trích dẫn; mục hai người hiểu khác đã được chốt |
| O3 | 2–3 | Viết script biên dịch YAML ra 4 sản phẩm, gồm schema gói bằng chứng cho MLLM | `ontology/build/`: `class_map.csv`, `output_schema.json`, `evidence_packet.schema.json`, `facts.lp` | Build chạy một lệnh, không sửa tay |
| O4 | 3–4 | Viết rule ASP theo **họ biển** (bắt đầu, kết thúc, ghi đè, zone bị cắt dở, biển phụ sửa trường, kiểm tra sự kiện kết thúc MLLM chọn; ontology validator cho Regulatory IR) | `asp/zone.lp`, `asp/priority.lp` | Chạy được trên fact giả |
| O5 | 3–4 | Test tình huống dạng unit test, mỗi test mã hoá một cách hiểu luật (ví dụ: biển cấm ở s=100, nút giao ở s=250 → zone [100, 250]) | `asp/tests/`, tối thiểu 40 test | Mỗi họ biển có test cho bắt đầu, từng loại kết thúc, ghi đè và zone mở |
| O6 | 4 | GitHub Actions: build ontology + chạy clingo test + kiểm tra tự động (lớp detector nào cũng có ánh xạ, sự kiện nào cũng có trường `observable`, tổ hợp biển phụ hợp lệ) | `.github/workflows/ontology.yml` | PR nào làm gãy test thì không merge được |
| O7 | 5–6 | Bảng **khả năng kiểm chứng**: với mỗi quy định, tiền đề nào camera hành trình quan sát được, tiền đề nào không (ví dụ tải trọng xe) | `docs/observability.md` | Trở thành một bảng phân tích trong báo cáo |
| O8 | 8 | Đóng băng v1.0, viết hướng dẫn gán gold zone dựa trên ontology | tag `onto-v1.0`, `docs/annotation_guide.md` | Hai người gán thử 10 episode, độ đồng thuận đạt ngưỡng đã chốt |

Cấu trúc trong repo:

```text
ontology/
  schema.yaml          # 6 tầng: danh mục, ngữ nghĩa, biển phụ, phạm vi hiệu lực, sự kiện, ưu tiên
  entries/P.127.yaml   # mỗi mã một file, có trường source (điều khoản)
  build/               # sinh tự động, không sửa tay
asp/
  zone.lp  priority.lp  verdict.lp
  tests/
```

Chỗ dễ sai nhất là luật kết thúc zone của từng họ biển: không họ nào được viết theo trí nhớ, mọi mục phải có trích dẫn điều khoản trước khi merge.

## B1 — Pipeline và hạ tầng (Người B)

Pipeline chia thành các stage độc lập, mỗi stage đọc và ghi file theo format cố định trong thư mục của từng clip. Nhờ đó stage đắt (detector, MLLM) chỉ chạy một lần, các ablation phía sau dùng lại kết quả đã lưu.

```mermaid
flowchart LR
    V["clip RGB"] --> D["detect + track<br/>tracks.jsonl"]
    D --> G["nhóm biển<br/>sign_groups.jsonl"]
    G --> O["VietOCR + grammar<br/>ocr.jsonl"]
    V --> S["tọa độ s ước lượng<br/>ego_s.csv"]
    V --> E["sự kiện ứng viên<br/>events.jsonl"]
    O --> P["gói bằng chứng<br/>packets.jsonl"]
    S --> P
    E --> P
    P --> M["MLLM<br/>fact + sự kiện kết thúc"]
    M --> Z["ASP kiểm chứng<br/>zones.json + trace"]
```

Bộ dựng gói ghép output các stage thành một gói bằng chứng cho mỗi quy định ứng viên, theo `evidence_packet.schema.json` của ontology. MLLM trả fact và sự kiện kết thúc; clingo ghép với `ontology/build/facts.lp` để kiểm chứng, tính zone và verdict. Mỗi fact mang confidence và con trỏ bằng chứng (frame, crop, dòng OCR) để trace truy ngược được về ảnh.

| Việc | Tuần | Chi tiết |
| --- | --- | --- |
| Cấu trúc code | 1 | `pipeline/stages/*.py`, mỗi stage một lệnh CLI; `pipeline/run.py` chạy cả chuỗi. Format I/O viết thành dataclass + JSON schema, có test |
| Cache theo stage | 1–2 | Khoá cache = hash(phiên bản stage + config + input). Đổi MLLM prompt thì chỉ chạy lại từ stage MLLM |
| Pipeline chạy rỗng | 2 | End-to-end trên 3 clip với stage giả (stub) + ASP thật từ ontology v0.1. Mục tiêu: mọi giao diện khớp trước khi có model thật |
| Chống sập server | 1–2 | Mọi state trong ổ persistent; `bootstrap_pod.sh` cập nhật cho server mới; **wrapper tự resume**: vòng lặp khởi động lại job từ checkpoint cuối khi process chết; checkpoint mỗi epoch |
| Đồng bộ kết quả ra ngoài | 1–2 | Cron mỗi ngày đẩy checkpoint best + `results/` lên nơi bền (HF Hub private hoặc Drive qua rclone). Lần trước mất checkpoint E2 epoch 37 vì chỉ nằm trên server |
| Môi trường | 1 | Giữ `configs/torch_constraints.txt` (numpy<2, opencv-headless<5), ghi `requirements.lock`; cài gói luôn kèm `-c` |
| Theo dõi thí nghiệm | 2 | Mỗi run ghi `results/<exp>/<run>/{config.yaml, commit.txt, metrics.json}`; bảng tổng hợp sinh tự động từ các `metrics.json`; eval dùng chung một bộ script (mở rộng `compute_metrics.py` đã có) |
| Eval trên gold | 9 | `eval/` đọc gold D9 và chỉ in ra số; B không mở file nhãn gold |

## B2 — Model và thí nghiệm (Người B)

Không phát minh model mới ở tầng perception: dùng model đã thắng ở E1 và các model có sẵn, dồn GPU cho những chỗ tạo ra kết quả M1. Thí nghiệm mới đặt tên X1–X6 để không trùng với tên E1–E4 trong roadmap cũ.

| Thí nghiệm | Thành phần | Model khởi đầu | Dữ liệu | Metric | GPU ước tính | Tuần |
| --- | --- | --- | --- | --- | --- | --- |
| X1 | Detector biển chính + biển phụ (lớp theo mã QCVN, gồm nhóm `S.5xx`) | YOLO26-M (thắng E1: mAP50:95 0,865, 36 ms) | D1, D2 | mAP50:95, recall biển nhỏ, mAP trên own dashcam | ~6 giờ | 3–5 |
| X2 | OCR biển phụ: bbox → crop nét nhất trong track → tách dòng (chiếu histogram) → VietOCR → grammar chuẩn hoá | VietOCR pretrained; chỉ fine-tune nếu CER vượt ngưỡng | D3 | CER, tỉ lệ chuẩn hoá đúng giá trị (giờ, mét, loại xe) | < 1 giờ | 5 |
| **X3** | **Bước cốt lõi: gói bằng chứng → MLLM → ASP**, ablation đầu vào I0–I4 | MLLM open-weight 3–8B, zero/few-shot, đầu ra ràng buộc theo schema; LoRA trên episode train nếu còn thời gian | D8 (dev), D9 (test) | F1 rút quy định (cách đo của MapDR), độ chính xác sự kiện kết thúc, ECE, risk–coverage | ~2 giờ/biến thể; LoRA ~6 giờ | 5–10 |
| X4 | Tọa độ s và vị trí biển trên s | Ước lượng từ video: visual odometry + Depth Anything 3 cho khoảng cách biển | D7 | Độ trôi của s trên vài đoạn đo được khoảng cách trên bản đồ | ~1 giờ | 4–5 |
| X5 | Sự kiện ứng viên cho timeline (nút giao; biển hết cấm lấy từ X1) | TemporalMaxer hoặc ActionFormer trên feature frame đã cache | D6, D7 | Recall sự kiện (ưu tiên không bỏ sót), sai số vị trí (m) | ~2 giờ | 5–7 |
| X6 | Zone end-to-end + ablation A, C, G, E | Toàn pipeline với biến thể tốt nhất của X3 | D9 (gold) | ZoneIoU (lõi và dải bất định), StartMAE, EndMAE, Acc@10m, risk–coverage | < 1 giờ | 9–11 |

Ablation chạy trong X6, tất cả dùng lại output đã cache của X1–X5 nên gần như không tốn GPU:

- **Z0 / Z1:** zone = các frame thấy biển; zone = từ biển tới nút giao kế tiếp (heuristic).
- **A:** zone theo frame so với zone theo tọa độ s.
- **C:** MLLM phán thẳng verdict so với fact + ASP.
- **G:** MLLM chọn sự kiện kết thúc mà không có ASP kiểm chứng so với có ASP kiểm chứng.
- **E:** luôn quyết định so với có abstain.

Nguyên tắc tiết kiệm compute:

- Chạy detector, OCR, X4, X5 một lần cho mỗi clip rồi cache gói bằng chứng. Năm biến thể I0–I4 của X3 chỉ khác nhau ở phần gói đưa vào MLLM, nên không phải chạy lại perception.
- MLLM gọi một lần cho mỗi quy định ứng viên, không gọi theo frame. X5 train trên feature đã cache nên mỗi lần train chỉ vài phút.
- OCR dùng VietOCR pretrained, nhẹ, chạy được cả trên CPU; tracker dùng loại có sẵn trong ultralytics, không train.
- Batch và imgsz chọn theo VRAM đã đo (YOLO26-M: batch 16 ở 640 dùng ~17GB; batch 6 ở 960 dùng ~15GB); early stop patience 7.

Làm nếu còn thời gian (P2): detector đèn giao thông riêng ở độ phân giải gốc hoặc chia tile + phân loại màu đèn; UFLDv2 trên CULane để lấy phạm vi làn; đặt quỹ đạo lên OpenStreetMap: vẽ lại tuyến đã quay trên bản đồ, khớp nút giao phát hiện được (X5) với nút giao trên OSM để lấy s theo mét và loại đường; thêm mốc đường (cột km) hoặc overlay tốc độ trên màn hình dashcam làm điểm neo.

## Lịch theo tuần

Tuần 1 bắt đầu thứ Hai 28/09/2026. Tuần 1–2 hai người dựng khung; tuần 3–8 chạy song song; tuần 9–12 ghép và đánh giá trên gold.

| Tuần | Từ ngày | Người A (dataset + ontology) | Người B (pipeline + model) |
| --- | --- | --- | --- |
| 1 | 28/09 | O1: chốt phạm vi mã + schema YAML. Khảo sát tuyến, quay thử 1 giờ D7. Tải các nguồn D1 | Xin server GPU. Cấu trúc code, môi trường, wrapper tự resume, cron đồng bộ kết quả |
| 2 | 05/10 | O2: trích xuất từng mã từ QCVN. **Tag ontology v0.1** (class map). Quay tiếp D7 | Pipeline chạy rỗng end-to-end trên 3 clip; cache theo stage; theo dõi thí nghiệm. Chọn MLLM, thử đầu ra ràng buộc JSON |
| 3 | 12/10 | Xong D1 (ánh xạ QCVN) và D7 (3–5 giờ). O3: script biên dịch, gồm schema gói bằng chứng. Bắt đầu gán D6 | X1: train detector theo mã QCVN. Chạy detector trên RoadBuddy + D7 để tạo pre-label cho D2 (I3) |
| 4 | 19/10 | Xong D6. Gán D2. O4 + O5: rule ASP + test. **Tag v0.5** | X4: ước lượng tọa độ s từ video + khoảng cách biển. Cache feature frame. Bộ dựng gói bằng chứng |
| 5 | 26/10 | Xong D2 và D3 (~300 crop). O6: CI. Bắt đầu gán D8 | X1 thêm lớp biển phụ. X2: VietOCR + grammar. Bắt đầu X5. X3: chạy thử I0–I2 trên vài episode |
| 6 | 02/11 | O7: bảng khả năng kiểm chứng. Gán D8 | X5 tiếp. X3: prompt, few-shot, ràng buộc đầu ra trên dev |
| 7 | 09/11 | Xong D8 (~300 quy định) | Xong X5. **X3: chạy đủ I0–I4 trên D8**, hiệu chỉnh confidence, chọn ngưỡng abstain |
| 8 | 16/11 | O8: **đóng băng v1.0**, hướng dẫn gán, gán thử 10 episode để đo đồng thuận | X3: LoRA trên episode train nếu I4 zero-shot chưa đạt. X6: ghép toàn pipeline trên clip dev; baseline Z0/Z1 |
| 9 | 23/11 | Gán xong và **đóng băng D9** (~120 quy định) | Sửa lỗi pipeline trên dev; bắt đầu P2 nếu đúng tiến độ |
| 10 | 30/11 | Phân tích lỗi theo từng họ biển và từng thành phần gói bằng chứng; D4/D5 nếu còn thời gian | X3 + X6 trên gold: I0–I4 và ablation A, C, G, E |
| 11 | 07/12 | Viết chương dataset + ontology + bảng khả năng kiểm chứng | Viết chương phương pháp (gói bằng chứng, so với MapDR) + kết quả |
| 12 | 14/12 | Dự phòng, demo, nộp | Dự phòng, demo, nộp |

Gold zone D9 được gán từ đầu bởi người, theo hướng dẫn, đánh dấu theo frame, không dựa trên zone candidate của model. Zone candidate chỉ dùng để tăng tốc gán cho các episode train/dev.

## Mốc đồng bộ và tiêu chí hoàn thành

Có 5 mốc đồng bộ, mỗi mốc là buổi demo cuối tuần. Chưa đạt tiêu chí thì không sang pha sau mà xem lại phạm vi ngay trong buổi đó.

| Mốc | Tuần | Tiêu chí xong |
| --- | --- | --- |
| M0 — Khung chạy được | 2 | Pipeline chạy rỗng end-to-end trên 3 clip ra `zones.json` + trace; ontology v0.1 build được; server có wrapper tự resume và cron đồng bộ |
| M1 — Perception nền | 4 | X1 trên lớp QCVN không thấp hơn E1 (mAP50:95 ≥ 0,85 trên test công khai) và có số đo trên own dashcam; ontology v0.5 qua đủ ≥ 40 test ASP; D7 và D6 đủ dữ liệu |
| M2 — Bước MLLM trên dev | 7 | X3 có bảng I0–I4 trên D8 (F1 rút quy định, độ chính xác sự kiện kết thúc, risk–coverage) và I4 tốt hơn I2; X5 có recall và sai số vị trí sự kiện; X2 có CER |
| M3 — Đóng băng | 9 | Ontology v1.0 và D9 đã tag; độ đồng thuận giữa hai người gán đạt ngưỡng chốt ở tuần 8; pipeline chạy hết toàn bộ clip dev không lỗi |
| M4 — Kết quả | 10 | Bảng kết quả X3 + X6 trên gold + đủ ablation A, C, G, E, sinh tự động từ `metrics.json` |

Các ngưỡng cần chốt trong tuần 1:

- [ ] Ngưỡng đồng thuận gán gold zone (đề xuất: ZoneIoU giữa hai người ≥ 0,8 và cùng lý do kết thúc ≥ 90%).
- [ ] Mức risk mục tiêu cho bước MLLM và verdict để chọn ngưỡng abstain (đề xuất: tỉ lệ sai ≤ 5% trên các quyết định được đưa ra).
- [ ] Hạn nộp thật của môn để co giãn lịch.

## Rủi ro và dự phòng

Rủi ro lớn nhất là compute và own dashcam, vì cả hai đều chặn đường chính; mọi việc khác đều có cách thu hẹp phạm vi.

| Rủi ro | Dấu hiệu sớm | Dự phòng |
| --- | --- | --- |
| Không có server GPU hoặc server không ổn định (như lần trước: 11 lần reset rồi hết hạn) | Tuần 2 vẫn chưa có GPU | Phần A và ASP chạy local, không cần GPU. Thuê GPU theo giờ cho X1 và X3 (tổng khoảng 15–25 giờ GPU). Wrapper tự resume + đồng bộ mỗi ngày để không mất kết quả |
| Own dashcam thiếu tình huống (ít biển phụ, ít biển hết cấm) | Sau tuần 2 đếm được < 30 nhóm biển có biển phụ | Khảo sát lại tuyến bằng Mapillary/Street View rồi quay bù; dùng thêm clip RoadBuddy cho train/dev (không cho gold) |
| Ước lượng s từ video sai số lớn (không có GPS) | s trôi rõ trên các đoạn đo được bằng bản đồ | Báo cáo ZoneIoU song song theo frame và theo s; hiệu chỉnh bằng mốc đường, overlay dashcam hoặc OpenStreetMap (P2); ghi rõ đây là giới hạn |
| Luật kết thúc zone trong QCVN mơ hồ hoặc hai người hiểu khác | Mục ontology bị tranh cãi quá 1 buổi | Ghi cách hiểu đã chọn + lý do vào `docs/`; loại họ biển đó khỏi gold v1.0 thay vì đoán |
| I4 không hơn I2 (timeline trục s không giúp MLLM), hoặc MLLM chọn sai sự kiện kết thúc | Bảng I0–I4 tuần 7 | Đổi cách biểu diễn timeline (khoảng cách tương đối thay vì s tuyệt đối, gửi crop của từng sự kiện); LoRA trên D8; nếu vẫn không hơn thì đây là kết quả âm, báo cáo đúng như vậy và dựa vào ASP để chọn điểm kết thúc |
| Gói bằng chứng quá dài so với context của MLLM | Episode có nhiều sự kiện hoặc nhiều crop | Chỉ giữ các sự kiện trong `ends_at` của họ biển và tối đa k sự kiện gần nhất; mỗi nhóm biển một crop |
| Gán nhãn tốn hơn dự kiến (D2, D8, D9) | Tuần 5 D2 chưa được một nửa | B nhận gán một phần D2 (không đụng gold); giảm D9 xuống ~80 quy định nhưng giữ đủ mọi họ biển |
| Nhánh P2 (đèn giao thông, lane) chiếm thời gian của đường chính | P2 bắt đầu trước M3 | Chỉ mở P2 sau khi đạt M3; nếu không kịp thì ghi vào phần hướng phát triển |
