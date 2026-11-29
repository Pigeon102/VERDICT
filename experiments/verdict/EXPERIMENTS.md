# Danh mục thí nghiệm VERDICT (đầy đủ, cập nhật 30/11)

Mỗi thí nghiệm ghi: **mục đích** (kiểm tra điều gì), **thiết lập**, **lệnh chạy**, **run** (thư mục trong `results/verdict/`, bản gọn trong `experiments/verdict/runs/`), **kết quả** và **trạng thái**.

**Trạng thái:**

- **paper**: dùng trong bảng chính / claim.
- **phụ**: kiểm tra độ tin cậy, phụ lục.
- **bỏ**: đã thay bằng bản khác hoặc thất bại; ghi để không chạy lại.

**Quy ước:**

- Số là test (19 clip, 55 vùng), sau 2 thay đổi ngày 30/11 (áp nhãn duyệt vòng 4; sửa lỗi chấm `drop_ignored`).
- "Zone IoU" = Zone IoU đầu–cuối (metric cuối, METRICS.md).
- CI = paired clip bootstrap.
- Định nghĩa metric: `METRICS.md`; số đầy đủ: `RESULTS_TABLES.md`; tổng hợp claim: `RESULTS.md`.

**Môi trường:**

- Server 2 × RTX 5090, env conda `verdict` (vLLM 0.34, torch 2.14), thư mục `~/projects/verdict`; hàng đợi `~/projects/verdict_x/queue_gpu{0,1}.txt`, mỗi GPU một job.
- Lệnh chạy từ gốc repo. Biến môi trường do `gpuq.sh` đặt: `HF_HOME=~/models/hf`, `CUDA_VISIBLE_DEVICES`, `VLLM_USE_FLASHINFER_SAMPLER=0`.
- Qwen3.8-27B NVFP4 cần thêm `VLLM_FLASHINFER_AUTOTUNE_SKIP_OPS=fp4_gemm`.

---

## 0. Chấm điểm và tổng hợp (chạy sau mỗi run; không cần GPU)

| Bước | Lệnh | Ghi chú |
| --- | --- | --- |
| Ngưỡng nút giao không dùng nhãn | `python experiments/verdict/select_thr.py --run x --mode prior --dir_any results/verdict/<run>` (ứng viên đều: thêm `--rate 0.1318`) | Bắt buộc cho mọi run có `raw_junction.jsonl`; tỉ lệ nền của train 0,22 |
| Chấm một run | `python experiments/verdict/score.py --run <run> --split test` | Ghi `metrics_test.json` |
| AUROC nút giao | `python experiments/verdict/junction_check.py --run <run> --split test` | |
| Mọi bảng | `python experiments/verdict/make_tables.py` → `RESULTS_TABLES.md`, `results.json` | T1–T12 |
| Ablation perception | `python experiments/verdict/make_ablation_perception.py` | |
| Chi phí, hallucination | `python experiments/verdict/make_cost_table.py` | |
| Phân tích lỗi, hình | `make_error_analysis.py`, `make_figures.py` | |
| Kiểm tra trước khi push | `python experiments/verdict/verify_results.py` | Phải in OK |
| Độ nhạy theo ngưỡng | `python experiments/verdict/threshold_sensitivity.py` → `THRESHOLD_SENSITIVITY.md` | Tỉ lệ 0,15–0,30, chọn trên val, cố định 0,5 |
| Xuất kết quả vào git | `python experiments/verdict/export_runs.py` | |
| Dựng lại VLM đơn từ câu trả lời thô | `python experiments/verdict/replay_vlm_window.py --run <run> --check` | Không gọi model |

---

## 1. Dữ liệu và nhãn

| Thí nghiệm / bước | Mục đích | Lệnh | Kết quả | Trạng thái |
| --- | --- | --- | --- | --- |
| Chia tập | Chia liền mạch theo chuyến đi, không rò rỉ đoạn đường | `configs/datasets/streetview_splits.yaml` | Train / val / test 51 / 23 / 55 vùng; độ giống toàn cảnh test–train ≤ 0,72 (AUDIT A1) | paper |
| Trích frame | Frame cho VLM | `python experiments/verdict/extract_frames.py` (2 fps, 640 px); `--fps 1 --width 1280 --out results/verdict/frames_1fps_1280` | | paper |
| Áp duyệt nhãn vòng 4 | Áp quyết định `needs_human` | `python scripts/streetview_apply_review_decisions.py` | 75 / 103 áp (40 người, 35 claude-visual); 28 chờ | paper |
| Quan hệ vàng | Sinh quan hệ từ nhãn vùng | `python scripts/verdict_gold_relations.py` | 58 (46 chồng lấp, 12 bổ sung, 0 bác bỏ) | paper |
| Audit nhãn thiếu (C1a) | VLM đơn có tìm ra biển thật bị thiếu nhãn không | agent xem 51 vị trí (`audit_vlm_unmatched_review.json`) | Thiếu chắc 4 biển, có thể 3 | phụ |

---

## 2. Perception (từng bộ)

| Bộ | Mục đích | Lệnh | Kết quả | Trạng thái |
| --- | --- | --- | --- | --- |
| P0 segmentation | Bản đồ mặt đường cho ứng viên nút giao | `python experiments/verdict/perception_seg.py --config configs/datasets/streetview.yaml --out results/streetview/seg_out/out/seg` (đã chạy trên Kaggle) | Vạch qua đường P / R 0,90 / 1,00 (mẫu 40 frame) | paper |
| P1 detector | Phát hiện biển | `scripts/streetview_detect.py` (checkpoint E1 YOLO26-M, bước 2 frame) | Recall theo nhóm val 0,87 | paper |
| P2 phân loại mã | Mã của mốc biển | `perception_cls_data.py` → `perception_cls_train.py` → `classify_events.py` → `results/verdict/perception/event_codes.json` | Đúng theo biển val / test 0,80 / 0,80 (detector 0,73 / 0,64) | paper |
| P3 điểm đi ngang | Thời điểm xe đi ngang biển | `perception_pass.py` (độ lệch median trên train = 36 frame) | Sai số median 0,2 / 0,4 s | paper |
| P4 ứng viên nút giao | Heuristic trên P0 | `perception_junction.py`; tham số chọn trên val (AUDIT B3) | Phủ điểm kết thúc ±3 s 0,85 / 1,00 | paper |
| P5 v2 biển phụ | Loại biển phụ | `perception_plates.py build && train` | Streetview test 0,435 | bỏ (thay bằng v3) |
| **P5 v3 biển phụ** | Sửa lệch hình dạng crop, 5 frame / biển phụ, ảnh làm xấu kiểu dashcam | `perception_plates.py build_v3 && train_v3` | Streetview test 0,674; star092304 0,953 | paper |
| P5b OCR | Bản nháp chữ biển phụ (PP-OCRv6 det + VietOCR rec) | `perception_ocr.py eval --weights ../verdict_x/vgg_transformer.pth --split test` | CER 0,56–0,67 | phụ |
| P7 nhận diện xe | Xe che biển, giao thông | `perception_vehicles.py` (YOLO11-m COCO + ByteTrack) | Xe máy recall 0,55 (qua track) / 0,69 (từng ảnh); ô tô 0,88–0,94 | phụ |
| P7 fine-tune | Cải thiện xe máy bằng dữ liệu VN | `perception_vehicles_ft.py train && compare` (dữ liệu TP.HCM CC BY 4.0) | Xe máy 0,06 trên streetview | bỏ (thất bại) |
| Kiểm P7 / P0 trên mẫu | Đo chất lượng không cần train | `perception_quality.py p7_merge / sample / score_sample` | Luật nối 3 đúng / 4 nhầm | phụ |
| Thời gian perception | Chi phí thật | `perception_timing.py` | P0 220 s, P1 458 s trên test | paper (chi phí) |

---

## 3. Thí nghiệm 1: VLM đơn, có / không ontology

**Mục đích:** một VLM dùng một mình (xem video theo cửa sổ 16 s) có làm được bài toán không; ontology trong prompt có giúp không.

**Lệnh:**

```
python experiments/verdict/run_vlm_window.py --split test --model <model> --variant {no_ontology|ontology} --run vlm_alone_{noonto|onto}_<tag>_test
```

| Model (tag) | Tham số thêm | Zone IoU không / có ontology | Ghi chú | Trạng thái |
| --- | --- | --- | --- | --- |
| Qwen/Qwen3.5-4B (q4b) | | 0,012 / 0,058 | | paper |
| Qwen/Qwen3.5-9B (q9b) | | 0,032 / 0,058 | | paper |
| unsloth/Qwen3.8-27B-NVFP4 (q27b) | env `VLLM_FLASHINFER_AUTOTUNE_SKIP_OPS=fp4_gemm` | 0,036 / 0,093 | ontology có ý nghĩa: +0,057 [+0,001; +0,115] | paper |
| google/gemma-4-E4B-it (gemma4e4b) | | 0,000 / 0,000 | | paper |
| HuggingFaceM4/Idefics3-8B-Llama3 (idefics3) | `--max_model_len 8192 --mm_kwargs '{"size": {"longest_edge": 364}}'` | 0,000 / 0,000 | trả lời bị cắt do liệt kê quá nhiều biển | paper |
| llava-hf/llava-onevision-qwen2-7b-ov-hf (llavaov7b) | `--max_frames 12` (giới hạn ngữ cảnh) | 0,036 / 0,029 | báo biển ở 210 / 210 cửa sổ | paper |
| OpenGVLab/InternVL3_5-8B-HF (internvl35_8b) | `--mm_kwargs '{"crop_to_patches": false}'` | 0,000 / 0,000 | chỉ 5 / 210 cửa sổ có biển | paper |

**Biến thể VLM đơn (T12):**

| Biến thể | Mục đích | Lệnh thêm | Kết quả | Trạng thái |
| --- | --- | --- | --- | --- |
| Ảnh lớn | VLM đơn kém có phải vì ảnh nhỏ không | `--frames results/verdict/frames_1fps_1280 --max_frames 16`, run `vlm_alone_onto_q4b_hires_test` | 0,059 so với 0,058 → không | phụ |
| Bật thinking | Cho model suy luận nhiều hơn có cứu được không | `--thinking --max_tokens 6144`, run `vlm_alone_onto_q4b_think_test` | 0,002 (recall 0,018); 153 / 210 cửa sổ hết token khi đang suy nghĩ; đọc được 24 / 210; 33 s / cửa sổ → không | phụ |
| Cổng ghép 15 s (T4) | VLM đơn bị thiệt vì báo sớm? | `score.py --gate 15` | Recall tăng, IoU ≤ 0,11 → kết luận giữ | phụ |

---

## 4. Thí nghiệm 2: có / không perception (hệ chính và các model)

**Mục đích:** VLM nhỏ + perception chuyên biệt + ASP (VERDICT) so với VLM đơn; lặp lại cho nhiều họ VLM.

**Lệnh:**

```
python experiments/verdict/run_vlm_perception.py --split test --codes results/verdict/perception/event_codes.json --vlm <model> --run vlm_perc_text_<tag>_test
```

(thêm cùng tham số model như mục 3; 27B thêm `--max_num_seqs 8`)

| Model | Run | Zone IoU [CI] | Δ so với VLM đơn | Trạng thái |
| --- | --- | --- | --- | --- |
| **Qwen3.5-4B (hệ chính VERDICT)** | `vlm_perc_text_q4b_test_v3` (= `abl_full_test`) | **0,496** [0,399; 0,604]; ±3 s 0,556; sớm 0,022; áp BA 0,910; AUROC nút giao 0,844 | +0,438 | paper |
| Qwen3.5-9B | `vlm_perc_text_q9b_test` | 0,511 | +0,453 | paper |
| Qwen3.8-27B NVFP4 | `vlm_perc_text_q27b_test` | 0,483 | +0,390 | paper |
| Gemma-4-E4B | `vlm_perc_text_gemma4e4b_test` | 0,544 | +0,544 | paper |
| LLaVA-OneVision-7B | `vlm_perc_text_llavaov7b_test` | 0,515 | +0,486 | paper |
| InternVL3.5-8B | `vlm_perc_text_internvl35_8b_test` | 0,455 | +0,455 | paper |
| Idefics3-8B | `vlm_perc_text_idefics3_test` | 0,000 | +0,000 (lỗi định dạng; "không áp" 82 / 86) | paper |
| Idefics3-8B ảnh 728 px | `vlm_perc_text_idefics3_hr_test` (`--mm_kwargs '{"size": {"longest_edge": 728}}'`) | 0,000 | kiểm cấu hình ảnh: không phải nguyên nhân | phụ |
| **Perception + luật (không VLM)** | `perc_rules_cls_test` (`--vlm none`) | 0,560 [0,449; 0,672]; sớm 0,289; áp BA 0,500 | — | paper |

---

## 5. Thí nghiệm 3: kênh latent so với kênh văn bản

**Mục đích:** truyền perception cho VLM bằng token latent có hiệu quả hơn văn bản không (claim C4).

**Chuẩn bị (một lần):**

```
python experiments/verdict/latent_hub.py build --split {train,val,test,rb}
```

**Train + suy luận** (LoRA r16 trên Qwen3.5-4B, + 24 clip RoadBuddy, 3 seed):

```
python experiments/verdict/latent_hub.py train <tham số> --with_rb [--seed 1|2] --run <run>
python experiments/verdict/latent_hub.py infer --run <run> --split val
python experiments/verdict/latent_hub.py infer --run <run> --split test
```

Sau đó `select_thr --mode prior` cho cả `<run>_val` và `<run>_test`.

| Kênh | Tham số train | Run (seed 0 / 1 / 2) | Zone IoU (mean ± sd) | AUROC | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| LoRA văn bản | `--channel text` | `hub_text_rb2[_s1,_s2]` | 0,511 ± 0,038 | 0,793 | paper |
| LoRA văn bản cùng lượng thông tin | `--channel text_serial` | `hub_serial2_rb2[_s1,_s2]` | 0,531 ± 0,010 | 0,797 | paper (đối chứng chính) |
| Latent v2 MLP | `--channel latent --hub mlp` | `hub_mlp_rb2[...]` | 0,550 ± 0,028 | 0,782 | paper |
| Latent v2 encoder | `--channel latent --hub encoder` | `hub_enc_rb2[...]` | 0,504 ± 0,016 | 0,791 | paper |
| Latent v3b (chèn giữa tầng) | `--channel latent3` | `hub_v3b_rb2[...]` | 0,520 ± 0,046 | 0,798 | paper |
| Latent v3b + chưng cất | `--channel latent3 --distill_from hub_serial2_rb2` (env `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`) | `hub_v3bd_rb2` (1 seed) | 0,554 | 0,801 | paper |
| Đối chứng token rỗng / xáo (T5) | `latent_hub.py infer --run <run> --split test --feat {null,shuffle}` | `<run>_test_null`, `_test_shuffle` | encoder: không đổi; v3b: rỗng còn tốt hơn | paper |
| Bản cũ (chỉ còn trên server) | `hub_text_rb`, `hub_enc_rb`, `hub_mlp_rb`, `hub_serial_rb2`, `hub_v3_rb2` | | RoadBuddy chưa đúng / serialise v1 / cổng v3 ≈ 0 | bỏ |

**So sánh** (T2b): không biến thể latent nào hơn văn bản cùng lượng thông tin; mọi CI về Zone IoU chứa 0.

**Latent theo từng perception và v4:**

| Thí nghiệm | Mục đích | Lệnh | Kết quả | Trạng thái |
| --- | --- | --- | --- | --- |
| Cổng G1 bộ biển (+ biển phụ) | Đặc trưng thô có thêm thông tin ngoài văn bản không | `latent_gates.py plate_feats && latent_gates.py g1` | Áp +0,036 [0; +0,083], mã −0,047 → không qua | paper |
| Feature ceiling | Đặc trưng một mình làm được tới đâu | `feature_ceiling.py` | Nút giao val 0,91 / test 0,72 | phụ |
| v4 R1 (4 câu hỏi) | Bối cảnh không gian / thời gian có giúp không (CV theo clip) | `latent_v4.py r1_all` | Chỉ "cùng một biển?" qua (+0,267 [+0,091; +0,408]) | paper |
| v4 (A) bộ nối mốc | Dùng câu qua R1 làm bộ nối | `latent_v4.py merge_eval` | 0,466 (nối theo nhãn vàng 0,454) so với 0,496 → không giúp | paper |

---

## 6. Ablation

### 6.1 Thêm / bớt từng perception (`ABLATION_PERCEPTION.md`; zero-shot 4B)

Lệnh: `run_vlm_perception.py ... --run abl_<tag>_{val,test}` với cờ dưới; tổng hợp `make_ablation_perception.py`.

| Bộ | Cờ | Run | Kết luận | Trạng thái |
| --- | --- | --- | --- | --- |
| Đầy đủ | — | `abl_full_*` | 0,496 (tất định: trùng `vlm_perc_text_q4b_test_v3`) | paper |
| P2 mã | `--code_source detector` | `abl_detcodes_*` | lợi thật (đúng mã +0,274) | paper |
| P3 độ lệch | `--pass_offset 0` | `abl_off0_*` | lợi thật (IoU +0,035) | paper |
| P3 mốc bắt đầu | `--start_at_first` | `abl_first_*` | lợi thật (IoU +0,198) | paper |
| P4 segmentation | `--junction_source uniform` (ngưỡng `--rate 0.1318`) | `abl_uniform_*` | lợi thật, giảm chi phí (3,9 lần ít lần gọi VLM) | paper |
| Gợi ý segmentation | `--no_cues` | `abl_nocues_*` | lợi thật (IoU +0,045) | paper |
| P5 + OCR | `--plates results/verdict/perception/plates_v3/weights/best.pt` | `abl_plates3_*` (v2: `abl_plates_*`) | không đo được | paper |
| P7 | `--traffic` | `abl_traffic_*` | không đo được | paper |

### 6.2 Đầu vào của VLM (T11)

| Biến thể | Cờ | Run | Zone IoU (Δ so với bản đầy đủ cùng model) | Trạng thái |
| --- | --- | --- | --- | --- |
| Qwen 4B bỏ luật ontology | `--no_rules` | `abl_norules_test` | 0,234 (−0,262, có ý nghĩa) | paper |
| Qwen 4B bỏ ảnh | `--no_images` | `abl_noimages_test` | 0,454 (−0,042, không); AUROC 0,844 → 0,687 | paper |
| Gemma bỏ luật | `--vlm google/gemma-4-E4B-it --no_rules` | `abl_norules_gemma4e4b_test` | 0,482 (−0,062, không) | paper |
| Gemma bỏ ảnh | `--no_images` | `abl_noimages_gemma4e4b_test` | 0,419 (−0,126, p = 0,06); AUROC 0,811 → 0,682 | paper |

### 6.3 Điểm kết thúc được quyết định thế nào (T10, T3)

| Biến thể | Lệnh | Kết quả | Trạng thái |
| --- | --- | --- | --- |
| VLM tự quyết theo luật truy xuất từ ontology (không ASP) | `run_llm_end_ablation.py --run llm_end_q4b_test` (GPU) | 0,020; chọn "chưa kết thúc" 81 / 94 lần | paper |
| Độ dài hằng số (không suy luận phạm vi) | `make_extent_ablation.py` (W = trung vị train 16,8 s) | 0,439; đúng ±3 s 0,109; sớm 0,478 | paper |
| Luật cứng "nút giao đầu tiên", không ASP | `make_tables.py` (T3, `ablate no_asp`) | 0,513 | paper |
| Bắt đầu lúc thấy biển / không abstain | T3 | 0,312 / 0,496 | paper |
| Biên 1 s (sau khi thấy test) | T7 (`--end_margin 0`; `perc_rules_cls_test_m0` / `_m1`) | Hết abstain; IoU VLM đổi ≤ 0,001 | phụ |

---

## 7. Kiểm chứng ontology (`ONTOLOGY_CHECK.md`)

**Lệnh:** `python scripts/ontology_check.py --n 5000 --mutation`

**Kết quả:**

- O1 nhất quán tĩnh: 0 lỗi.
- O2a: 642 tình huống theo path, 0 sai; 4 / 4 mệnh đề quan hệ đi tới được.
- O3b: 0 / 5.000 khác biệt so với bản cài độc lập bằng Python.
- O3a mutation: 27 / 27.
- Đã bỏ 1 mệnh đề chết.

**Test:** `python -m pytest tests/test_asp_zone.py tests/test_ontology_check.py`.

**Trạng thái:** paper.

---

## 8. Phân tích, chi phí, hallucination

| Thí nghiệm | Lệnh | Kết quả | Trạng thái |
| --- | --- | --- | --- |
| Chi phí, hallucination | `make_cost_table.py` | VERDICT ít hơn 3,2 lần token; tổng GPU 703 s so với 218 s (4B đơn); ASP chặn 23–40 % kết luận vùng không hợp lệ của VLM đơn | paper |
| Phân tích lỗi | `make_error_analysis.py` | VERDICT: 19 / 55 kết thúc muộn; Perception + luật: 13 / 55 kết thúc sớm | paper |
| Từng bước (T8) | `make_tables.py` | Quan hệ 5 / 11; biển phụ đầu–cuối 5 / 28; AURC 0,257 | paper |
| Hình | `make_figures.py` | `figures/` (3 hình) | paper |

---

## 9. Không làm / không chạy được (để không lặp lại)

| Việc | Lý do |
| --- | --- |
| Baseline MapDR (RuleVLM / VLE-MEE) | Cần HD map + đường tâm làn; không có khái niệm phạm vi |
| Baseline DriveReg | Không công bố code |
| Bật thinking cho hệ chính | Form nút giao chấm theo xác suất token đầu |
| Nhận diện biển theo thành phần | Để sau (PLAN §14) |
| Phát hiện xe vi phạm | Chờ Nhân duyệt nhãn (`NHAN_TODO.md` §1) |
