# Nhật ký thí nghiệm và quyết định

Ghi lại những gì nhóm đã chạy, kết quả, các quyết định đã chốt và bài học hạ tầng, theo thứ tự thời gian. Số liệu chi tiết và lệnh chạy nằm trong README của từng thí nghiệm dưới `traffic-sign-dath-backup/results/`.

## Dòng thời gian quyết định

| Ngày | Quyết định / sự kiện | Lý do |
| --- | --- | --- |
| 13/09/2026 | Bắt đầu E1 trên server MIG H100 (slice 2g.20gb, 20GB VRAM) | Chọn detector biển báo cho M1 |
| 13–14/09 | Dừng D-FINE-M ở epoch 4 và loại khỏi so sánh | Train quá chậm ở batch 8 (batch duy nhất ổn định trên slice MIG) |
| 14/09 | Công bố báo cáo E1; chọn **YOLO26-M** | Tốt nhất ở mAP50:95, F1, recall biển nhỏ và nhanh hơn ~4 lần |
| 14/09 | Chạy E2: gộp biển báo + đèn giao thông vào một YOLO26-M | Kiểm tra có gộp được thành một model không |
| 14/09 | Chẩn đoán recall đèn thấp: do đèn trong ảnh BDD100K bị thu nhỏ còn ~8–10px khi train ở 640 | Đo kích thước box, thử eval ở imgsz cao hơn |
| 14–15/09 | Train lại E2 ở imgsz 960; server reset 11 lần, rồi mất kết nối và **hết hạn** | Hạ tầng |
| 15/09 | **Kết luận E2: tách module đèn giao thông riêng** | Model gộp chỉ đạt recall đèn 0,31; bản 960 không kịp hội tụ |
| 15/09 | Dừng tải CULane | Tải 45,7GB liên tục bị đứt do server |
| 23/09 | Tạo repo GitHub private `VERDICT`; checkpoint best đưa lên Release `checkpoints-v1` | Chia sẻ với nhóm; weight quá nặng cho git |
| 25/09 | Cập nhật literature review: thêm PAMR, DriveLM, TOKEN, Semantic-Drive… | Xác định lại novelty |
| 25/09 | Thiết kế biển phụ + OCR + đưa bằng chứng vào MLLM; zone tính bằng luật, không để MLLM tự sinh | MLLM hay trả lời thiếu căn cứ; zone phải kiểm chứng được |
| 25/09 | Lập kế hoạch M1 12 tuần, chia việc 2 người | — |
| 25/09 | OCR đơn giản hoá: bbox → crop → VietOCR → grammar | Biển phụ ít chữ, font chuẩn; model nhỏ là đủ |
| 25/09 | **Bỏ GPS**: chỉ có video RGB; s ước lượng từ video, gold gán theo frame | Nhóm không có log GPS/tốc độ |
| 26/09 | **Chốt kiến trúc M1**: E0 (không encoder học được), Regulatory IR, ontology validator, ASP | 300 episode / 120 gold không đủ để train encoder; 12 tuần, 2 người |
| 26/09 | D6 đổi từ "gán frame thấy rõ biển nhất" sang "gán sự kiện kết thúc zone" | Frame rõ nhất đã chọn tự động được từ track; thứ còn thiếu nhãn là sự kiện kết thúc |
| 26/09 | Chuyển sang server RTX 3090 (24GB); lập roadmap cho Người B | — |
| 27/09 | Dựng skeleton repo (package `verdict`, ontology, ASP, experiments, codegraph) | Hai người làm song song trên cùng giao diện dữ liệu |
| 27/09 | Chạy thử pipeline thật trên 4 clip RoadBuddy bản HF (16 frame, CPU, checkpoint E1): **frame 2592×1944 cần `imgsz` 1920** (3 box ở 640 → 11 box ở 1920, conf 0.25) | Biển bị thu quá nhỏ ở 640, cùng bài học với đèn ở E2 |
| 27/09 | Thêm `relink` sau ByteTrack; ngưỡng sáng tương đối cho ứng viên biển phụ | Frame bản HF cách ~1,5 s nên tracker tách một biển thành nhiều track; biển phụ ban đêm chỉ xám (V ~150–190) |

## E1 — So sánh detector biển báo

**Dữ liệu**: [star092304/Traffic-sign-detection-VietNam](https://huggingface.co/datasets/star092304/Traffic-sign-detection-VietNam) (HuggingFace, CC-BY-4.0): 82 lớp biển Việt Nam, 8.125 ảnh train / 1.016 val / 1.016 test, 640×640, ~15.600–18.300 box.

**Cách đo công bằng**: cả 4 model được đo bằng cùng một script (`scripts/compute_metrics.py`): mAP bằng pycocotools; precision/recall/F1 tại ngưỡng cho F1 cao nhất; recall biển nhỏ; latency đo ở batch 1, bỏ 3 lần chạy đầu để khởi động GPU.

**Kết quả trên tập test:**

| Model | mAP50 | mAP50:95 | Precision | Recall | F1 | Recall biển nhỏ | Latency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **YOLO26-M** | 0,987 | **0,865** | 0,976 | 0,978 | **0,977** | **0,815** | **36 ms** |
| RF-DETR-M | 0,987 | 0,839 | 0,972 | 0,972 | 0,972 | 0,760 | 140 ms |
| RT-DETRv4-M | 0,964 | 0,800 | 0,915 | 0,919 | 0,917 | 0,753 | 135 ms |
| D-FINE-M | — | — | — | — | — | — | — |

D-FINE-M dừng ở epoch 4, chưa hội tụ nên không đưa vào bảng.

**Lỗi đã phải sửa trong quá trình chạy** (chi tiết: `results/E1_detector_bakeoff/README.md`):

1. Bản torch của NVIDIA (`2.4.0a0+…nv24.07`) bị các thư viện đọc nhầm là cũ hơn 2.4 → viết `scripts/patched_run.py` để vá.
2. Ba lỗi upstream của RT-DETRv4: gọi hàm phân tán khi chỉ có 1 GPU, dispatch teacher model, `pos_embed` sai thiết bị. Ngoài ra phải viết adapter nạp teacher DINOv3 từ HuggingFace thay cho checkpoint cần đăng ký.
3. **Lệch id lớp COCO** (1-based vs 0-based) khiến D-FINE/RT-DETRv4 học sai nhãn. Đây là lỗi ảnh hưởng tới tính đúng của kết quả, đã sửa bằng cách sinh lại annotation.
4. Batch size tính theo cấu hình nhiều GPU gây crash bộ nhớ trên slice MIG → giảm còn batch 8.
5. RF-DETR: thiếu `safe_globals` và `trust_checkpoint` → vá.
6. Thêm thanh tiến độ tqdm cho D-FINE/RT-DETRv4 để theo dõi trong tmux.

**Báo cáo trực quan**: https://claude.ai/code/artifact/61e431c7-b29b-4802-8110-19f6f9544160 (bảng metric, biểu đồ, đường train/val, ảnh so sánh box).

## E2 — Gộp biển báo + đèn giao thông

**Câu hỏi**: một detector có làm tốt cả biển báo lẫn đèn giao thông để khỏi cần module riêng không?

**Dữ liệu** (`scripts/build_merged_sign_tl_dataset.py`): 82 lớp biển VN + lớp 82 = đèn giao thông lấy từ BDD100K (mirror Kaggle `a7madmostafa/bdd100k-yolo`). BDD100K lấy mẫu 6.000 ảnh train / 800 val (85% có đèn). Tổng: 14.125 ảnh train (24.190 box đèn), 1.816 ảnh val (3.199 box đèn).

**Run imgsz 640 (hoàn thành)**: early stop ở epoch 73 (tốt nhất epoch 66), 5,23 giờ.

| | Precision | Recall | mAP50 | mAP50:95 |
| --- | --- | --- | --- | --- |
| Tất cả lớp | 0,956 | 0,967 | 0,982 | 0,857 |
| **Đèn giao thông** | 0,910 | **0,309** | 0,652 | 0,243 |

**Chẩn đoán** (`scripts/diag_traffic_light.py`): ảnh biển VN vốn đã 640×640, nhưng ảnh BDD100K là 1280×720 và bị thu nhỏ khoảng 2 lần khi train ở 640. Đèn vốn nhỏ (cạnh trung bình ~19,5px so với ~61px của biển) nên còn khoảng 8–10px khi vào model.

Kiểm chứng: chỉ eval lại checkpoint 640 ở độ phân giải cao hơn, không train lại.

| imgsz lúc eval | mAP50:95 tổng | Recall đèn | mAP50 đèn |
| --- | --- | --- | --- |
| 640 | 0,855 | 0,309 | 0,652 |
| 960 | 0,843 | 0,418 | 0,675 |
| 1280 | 0,782 | 0,360 | 0,634 |

**Run imgsz 960 (không hoàn thành)**: server reset 11 lần rồi hết hạn. Checkpoint đã kéo về dừng ở epoch 29 (mAP50:95 0,809); log cho thấy đã tới epoch 37 (~0,823) nhưng không kịp lấy file weight.

**Kết luận**: **tách module.** Detector biển báo giữ nguyên từ E1. Đèn giao thông sẽ là model riêng, train ở độ phân giải gốc hoặc chia tile, sau đó phân loại màu đèn trên crop. Chi tiết: `results/E2_merged_sign_tl/README.md`.

## Checkpoint đã lưu

Release [`checkpoints-v1`](https://github.com/Pigeon102/VERDICT/releases/tag/checkpoints-v1):

| File | Model |
| --- | --- |
| `e1_yolo26m_best.pt` | E1 YOLO26-M — **detector dùng cho M1** |
| `e1_rfdetr_m_best_total.pth` | E1 RF-DETR-M |
| `e1_rtdetrv4_m_best_stg1.pth` | E1 RT-DETRv4-M |
| `e1_dfine_m_best_stg1_unconverged.pth` | E1 D-FINE-M (chưa hội tụ) |
| `e2_yolo26m_imgsz640_best.pt` | E2 model gộp, imgsz 640 |
| `e2_yolo26m_imgsz960_epoch29_best.pt` | E2 model gộp, imgsz 960, dừng ở epoch 29 |

## Bài học hạ tầng

| Chuyện đã xảy ra | Bài học |
| --- | --- |
| Server MIG reset container 11 lần trong ~1 ngày; mất tmux, credential Kaggle, cấu hình ultralytics (đổi cả đường lưu checkpoint) | Chỉ tin ổ persistent; viết script khôi phục (`scripts/bootstrap_pod.sh`); job phải tự resume từ checkpoint |
| Server hết hạn khi đang train, mất checkpoint epoch 37 | Đồng bộ checkpoint và kết quả ra nơi bền (Drive/HF) mỗi ngày |
| Cài opencv cho UFLDv2 kéo numpy lên 2.x, làm hỏng `torch.from_numpy()` của bản torch NVIDIA | Luôn cài kèm `-c configs/torch_constraints.txt`; tách môi trường cho vLLM |
| Tải CULane 45,7GB dạng một file zip, đứt ở 57–90% nhiều lần | Tải theo từng file có kiểm tra, hoặc tải trên máy ổn định rồi chép lên |
| Weight quá nặng cho git (tổng ~5GB) | Git chỉ chứa code và kết quả; checkpoint best để ở GitHub Release |

## Lọc RoadBuddy theo scope ontology (27/09/2026)

**Câu hỏi**: trong RoadBuddy (train + public_test), clip nào thực sự có biển nằm trong scope ontology hiện tại (9 mã: P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a — xem [05_thiet_ke_ontology.md](05_thiet_ke_ontology.md))? Mục đích: ưu tiên clip nào để xem/gán nhãn D6/D8 trước, đỡ phải lướt cả 731 clip bằng mắt.

**Cách làm** (`scripts/scope_filter_roadbuddy.py`): chạy `e1_yolo26m_best.pt` @ 4fps trên toàn bộ 731 clip (549 train + 182 public_test, ~5–10s/clip, 30fps gốc), giữ detection có `conf ≥ 0.35` và lớp khớp `ontology/build/class_map.csv`. Không train gì thêm — dùng thẳng checkpoint E1.

**Kết quả**: 377/731 clip (285 train, 92 public_test) có ít nhất 1 biển trong scope. 803/1490 câu hỏi train và 211/405 câu hỏi public_test tham chiếu tới clip đó.

| Mã | Số clip match |
| --- | --- |
| P.130 (Cấm dừng & đỗ) | 245 |
| P.127 (Tốc độ tối đa) | 152 |
| P.131a (Cấm đỗ) | 118 |
| P.102 (Cấm ngược chiều) | 75 |
| DP.134 (Hết HCTĐ, chỉ nhận diện mốc 50km/h) | 5 |
| DP.135, P.125 | 0 — không xuất hiện clip nào; cần xem tay vài clip để phân biệt "model miss" với "domain này thật sự hiếm gặp cấm-vượt/hết-cấm-toàn-bộ" |
| P.101, DP.133 | không chạy được — checkpoint 82 lớp hiện tại không có class riêng cho 2 mã này |

**Tác dụng phụ có ích**: chạy thật lộ ra `detector_classes` của P.127/DP.135 trong `ontology/entries/` trước đó là placeholder/thiếu — đã sửa lại theo đúng 82 tên lớp thật của checkpoint, và thêm 7 mục còn thiếu trong scope (P.101, P.102, P.125, DP.133, DP.134, P.130, P.131a). `source`/`verified` vẫn để `TODO`/`false` — đối chiếu QCVN 41:2024 thật vẫn chưa làm.

**Output**: `results/scope_filter_roadbuddy/` (gitignored — `scope_video_manifest.json` 1 dòng/clip, `scope_detections.json` chi tiết frame/bbox/conf). Không commit tập QA đã lọc (câu hỏi/đáp án copy từ train.json/public_test.json) vì RoadBuddy là CC-BY-NC-4.0, cấm phát hành lại — xem [03_du_lieu.md](03_du_lieu.md).

## Tổng hợp dataset để bắt đầu gán nhãn (25/10/2026)

Scope ontology đã mở rộng rất nhiều kể từ lần lọc 27/09 (xem [08_ghi_chu_cho_nguoi_A.md](08_ghi_chu_cho_nguoi_A.md)): từ 9 mã / 19 lớp detector lên **37 mục ontology, 39/82 lớp detector có mã**. Chạy lại toàn bộ quy trình với class map mới để có dataset đúng scope hiện tại cho việc gán nhãn.

1. `make onto-build` — build lại `ontology/build/class_map.csv` (39 lớp, trước đó 19).
2. `python scripts/scope_filter_roadbuddy.py --data-root <RoadBuddy> --fps 4` — chạy lại `e1_yolo26m_best.pt` trên 731 clip với class map mới.
3. `python scripts/prepare_roadbuddy.py --videos-root <RoadBuddy> --scope-manifest results/scope_filter_roadbuddy/scope_video_manifest.json --copy` — vật chất hoá các clip trong scope vào `data/01_videos/`.

**Kết quả lọc mới**: **440/731 clip** có ít nhất 1 biển trong scope (330 train, 110 public_test) — tăng từ 377 vì class map rộng hơn (9→17 mã có hit thật).

| Mã | Số clip match | Mã | Số clip match |
| --- | --- | --- | --- |
| P.130 (Cấm dừng & đỗ) | 245 | P.103a (Cấm ô tô) | 44 |
| P.127 (Tốc độ tối đa) | 152 | P.124a (Cấm quay đầu) | 40 |
| P.131a (Cấm đỗ) | 118 | P.117 (Hạn chế chiều cao) | 35 |
| P.106a (Cấm xe tải) | 80 | P.107 (Cấm ô tô khách & tải) | 26 |
| P.102 (Cấm ngược chiều) | 75 | P.124d (Cấm quay đầu+rẽ phải) | 15 |
| P.123a (Cấm rẽ trái) | 63 | P.123b (Cấm rẽ phải) | 9 |
| DP.134 (Hết HCTĐ, chỉ mốc 50km/h) | 5 | P.104 (Cấm mô tô) | 3 |
| P.137 (Cấm rẽ trái và phải) | 2 | P.103c (Cấm ô tô rẽ trái) | 1 |
| P.124c (Cấm quay đầu+rẽ trái) | 1 | | |

Vẫn **0 clip** cho DP.135, P.125, DP.133 và các mã nhóm "quay đầu/rẽ" còn lại — chưa phân biệt được model miss hay domain thật sự hiếm.

**Sửa cùng ngày — class map dùng sai phạm vi.** 39 lớp detector trong `ontology/build/class_map.csv` phủ **toàn bộ** ontology (37 mục), kể cả Nhóm C (`extent.kind: at_junction`: P.123a/b, P.124a-e, P.137, P.139 — biển "điểm", đã quyết định *out of scope, cần model khác* ở slide 1b) và các biển cấm-đi-vào-đường mới thêm (P.103a, P.104, P.106a, P.107, P.117). Lọc bằng class map đầy đủ này vô tình kéo scope annotate từ 9 mã lên 17 mã. Đã lọc lại **đúng 9 mã đã thống nhất** (Nhóm A + B: P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a) từ chính kết quả detection đã có (không chạy lại detector) và dựng lại `data/01_videos/`.

**Kết quả cuối (9 mã)**: **377/731 clip** (285 train, 92 public_test) — đúng bằng số của lần lọc 27/09, vì detector và ngưỡng conf không đổi, chỉ tập mã tính là "trong scope" được thu hẹp lại đúng.

| Mã | Số clip match |
| --- | --- |
| P.130 (Cấm dừng & đỗ) | 245 |
| P.127 (Tốc độ tối đa) | 152 |
| P.131a (Cấm đỗ) | 118 |
| P.102 (Cấm ngược chiều) | 75 |
| DP.134 (Hết HCTĐ, chỉ mốc 50km/h) | 5 |
| DP.135, P.125, DP.133 | 0 — vẫn chưa rõ model miss hay domain thật sự hiếm |
| P.101 | không chạy được — checkpoint không có lớp riêng |

Muốn mở rộng lại lên 17 mã (bỏ quyết định "Nhóm C out of scope") thì chạy lại `prepare_roadbuddy.py` với `ontology/build/class_map.csv` đầy đủ — không cần chạy lại detector, chỉ cần lọc lại từ `results/scope_filter_roadbuddy/` trước khi nó bị ghi đè.

**Dataset đã dựng**: `data/01_videos/` — 377 thư mục clip (`rbv_train_<video>/video.mp4` ×285, `rbv_test_<video>/video.mp4` ×92, copy chứ không symlink vì Windows), mỗi thư mục kèm `meta.json` (clip_id, split, matched_codes, scope_best_conf — không chứa câu hỏi/đáp án). Index đầy đủ ở `data/01_videos/roadbuddy_videos_{train,test}_index.csv`. Toàn bộ 6,5 GB, nằm ngoài git (`/data/*` bị ignore) — đây chính là tập để mở trong [`tools/annotator/verdict_annotator.html`](../tools/annotator/README.md) và bắt đầu gán D8/D9.

## Công cụ đã dựng

| Công cụ | Trạng thái |
| --- | --- |
| Tool gán nhãn RoadBuddy: https://claude.ai/code/artifact/1c3f4a29-ff27-4059-8933-759eed186b7c | 150 contact sheet RoadBuddy, chưa có nhãn. Sẽ dựng lại cho own dashcam để gán D6 (sự kiện kết thúc) |
| Verdict Zone Annotator: https://claude.ai/artifact/7YygN2vfL7Pwb4UVQ1QjKW | Đánh regulatory zone (s_start/s_end), temporal localization (mốc thời gian active trong video, mark trực tiếp trên player), lane boundary (polyline điểm, không phải bbox), liên kết QA train.json/public_test.json theo tên file + support_frames. Auto-save draft vào localStorage, export JSON/ASP facts. Chưa dùng để gán nhãn thật |
| UFLDv2 (lane) | Code và custom CUDA op đã build được trên server cũ; phải build lại trên server mới. Dataset CULane chưa tải xong |
