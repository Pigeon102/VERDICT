# Nhật ký thực nghiệm VERDICT

Mỗi dòng ghi một việc đã làm thật: ngày, id việc trong [PLAN.md](PLAN.md), lệnh hoặc script đã chạy, kết quả và nơi lưu, việc tiếp theo. Không ghi dự định như thể đã làm.

## 28/11/2026

- **[plan]** Đọc goal.md và bản nháp paper; viết PLAN.md. Hiện trạng trước khi bắt đầu:
  - nhãn lượt 4 đã đủ 61 clip (commit f59a189): 130 vùng, 193 biển không có vùng, 103 biển cần người xem, 21 đề xuất sửa nhãn chưa áp;
  - perception đang có: detector E1 (`checkpoints/e1_yolo26m_best.pt`), track offline (`scripts/streetview_tracks_vs_labels.py`), sự kiện nút giao từ segmentation (`scripts/sv_junctions.py`; 58% trong ±3 s trên toàn bộ dữ liệu);
  - baseline không dùng VLM: `scripts/sv_bench.py` (Z0 / Z1 / B0, số trên bộ nhãn cũ).
- **[S0]** Kiểm tra server 59.153.246.115:234:
  - 2×RTX 5090 32 GB, đang rảnh; ổ còn 168 GB; RAM 62 GB; miniforge;
  - các env có sẵn của người khác (edr*, recsys) không được động vào; sẽ tạo env riêng `verdict`;
  - model trên HF đều có: Qwen/Qwen3.5-4B, Qwen/Qwen3.5-9B, Qwen/Qwen3.8-27B (FP8, unsloth NVFP4, bnb-4bit), tất cả là image-text-to-text.
  - Mật khẩu đọc từ `.env` (đã thêm `.env` vào `.gitignore`, trước đó file này chưa bị ignore).
- **[S0]** Server không có `git` toàn cục; repo private nên không clone từ GitHub được.
  - Chuyển code bằng `git bundle` qua SFTP. SFTP của server chỉ nhận đường dẫn tương đối với home; helper `srv.py` (scratchpad) tự đổi.
  - Đang chạy: tạo env `verdict` (`~/projects/verdict_x/setup_env.sh`, log `setup_env.log`), upload dữ liệu vào `~/projects/verdict_x/payload/` (191 file, khoảng 3,5 GB, khoảng 2 MB/s).
- **[D2]** Split cố định ở `configs/datasets/streetview_splits.yaml` (chia theo đoạn liên tiếp). Thống kê: `python scripts/verdict_data_stats.py` → `experiments/verdict/data_stats.json`.
  - train: 34 clip, 99,9 phút, 109 quy định trong phạm vi, 52 vùng, 44 P.102;
  - val: 8 clip, 24,1 phút, 41 quy định, 23 vùng, 15 P.102;
  - test: 19 clip, 57,2 phút, 87 quy định, 55 vùng, 23 P.102.
  - Lưu ý: P.127 có 7 vùng ở train, 0 ở val, 1 ở test, nên không chấm riêng P.127 được.
  - Còn lại của D2: kiểm trùng phố giữa các tập (chưa làm).
- **[D1]** Xong. `scripts/streetview_apply_corrections.py`: 9 áp, 5 giữ nhãn người, 1 bác bỏ, 6 không đổi. Quyết định ở `inventory/corrections_decisions.json`; 3 câu hỏi cho Nhân ở `inventory/questions_for_human.md`. Script chạy lại vẫn cho cùng kết quả.
- **[M1]** Xong. `src/verdict/eval/verdict_metrics.py`, 6 test; METRICS.md. Ghép cặp theo nhóm biển (P.130 và P.131a chung nhóm), độ chính xác mã báo riêng. Bootstrap theo clip; paired bootstrap.
- **[D3]** Xong phần luật và nhãn tự sinh; còn chờ người kiểm.
  - Ontology: thêm `action_includes` (P.130 bao hàm P.131a) vào `ontology/schema.yaml`; compiler sinh thêm fact `norm_action/2`, `action_includes/2`.
  - `asp/relations.lp`: các quan hệ chồng lấp / bổ sung / bác bỏ; P.102 và biển "không áp" không có vùng; "không chắc" thì abstain. Tầng quan hệ giữ phân tầng (test kiểm chỉ có một answer set). 9 ca test mới; 59 test ASP pass. `zone.lp` thêm điều kiện `not blocked(R)`; 49 test cũ vẫn pass.
  - `scripts/verdict_gold_relations.py` → `experiments/verdict/gold_relations.json`: 59 quan hệ, gồm 45 chồng lấp và 14 bổ sung, **0 bác bỏ**. Theo tập: train 19 / 11, val 11 / 1, test 15 / 2. Metric quan hệ trên test mỏng (chỉ 2 ca bổ sung) và không có ca bác bỏ để đo; paper phải ghi rõ.
  - Mẫu 16 cặp cho người kiểm: `experiments/verdict/relations_check.csv` (chưa ai kiểm).
  - Phát hiện: cả 60 mục ontology đều `verified: false` (chưa đối chiếu văn bản QCVN). Cần Nhân kiểm ít nhất P.102, P.127, P.130, P.131a trước khi viết claim C2.
- **[S0]** Xong.
  - Env `verdict` trên server: vLLM 0.34.0, torch 2.14 + cu130, clingo, ultralytics.
  - Code đồng bộ bằng `sync_code.sh` (bundle); server đang ở commit a267880.
  - `pytest` trên server: 212 pass, 5 skip.
  - Smoke vLLM Qwen3.5-4B trên 1 frame MOVI1569 f2440: trả lời đúng 2 đĩa cấm đỗ và biển xanh phân làn; nạp model 286 s (lần đầu), sinh 0,7 s. Lưu ý: script vLLM phải có khối `if __name__ == "__main__"` (engine dùng spawn).
  - Đang chạy nền: tải Qwen3.5-9B và Qwen3.8-27B-NVFP4 (`dl_models.log`), dataset detector star092304 (`dl_d1.log`), upload video (40/191 file).

## 29/11/2026

- **[S0]** Upload xong 191 file (3,13 GB). Trên server: frame 2 fps 640×360 cho 61 clip (22.581 frame, `results/verdict/frames_2fps`); đã tải xong Qwen3.5-4B, Qwen3.5-9B, Qwen3.8-27B-NVFP4 và dataset star092304.
- **[P3]** Xong, đạt tiêu chí. `experiments/verdict/perception_pass.py`: điểm đi ngang = frame cuối của track + độ lệch; độ lệch **36 frame**, fit trên 29 frame đi ngang do người gán ở train.
  - Sai số median: train 14, **val 5**, test 9 frame. Trong ±15 frame: val 10/12, test 15/19. Tiêu chí (val ≤ 15 frame) đạt.
  - `results/verdict/perception/pass.json`. Con số 28 cũ trong `sv_bench.py` được fit trên toàn bộ dữ liệu, không dùng cho kết quả paper.
- **[P4]** Bộ học được **không đạt**; đổi vai trò của P4.
  - `experiments/verdict/perception_junction.py` (gradient boosting trên đặc trưng segmentation; nhãn dương là điểm kết thúc vùng, nhãn âm là khoảng bên trong vùng). Trong ±3 s: train 0,79, val 0,35, test 0,42 → overfit. Heuristic `sv_junctions.py`: val 0,35, test 0,56. Không bộ nào đạt tiêu chí cũ (val ≥ 0,6 trong ±3 s).
  - Đổi tiêu chí, có lý do: theo phương pháp, perception chỉ đề xuất **ứng viên** nút giao, VLM xác nhận và chọn (dữ kiện loại I). Vì vậy tiêu chí đúng là độ phủ ứng viên.
  - Heuristic ngưỡng lỏng (crosswalk ≥ 0,02; mở một bên ≥ 0,5; gộp 3 s) phủ điểm kết thúc trong ±3 s: val 0,85, test 1,00, với khoảng 9,3 ứng viên mỗi phút. Bộ học được ở ngưỡng 0,1: val 0,54, test 0,66.
  - **Quyết định:** ứng viên = heuristic ngưỡng lỏng; baseline "Perception + luật" dùng heuristic ngưỡng chặt (`junction_events.json`).
- **[X1, VLM đơn, Qwen3.5-4B, val]** Đã chạy hai biến thể; 89 cửa sổ × 16 s, mỗi cửa sổ khoảng 1 s; 89/89 câu trả lời đọc được JSON.
  - Run: `results/verdict/vlm_alone_{noonto,onto}_q4b_val/` (preds, raw, metrics_val).
  - Không ontology: recall 0,13, Zone IoU đầu–cuối 0,00, vùng sai 0/15, "áp cho đường mình" BA 0,50 (coverage 0,32).
  - Có ontology: recall 0,09, Zone IoU đầu–cuối 0,01, vùng sai 0/15, BA 0,75 (coverage 0,18).
  - Đã kiểm pipeline không có lỗi: không có thời điểm ngoài cửa sổ, không có id lạ. Model chỉ báo 24–39 biển (val có 41 quy định trong phạm vi) và hay tự cho biển theo đoạn "không có vùng".
  - Cần ghi trong paper: VLM xem 640×360, perception xem 1280×720. Nếu có thời gian, chạy thêm "VLM đơn" ở độ phân giải gốc.
- **[P2]** Dữ liệu crop xong (`data/verdict_cls`): 211 biển streetview có track khớp; ở test, P.130 chỉ có 8 biển. Script train sẵn sàng, chờ GPU rảnh.
- **[X1, VLM đơn, Qwen3.5-9B, val]**
  - Không ontology: recall 0,00, Zone IoU đầu–cuối 0,00.
  - Có ontology: recall 0,09, Zone IoU đầu–cuối 0,03.
  - Kết luận giống 4B: VLM đơn gần như không làm được.
- **[X1, Qwen3.8-27B-NVFP4]** Chưa chạy được, đã sửa 3 lỗi môi trường liên tiếp:
  1. vLLM mặc định 256 chuỗi > 81 khối Mamba cache → thêm `--max_num_seqs 8`;
  2. thiếu `nvcc` cho kernel FP4 JIT → `conda install cuda-nvcc=13.0 cuda-cudart-dev cuda-cccl` (env verdict), `CUDA_HOME=$CONDA_PREFIX`;
  3. thiếu `curand_kernel.h` → `conda install libcurand-dev cuda-version=13.0`.
  Lần chạy thứ 4 đang biên dịch kernel thì server mất phản hồi SSH (xem dưới).
- **[P2]** Xong, đạt tiêu chí.
  - `experiments/verdict/perception_cls_train.py`, yolo11s-cls, 30 epoch, imgsz 128; train = crop công khai + crop streetview train (11.513 ảnh); chọn checkpoint trên crop streetview val.
  - Kết quả theo biển (gộp phiếu theo track), val / test:
    - classifier: acc 0,80 / 0,80, macro-F1 0,79 / 0,78;
    - detector: acc 0,73 / 0,64, macro-F1 0,68 / 0,73.
  - Lỗi còn lại: P.131a → P.130 (10 biển ở test).
  - `results/verdict/perception/cls.json`; mã cho 309 mốc biển: `event_codes.json` (106 mã khác detector).
  - "Perception + luật" có mã P2: val Zone IoU đầu–cuối 0,49 (trước 0,45), độ chính xác mã 0,75 (trước 0,57); test IoU 0,51, mã 0,67.
- **[X2, VLM + perception, Qwen3.5-4B, val]**, so với "Perception + luật": IoU 0,49, BA 0,50.
  - **v1** (một form cho mỗi biển, gồm cả phán từng ứng viên nút giao): IoU đầu–cuối 0,16, "áp cho đường mình" **BA 1,00, MCC 1,00** (coverage 0,84), bằng chứng bịa 0/59. ASP abstain 32/59, vì các form mâu thuẫn nhau về cùng một ứng viên.
  - **v2** (form biển + form nút giao riêng cho từng ứng viên; ASP chọn nút giao đầu tiên được xác nhận): IoU đầu–cuối 0,40, kết thúc trong ±3 s 0,20, sớm 0,00, BA 1,00. Bộ xác nhận nút giao: recall 0,18, specificity 1,00 (`junction_check.py`), tức quá thận trọng.
  - **v3** (đang chạy): P(intersection) từ logprob token đầu, kèm gợi ý perception (vạch qua đường, khoảng mở); ngưỡng chọn trên val; `--reuse_raw` để đổi ngưỡng không cần gọi lại VLM.
- **[X3]** Viết xong `experiments/verdict/latent_hub.py`: projector cho từng bộ perception → soft token qua hook ở lớp embedding; đối chứng text + LoRA cùng dữ liệu và prompt. Đã bắt đầu bước build trên server.
- **[!]** Khoảng 18:05 UTC server ngừng trả banner SSH (TCP vẫn kết nối được), nhiều khả năng do hết RAM: 27B biên dịch FP4 (ninja + nvcc), vLLM 4B v3 và bước build đọc video chạy cùng lúc. Đang chờ server hồi lại.
  - Bài học: trên server này không chạy song song việc biên dịch kernel với việc khác; giới hạn số job compile (`MAX_JOBS`).
- **[S0] Sự cố server, đã xử lý** (khoảng 18:05–18:27 UTC).
  - Nguyên nhân xác nhận: tiến trình `nvcc` của 27B bị OOM-kill (`Killed` trong log), vì chạy cùng lúc với vLLM 4B và bước build. Cả ba job đều hỏng.
  - Run v3 4B hỏng vì một lý do khác: sau khi cài `nvcc`, flashinfer cố biên dịch kernel sampling và lỗi ở bước link. Sửa bằng `VLLM_USE_FLASHINFER_SAMPLER=0`.
  - **Quy tắc từ giờ (theo chỉ đạo):** tối đa 2 job, mỗi GPU một job, chạy tuần tự qua hàng đợi `~/projects/verdict_x/gpuq.sh <gpu>`. Lệnh ở `queue_gpu<g>.txt`, lịch sử ở `done_gpu<g>.txt`, log ở `logs/`. Biến môi trường chung: `MAX_JOBS=2` (giới hạn biên dịch song song), `VLLM_USE_FLASHINFER_SAMPLER=0`, `CUDA_HOME` trỏ vào env.
  - Đã xếp hàng: GPU0 chạy v3 4B val; GPU1 chạy 27B "VLM đơn" không ontology, val.
- **[doc]** Viết `experiments/verdict/DESIGN.md` theo yêu cầu trong goal.md: toàn bộ nguồn dữ liệu kèm số lượng và cách chia; từng bộ perception (nhiệm vụ, model, setup train, dữ liệu, cách cung cấp cho VLM, kết quả); cách VLM xử lý gói bằng chứng; thiết kế latent hub và đối chứng text + LoRA; danh sách thí nghiệm kèm trạng thái. PLAN.md trỏ tới DESIGN.md.
- **[X2 v3, Qwen3.5-4B, val]**
  - Bộ xác nhận nút giao: balanced accuracy theo ngưỡng 0,1 → 0,593; 0,2 → 0,682; 0,3 → 0,591.
  - Zone IoU đầu–cuối theo ngưỡng: 0,1 → 0,398; **0,15 → 0,497**; 0,2 → 0,488; 0,3 → 0,334.
  - **Chốt ngưỡng 0,15 (chọn trên val):** IoU đầu–cuối 0,50, đúng ở IoU ≥ 0,5 là 0,57, kết thúc sớm 0,06, "áp cho đường mình" BA 1,00. So với "Perception + luật": 0,49 / 0,48 / 0,21 / 0,50.
  - Test của VERDICT để tới khi khóa phương pháp (sắp thêm P5, P7, latent hub); test của "VLM đơn" chạy ngay vì không có gì để chỉnh.
- **[X1, 27B]** Lỗi link `cannot find -lcuda` → cài `cuda-driver-dev`, `LIBRARY_PATH=$CONDA_PREFIX/lib/stubs` (đã thêm vào `gpuq.sh`).
- **Hàng đợi:**
  - GPU0: VLM đơn 4B / 9B × không / có ontology trên test.
  - GPU1: 27B không / có ontology trên val, rồi P7.
- **[yêu cầu 29/11] Việc mới:**
  - (1) Dùng RoadBuddy: 24 clip có nhãn đưa vào train; 1.490 QA (549 clip) làm dữ liệu phụ cho LoRA và stage 1 của hub. Đã tải `qa.json`.
  - (2) P5 biển phụ + OCR làm bản nháp cho VLM: `perception_plates.py` (loại biển phụ); OCR viết sau.
  - (3) P7 giao thông hỗn hợp: `perception_vehicles.py`.
  - (4) Latent hub dùng encoder: research xong → `LATENT_HUB_RESEARCH.md` (thiết kế v2, train 2 stage, 9 đối chứng).
- **[X1, VLM đơn, Qwen3.5-4B, test]** (không có gì để chỉnh nên chạy test ngay):
  - Không ontology: recall 0,38, Zone IoU đầu–cuối 0,01, đúng ở IoU ≥ 0,5 là 0,00, "áp cho đường mình" BA 0,70 (coverage 0,39).
  - Có ontology: recall 0,27, IoU 0,06, đúng ở IoU ≥ 0,5 là 0,07, BA 0,97 (coverage 0,31), vùng sai 0/25 ở cả hai.
  - Run: `results/verdict/vlm_alone_{noonto,onto}_q4b_test/`.
- **[X1, 27B]** Với `MAX_JOBS=2` cùng stub `libcuda`, kernel FP4 đã biên dịch xong (không OOM), vLLM đang dò cấu hình kernel. Server ổn định (load 1,4, RAM trống 49 GB).
- **[C3] Latent hub v2** đã code (`src/verdict/sv/hub.py`, 5 test):
  - mỗi bộ perception: token phần tử → encoder 2 lớp d = 256 → 2 query cross-attention → Linear + LayerNorm scale theo norm embedding + cổng 0,1; token rỗng (expert dropout 0,25); token MLP tóm tắt cho biển;
  - `latent_hub.py`: kênh `text` / `text_serial` / `latent` (hub `encoder` hoặc `mlp`); stage 1 = QA mô tả đặc trưng (chỉ chữ, LLM đóng băng, 3 epoch, lr 3e-4); stage 2 = LoRA r16 lr 1e-4 + hub lr 2e-4, tối đa 6 epoch, dừng sớm theo loss val; infer có chế độ `normal` / `null` / `shuffle`.
  - Đã xếp hàng: GPU0 build 3 tập → `hub_text_s0` → `hub_enc_s0`; GPU1 (chờ build xong) → `hub_serial_s0` → `hub_mlp_s0`. Mỗi run infer trên val.
- **Còn phải làm (chưa bắt đầu):**
  - OCR bản nháp cho VLM (VietOCR trên star092304, chia theo nội dung);
  - chạy perception (detector + segmentation) trên 24 clip RoadBuddy để đưa vào train;
  - dùng 1.490 QA RoadBuddy làm dữ liệu phụ của LoRA;
  - bộ perception giao thông trong hub (sau khi P7 chạy xong);
  - 3 seed;
  - đối chứng đổi chỗ token.
- **[feedback 29/11, đã ghi vào memory và áp dụng]**
  - (a) RoadBuddy: chỉ dùng **clip** (24 clip có nhãn vùng, chỉ đưa vào train). **Không** dùng 1.490 QA vì khác domain. Đã gỡ khỏi DESIGN; stage 1 của hub dùng QA mô tả đặc trưng sinh từ perception trên clip của ta.
  - (b) OCR = **PP-OCRv6 small det** (tìm dòng chữ, DB post-process + unclip 1,5 + gộp dòng) **+ VietOCR chỉ để nhận dạng**. Code `src/verdict/perception/ocr_det.py`; `perception_ocr.py` đã đổi. Thử trên crop 00002: tìm đúng 2 dòng "CHÚ Ý / QUAN SÁT". Server: đã upload `ppv6/small_det_inference.onnx`, cài onnxruntime 1.32 bản CPU.
  - (c) Mỗi GPU một job (đã áp dụng từ trước).
- **[X1, Qwen3.5-9B, test]**
  - Không ontology: recall 0,18, Zone IoU đầu–cuối 0,03, đúng ở IoU ≥ 0,5 là 0,04, BA 0,68 (coverage 0,30).
  - Có ontology: **lỗi** (`EinopsError`). Nguyên nhân: cài `vietocr` đã hạ einops xuống 0.2.0. Đã nâng lại einops 0.8.2 (vietocr vẫn import được; numpy 2.3.5, opencv 5.1, torch 2.14, vLLM 0.34 không đổi). Đã xếp lại run này.
  - Bài học: trước khi cài thư viện vào env dùng chung, phải xem các gói nó kéo theo.
- **[P5 v1] Thất bại trên streetview** (`plates_v1.json`): train chỉ trên star092304 → streetview test: loại đúng 0,26, có/không đúng 0,28; 26/26 biển phụ giờ bị đoán "không có". Lệch miền: crop web 640×640 so với crop dashcam 720p mờ.
  - **v2:** thêm biển phụ streetview của train vào huấn luyện, val streetview vào chọn checkpoint, test streetview giữ lại. Đã xếp hàng.
- **[X1, 27B]** Mỗi lần khởi động mất khoảng 25 phút dò cấu hình kernel FP4. Run val đang chạy, để nó xong (dùng làm bước kiểm tra pipeline); run "có ontology" trên val được thay bằng 2 run trên test (bảng chỉ cần số test, vì VLM đơn không có gì để chỉnh).
- **[C3] Dữ liệu hub (build xong):**
  - train: 332 mẫu, trong đó 194 có đáp án (form biển 49 có / 36 không; form nút giao 24 nút giao / 85 không);
  - val: 159 mẫu (43 biển, 35 nút giao có đáp án);
  - test: 406 mẫu (93 biển, 129 nút giao có đáp án).
  - Train rất nhỏ → cần thêm 24 clip RoadBuddy.
  - `hub_text_s0` đang train; loss val: 0,188, 0,194, 0,165.
- **Trả lời câu hỏi "LoRA để làm gì":** dạy VLM làm đúng form (sửa kiểu trả "không phải nút giao" cho mọi ứng viên của 4B zero-shot); bắt buộc cho kênh latent (model phải học đọc soft token); và để so sánh công bằng, vì mọi kênh đều được train như nhau. Mã và vùng vẫn do perception và ASP quyết.
- **[D4] RoadBuddy 24 clip vào train:**
  - `configs/datasets/roadbuddy24.yaml` (mỗi clip một chuỗi; video `data/roadbuddy24/videos`, nhãn từ `subset_for_test_v2`, Sonnet đề xuất, chưa người duyệt; đã upload lên server);
  - `verdict.sv.data.index_for` (chỉ mục chung cho mọi dataset); `load_labels(pattern=...)`;
  - `perception_seg.py` (chuyển kernel Kaggle, cùng model và stride); `extract_frames --dataset rb`; `latent_hub build --split rb` (dùng mã detector, chưa có P2 cho RoadBuddy; id R*/Q* để không trùng);
  - `train --with_rb`.
- **Hàng đợi sắp lại** (chỉ những gì cần cho bảng cuối, mỗi GPU một job):
  - GPU0: 9B có ontology trên test → P5 v2 → OCR (eval test/val + bản nháp) → perception RoadBuddy + build → hub `text` → hub `latent` encoder → `text_serial` (cả 3 đều `--with_rb`).
  - GPU1: 27B không / có ontology trên test → P7 → hub `latent` MLP (`--with_rb`).
  - `hub_text_s0` (không RoadBuddy) để chạy nốt làm bước kiểm tra pipeline train; không đưa vào bảng.
- **[X1, 9B có ontology, test]** Lỗi lần 2: `KeyError: 'AVIF'` (vietocr đã hạ Pillow xuống 10.2). Đã nâng Pillow lên 13.0 (avif có); vietocr và vLLM import được. Xếp lại lần 3.
- **[P5 v2]** star092304 test: loại đúng 0,945, có/không đúng 0,970 (n = 364). **Streetview test: loại đúng 0,435, có/không đúng 0,848** (n = 46; v1: 0,26 / 0,28).
  - Lỗi còn lại: biển phụ giờ (S.508) → loại xe (S.505a) 10/26; ở 720p chữ không đọc được.
  - Tiêu chí ≥ 0,7 cho loại biển phụ: **chưa đạt**. Có/không thì dùng được.
- **[X3 pilot] `hub_text_s0`** (LoRA kênh văn bản, chưa có RoadBuddy, 194 form): dừng sớm, loss val tốt nhất 0,138 ở epoch 4.
  - Val: Zone IoU đầu–cuối **0,535**, đúng ở IoU ≥ 0,5 là 0,565, trong ±3 s 0,556, sớm 0,222, "áp cho đường mình" BA 1,00.
  - Xác nhận nút giao: BA **0,756** (recall 0,64, specificity 0,88), so với zero-shot v3 là 0,682.
  - So với "Perception + luật" (0,49) và zero-shot v3 (0,50). Đây là pilot để kiểm pipeline, không đưa vào bảng; bảng dùng các run `*_rb`.
- **[X1, Qwen3.5-9B có ontology, test]** (lần 3, chạy được): recall 0,29, Zone IoU đầu–cuối 0,07, đúng ở IoU ≥ 0,5 là 0,09, "áp cho đường mình" BA 0,97 (coverage 0,40), độ chính xác mã 0,19.
- **[P5b OCR v1]** (PP-OCRv6 det + VietOCR):
  - star092304 test: 33 crop / 5 nội dung, CER theo crop 0,67, theo nội dung 0,51, đúng nguyên văn 0,06. Val: 83 crop / 7 nội dung, CER 0,56.
  - Lỗi chính: det nhặt thêm chữ của nền hoặc biển khác bên dưới, nên câu trả lời bị nối thêm dòng rác. Dòng chữ của chính biển phụ thì thường đọc gần đúng (ví dụ "06:00-07:30 / 11:30-13:30 / 16:30-19:00", CER 0–0,03).
  - **Streetview: 309 bản nháp, chỉ 2 đủ tin cậy** (xác suất ≥ 0,8 và ≥ 3 ký tự). Ở 720p, OCR gần như không đọc được biển phụ. Đây là phát hiện cần ghi trong paper.
  - **v2:** cắt vùng tới đáy box biển phụ, bỏ dòng có xác suất VietOCR thấp; đang quét ngưỡng {0; 0,5; 0,7; 0,85} trên val (đã xếp hàng GPU0).
- **[RoadBuddy]** Lỗi: `probe_videos` gắn cứng mẫu `MOVI*.mp4`, nên metadata rỗng bị ghi cache. Đã sửa thành `*.mp4` và xóa cache. Detection (24 clip) và segmentation đã chạy xong; đang chạy trích frame và build.
  - Lỗi xếp hàng: job chờ file RoadBuddy nằm đầu hàng GPU0, chặn chính job build RoadBuddy phía sau, nên hai bên chờ nhau mãi. Đã dừng job đó và xếp lại: build → text → encoder → text_serial.
  - Bài học: không xếp job chờ phụ thuộc trong cùng hàng với job tạo ra phụ thuộc đó.
- **[X1, 27B]** Bước dò cấu hình kernel `fp4_gemm` của flashinfer mất hàng giờ (khoảng 2 phút cho mỗi kích thước × nhiều mức số token; 72 phút vẫn chưa xong). Đã dừng run val (không cần cho bảng). Hai run test chạy với `VLLM_FLASHINFER_AUTOTUNE_SKIP_OPS=fp4_gemm` (dùng cấu hình heuristic, không dò).
- **[audit 29/11]** Theo yêu cầu "đáng tin, không rò rỉ, không bias": viết `experiments/verdict/AUDIT.md`. Tóm tắt:
  - (A1) Không có đoạn đường chung giữa các tập: độ giống toàn cảnh test–train lớn nhất 0,72, val–train 0,78, thấp hơn mốc train–train 0,81; xem bằng mắt hai cặp giống nhất là các phố khác nhau.
  - (A3) Biển phụ: gom nhóm v1 rò rỉ 1 nhóm (2 crop) → union-find, 0 rò rỉ; xếp lại P5 + OCR.
  - (B3) Ngưỡng heuristic nút giao "lỏng": đã lỡ nhìn test khi chọn; chọn lại chỉ bằng val cho cùng bộ tham số.
  - (C1) **Nhãn được gieo từ detector:** 84/87 biển ở test có track detector mạnh → recall của phương pháp dùng detector bị thổi phồng. Đang cho agent xem lại 51 vị trí mà VLM đơn báo biển nhưng đáp án không có.
  - (C2) Cổng 15 s (độ nhạy): recall VLM đơn tăng, IoU vẫn ≤ 0,07 → kết luận giữ nguyên. `score.py --gate`.
- **[sự cố]** Dừng run 27B trên val bằng `kill` tiến trình cha thì tiến trình con EngineCore mồ côi (PID 840428) vẫn giữ 29,9 GB của GPU1. Kéo theo: 2 run 27B test và `hub_mlp_rb` OOM. Đã dừng nó (GPU1 về 2 MiB) và xếp lại: `hub_mlp_rb` → 27B test × 2.
- **[P7] Xong** (`perception_vehicles.py`, 61 clip, 26 phút, rc 0): `results/verdict/vehicles/`. Chưa phân tích.
- **[D4, lỗi]** Bước build RoadBuddy sinh 47 mẫu nhưng **0 mẫu có đáp án**: nhãn v2 của RoadBuddy không có trường `applies_to_ego_road`. Vì vậy các run `--with_rb` vừa rồi thực chất **không có RoadBuddy**: `hub_text_rb` (TRAIN_DONE 194 form, đúng bằng số mẫu streetview), cùng `hub_enc_rb` và `hub_mlp_rb` đang chạy.
  - Các run này giữ lại, gọi là **"không RoadBuddy"**, dùng làm đối chứng có / không RoadBuddy (AUDIT C7).
  - **Sửa:** với RoadBuddy, biển theo đoạn được gán "áp = có" (nhãn v2 chỉ liệt kê quy định của đường xe đang đi, `lane_scope` đều là ALL); P.102 để trống (không đoán). Đặc trưng hình học chia theo kích thước thật của frame (video RoadBuddy lớn hơn 720p).
  - Bộ chính thức: `hub_{text,enc,serial,mlp}_rb2` (đã xếp hàng, chờ file đánh dấu `REBUILT_V2`).
- **[X3] `hub_text_rb`** (= không RoadBuddy, seed 0): loss val tốt nhất 0,135 ở epoch 3. Val: Zone IoU đầu–cuối 0,519, đúng ở IoU ≥ 0,5 là 0,565, trong ±3 s 0,444, sớm 0,333, BA 1,00; xác nhận nút giao BA 0,735 (ngưỡng 0,15). So với pilot `hub_text_s0` (cùng dữ liệu, cùng seed, khác lần chạy): IoU 0,535, BA nút giao 0,756. Chênh lệch giữa hai lần chạy cho thấy phải chạy ≥ 3 seed thì so sánh mới có nghĩa.
- **[X1, Qwen3.8-27B-NVFP4, test]** (bỏ qua dò kernel; mỗi run vài phút):
  - Không ontology: recall 0,29, Zone IoU đầu–cuối 0,03, đúng ở IoU ≥ 0,5 là 0,02, BA 0,76 (coverage 0,34).
  - Có ontology: recall 0,22, IoU 0,09, đúng ở IoU ≥ 0,5 là 0,13, BA 0,88 (coverage 0,29).
  - **Đã đủ hàng VLM đơn** (3 model × 2 biến thể) trên test.
- **[sai sót phương pháp]** Ngưỡng P(intersection) = 0,15 được chọn cho model zero-shot nhưng bị áp nguyên cho các model đã LoRA. Model LoRA tự tin hơn hẳn: `hub_enc_rb` ở ngưỡng 0,15 gọi mọi ứng viên là nút giao (specificity 0).
  - **Sửa:** `select_thr.py` chọn ngưỡng **riêng cho từng run trên val**, theo balanced accuracy của xác nhận nút giao (35 ứng viên có nhãn), rồi áp đúng ngưỡng đó cho test (`--apply_test`). Zero-shot v3 qua cùng tiêu chí vẫn ra 0,15.
- **[X3, seed 0, val, ngưỡng riêng]:**
  - text không RoadBuddy (2 lần chạy): ngưỡng 0,7 / 0,5, IoU 0,542 / 0,576;
  - latent encoder không RoadBuddy: 0,3, IoU 0,485;
  - latent MLP không RoadBuddy: 0,2, IoU 0,521;
  - text + RoadBuddy (224 form): 0,6, IoU 0,534;
  - latent MLP + RoadBuddy: 0,4, IoU 0,534.
  - Kênh latent chưa hơn kênh văn bản. Chênh lệch giữa hai lần chạy cùng cấu hình (0,542 và 0,576) lớn ngang chênh lệch giữa các biến thể → **cần 3 seed**.
- **Cấu hình đã khóa cho bảng:** 4 biến thể (text, text viết thành chữ, latent encoder, latent MLP), tất cả + RoadBuddy, seed 0/1/2; ngưỡng chọn trên val; infer test một lần.
  - Đã xếp hàng trên 2 GPU: 8 run seed 1–2, mỗi run train → infer val → infer test; cùng zero-shot v3 trên test và infer test cho các run seed 0.
- **[audit C1a]** Agent xem lại 51 vị trí bị dừng vì giới hạn Sonnet (hết lúc 4:50); sẽ cho chạy tiếp.
- **[F1] `make_tables.py`:** sinh `RESULTS_TABLES.md` và `results.json` **chỉ từ run đã lưu**; run nào thiếu thì ghi "missing", không ước lượng.
  - T1 (VLM đơn, test) đã đủ, có CI bootstrap theo clip. Zone IoU đầu–cuối: 4B 0,012 / 0,059; 9B 0,032 / 0,074; 27B 0,032 / 0,093 (không / có ontology).
  - T3 ablation tính offline từ câu trả lời đã lưu: không ASP, bắt đầu từ lúc thấy biển, không abstain. "Không quy tắc quan hệ" **không đổi vùng** trên dữ liệu này (0 ca bác bỏ; chồng lấp / bổ sung không cắt vùng), nên bảng ghi như vậy thay vì một con số. Đã xóa nhánh code giả vừa viết.
- **Đã xếp thêm** đối chứng của kênh latent trên test: token rỗng và xáo đặc trưng, cho 3 seed của hub encoder.
- **[yêu cầu 29/11]**
  - (1) Ablation **thêm / bớt từng perception**: đo độ chính xác, chi phí (số lần gọi VLM, token, giây GPU) và độ tin cậy (bằng chứng bịa, trả lời ngược perception, abstain), kết luận "lợi thật" hay "đánh đổi" theo quy tắc cố định → PLAN §8. Runner đã có cờ `--code_source/--pass_offset/--start_at_first/--junction_source/--no_cues/--plates/--traffic` và ghi `cost.json`; baseline không đổi (val IoU 0,4929).
  - (2) **Kiểm chứng ontology** (mọi path nhất quán, có ca đi tới, mọi luật được kiểm, ASP trùng bản cài đặt độc lập) → PLAN §9.
  - Agent kiểm C1a đã chạy tiếp sau khi hết giới hạn.
- **[audit C1a xong]** 51 vị trí: 15 biển thật / 27 biển khác loại / 5 không có gì / 4 không chắc.
  - Sau khi đối chiếu đáp án: **thiếu nhãn chắc chắn 4** (L5, L9, L21 là P.102; L14 là P.131a), có thể thiếu 3. Đáp án test thiếu khoảng 4–7 trên khoảng 90 biển (≤ 8%), chủ yếu P.102.
  - Tác động lên Zone IoU tối đa 1–2 trong 55 vùng → kết luận VLM đơn không đổi. Đã ghi vào AUDIT và `questions_for_human.md`.
- **[latent v3 research xong]** `LATENT_V3_RESEARCH.md`. Phát hiện quan trọng:
  - (1) **Đối chứng `text_serial` v1 không công bằng:** chữ chỉ có frame giữa và vài số, trong khi latent có đủ 9 frame. Đã sửa `serialise` (v2: bảng 9 × 18, đủ hình học biển + đặc trưng suy ra). Các run chính thức đổi tên `hub_serial2_*` (3 seed); `hub_serial_rb2` (v1) chỉ còn để tham khảo.
  - (2) "Áp cho đường mình" đã 1,00 ở mọi kênh → so kênh bằng **AUROC / NLL của xác nhận nút giao**, Zone IoU chỉ là phụ.
  - (3) Qwen3.5-4B chỉ có 8/32 lớp full attention (còn lại là Gated DeltaNet) → đề xuất chèn ở lớp giữa (residual có cổng, khởi tạo 0) và late fusion làm đối chứng.
  - Val AUROC nút giao hiện tại: text LoRA 0,79–0,80, latent 0,70–0,74, zero-shot 0,78 → latent v2 chưa hơn.
- **[P0 của latent v3] `feature_ceiling.py`** → `feature_ceiling.json`:
  - **Nút giao chỉ dùng đặc trưng** (logistic C = 0,01, train + RoadBuddy, 109 mẫu): AUROC val **0,91**, test **0,72** → overfit vào val. VLM: LoRA text val 0,79 / test 0,79; zero-shot val 0,78 / test **0,83**. VLM tổng quát hóa tốt hơn hẳn đặc trưng.
  - **Late fusion** (logit VLM + w · logit đặc trưng, w chọn trên val): val 0,89 nhưng test 0,74 (thấp hơn VLM đơn) → w overfit vào 35 ứng viên của val.
  - **"Áp cho đường mình" chỉ dùng đặc trưng:** BA test 0,923; thêm embedding crop: 0,930 (+0,007) → embedding gần như không thêm thông tin, không đưa vào kênh latent.
  - **Hệ quả cho quy trình:** val (35 ứng viên, 23 vùng) quá nhỏ để chọn tham số đáng tin; ngưỡng P(intersection) chọn trên val có cùng rủi ro. **Đề xuất:** chọn ngưỡng và w bằng cross-validation theo cụm clip trên train + val gộp; test giữ nguyên. Cần áp như nhau cho mọi phương pháp.
  - **Hệ quả cho latent v3:** đưa đặc trưng segmentation vào sâu trong LLM có nguy cơ học theo tín hiệu overfit → bắt buộc có dropout đặc trưng và đối chứng xáo đặc trưng.
- **[quy trình chọn ngưỡng, chốt 29/11, TRƯỚC khi xem kết quả test của các run hub chính thức]**
  - **Quy trình chính = khớp tỉ lệ nền** (`select_thr.py --mode prior --dir_any <run dir>`): ngưỡng là phân vị của P(intersection) trên chính các ứng viên của run, sao cho tỉ lệ được gọi là nút giao bằng tỉ lệ nút giao của train (0,22). **Không dùng nhãn val hay test.**
  - Lý do: val quá nhỏ (35 ứng viên), lựa chọn trên val bị overfit (bằng chứng: late fusion và bộ phân loại đặc trưng).
  - Quy trình "chọn trên val" vẫn được báo song song.
  - Kiểm tra hợp lý trên val: zero-shot v3 0,153 (chọn trên val: 0,15), IoU 0,497; hub_text_rb2 0,706 (chọn trên val: 0,6), IoU 0,505; hub_mlp_rb2 0,562 (chọn trên val: 0,4), IoU 0,508.
  - **Bước bắt buộc trước `make_tables.py`:** chạy `select_thr --mode prior` cho mọi thư mục `*_val` / `*_test` của kênh VLM + perception.
- **[C3 v3] Đã code latent v3** theo `LATENT_V3_RESEARCH.md` (`hub.py`: `JunctionAdapterV3`, `LayerInjector`; `latent_hub.py`: kênh `latent3`):
  - Prompt = chữ đầy đủ thông tin (`text_serial` v2) + 2 token latent **chỉ cho mẫu thời gian của nút giao**. Biển dùng chữ, vì chữ đã đủ và embedding crop không thêm thông tin.
  - Adapter: MLP (164 → 512 → 2 × 2560), LayerNorm scale theo norm embedding, cổng đầu vào 0,1.
  - Chèn thêm vào hidden state tại vị trí placeholder ở các lớp full attention 11, 15, 19, mỗi lớp một cổng khởi tạo 0.
  - Train: dropout đặc trưng 0,3 và dropout ảnh 0,3 cho form nút giao; tùy chọn chưng cất KL từ model thầy `text_serial` (trọng số giảm từ 1 xuống 0,2).
  - Có test: token chỉ chèn ở placeholder; cổng 0 thì đầu ra không đổi. Toàn bộ 227 test pass.
  - Xếp hàng: `hub_v3_rb2` (không chưng cất) lên đầu GPU0 để sớm phát hiện lỗi khi chạy thật; `hub_v3d_rb2` (có chưng cất) ở GPU1, chờ model thầy `hub_serial2_rb2`.
  - So kênh bằng AUROC / NLL nút giao (theo từng ứng viên) cộng paired bootstrap; Zone IoU là phụ. Nếu v3 có tín hiệu trên val thì chạy thêm seed, rồi test một lần.
- **[C3 v3, lỗi 1]** `hub_v3_rb2` lỗi sau 18 s: CheckpointError, vì token bị xóa trước backward nên lúc gradient checkpointing tính lại thiếu bước chèn ở các lớp. Sửa: giữ token tới lời gọi kế tiếp. Đã xếp lại lên đầu GPU0.
- **[kết quả test tạm, ngưỡng khớp tỉ lệ nền, 28/11 23:1x]:**
  - Perception + luật: Zone IoU đầu–cuối 0,515, kết thúc sớm 0,286, BA 0,50.
  - **Zero-shot VLM + perception:** IoU 0,449, sớm **0,023**, BA **0,942**, nút giao AUROC **0,833** (ngưỡng 0,272).
  - LoRA text: seed 0 IoU 0,495 (AUROC 0,792); seed 1 0,412 (0,770).
  - Latent encoder seed 1: 0,424 (0,779). Latent MLP seed 0: 0,532 (0,772).
  - Val của seed 1: text AUROC 0,917, encoder 0,824 → đổi thứ hạng so với test → **val không đáng tin để xếp hạng**.
  - **Nhận xét tạm:**
    - (1) Perception nhỏ + VLM nhỏ ≫ VLM lớn đơn (0,45–0,53 so với ≤ 0,09).
    - (2) Về Zone IoU, VLM chưa vượt "Perception + luật". Lợi thế của VLM: "áp cho đường mình" và ít kết thúc sớm (0,02 so với 0,29), đổi lại kết thúc muộn hơn → đánh đổi.
    - (3) Latent so với text: dao động giữa các seed (0,41–0,50 cùng cấu hình) lớn hơn hiệu ứng → chờ đủ 3 seed và paired bootstrap.
- `hub_v3_rb2` đang train lại sau khi sửa lỗi (chưa lỗi).
- **[C3 v3]** `hub_v3_rb2` train xong (loss val tốt nhất 0,139). Val: nút giao AUROC 0,769, Zone IoU 0,471.
  - **Chẩn đoán:** cổng chèn ở lớp 11/15/19 học được −0,0018 / −0,0009 / −0,0002 (gần như vẫn 0), cổng đầu vào 0,0955 (khởi tạo 0,1) → **kênh latent gần như không được dùng**.
  - Nguyên nhân: cổng vô hướng khởi tạo 0 học với lr 2e-4, qua khoảng 140 lần cập nhật chỉ đổi được ≤ 0,03.
  - **v3b:** cổng lr 1e-2, adapter lr 1e-3 (cờ `--gate_lr`, `--adapter_lr`). Xếp `hub_v3b_rb2` lên đầu GPU0; run có chưng cất đổi tên thành `hub_v3bd_rb2` (GPU1). Sau mỗi run sẽ đọc lại giá trị cổng để xác nhận latent có được dùng.
- **[X3] Latent MLP seed 1:** val AUROC 0,760, IoU 0,471; test AUROC 0,792, IoU 0,505, sớm 0,156.
- **[C3 v3b]** Cổng sau train (checkpoint tốt nhất): đầu vào 0,122; lớp 11: −0,111; lớp 15: −0,218; lớp 19: −0,056 → **kênh latent đã được dùng** (v3: cổng ≈ 0). Đang chờ infer.
- **[X3] Đủ 3 seed kênh văn bản (test):** IoU 0,495 / 0,412 / 0,459; AUROC 0,792 / 0,770 / 0,794.
  - `hub_serial2_rb2_s1` (chữ đủ thông tin): val AUROC 0,778, IoU 0,497; test AUROC 0,784, IoU 0,459, sớm 0,089.
  - `hub_text_rb2_s2`: val 0,784 / 0,505; test 0,794 / 0,459.
  - Hai run trùng IoU test 0,4589 → **đã kiểm**: xác suất thô khác, ngưỡng khác (0,755 / 0,881), 40/145 vùng khác nhau → trùng do ngẫu nhiên trên 55 vùng được chấm, không phải lỗi đọc file.
- **[C3 v3b, val]** Nút giao AUROC 0,733, NLL 0,582; Zone IoU 0,505. Kênh latent đã được dùng (cổng ≠ 0) nhưng chưa hơn kênh văn bản trên val (0,78–0,92; val không đáng tin để xếp hạng).
  - Đã xếp đầu GPU0: v3b infer test + token rỗng + xáo đặc trưng; v3b seed 1, 2 (train → val → test). `hub_v3bd_rb2` (có chưng cất) vẫn ở GPU1.
- **[hàng đợi]** Khi cân lại hai hàng, run thầy `hub_serial2_rb2` bị chuyển xuống sau `hub_v3bd_rb2` (vốn chờ chính run thầy đó), tức tạo lại deadlock. Phát hiện ngay và đã sửa thứ tự. Quy tắc: sau mỗi lần sắp lại hàng, kiểm mọi lệnh `while [ ! -f ... ]` xem job tạo file đó có đứng trước không.
- **[lỗi chấm, đã sửa]** `select_thr --mode prior` đoán tập từ đuôi tên thư mục; `..._test_null` bị coi là val nên dự đoán bị lắp lại bằng danh sách biển của val (59 dòng, IoU 0). Sửa: nhận "_test" ở bất kỳ đâu trong tên. Đã kiểm: các thư mục chấm trước đó đều kết thúc đúng bằng `_val` / `_test` / `_test_v3`, không bị ảnh hưởng.
- **[X3 đối chứng]** Encoder seed 1, test, **token rỗng**: AUROC 0,774, IoU 0,418, so với bản thường 0,779 / 0,424 → **thay token latent bằng token rỗng gần như không đổi gì: hub v2 hầu như không được dùng**. Khớp cảnh báo "LLM bỏ qua soft token" của research. Xáo đặc trưng: đang chạy.
- **[X3]**
  - Encoder seed 0, test: AUROC 0,783, IoU 0,460, sớm 0,111 (val 0,765 / 0,505).
  - `hub_serial2_rb2_s2` (chữ đủ thông tin): test AUROC 0,785, IoU 0,483, sớm 0,089 (val 0,735 / 0,505).
- **[X3 đối chứng]** Encoder seed 1, test, **xáo đặc trưng**: AUROC 0,779, IoU 0,449, so với bản thường 0,779 / 0,424 → không tụt. Cùng với đối chứng token rỗng: **hub v2 không được model dùng**.
- **[X3]** Encoder seed 2: test AUROC 0,787, IoU 0,453, sớm 0,133 (val 0,739 / 0,508).
- **[§8 ablation] `abl_uniform_val`** (không segmentation, ứng viên đều mỗi 2 s):
  - chi phí: **566 lần gọi VLM** (507 form nút giao; bản đầy đủ khoảng 159), 760 nghìn token đầu vào, 32 s;
  - IoU 0,473, kết thúc sớm 0,474, AUROC 0,862 trên 233 ứng viên (không so trực tiếp được với bản đầy đủ).
  - **Lưu ý công bằng:** ngưỡng khớp tỉ lệ nền dùng tỉ lệ 0,22 của ứng viên segmentation; ứng viên đều có tỉ lệ nút giao thật thấp hơn nhiều, nên biến thể này bị gọi nút giao quá nhiều (kết thúc sớm giả tạo).
  - **Sửa ở bước tổng hợp:** tính tỉ lệ nền riêng cho từng loại ứng viên trên **train** (sinh ứng viên đều trên train, gán nhãn từ đáp án train, không cần VLM, không dùng nhãn val / test).
- `abl_nocues_val` đang chạy.
- **[§8] Tỉ lệ nền của ứng viên đều trên train = 0,1318** (1.142 ứng viên, 645 có nhãn: 85 dương / 560 âm), so với 0,22 của ứng viên segmentation. Chấm lại `abl_uniform_val` với `--rate 0,1318` (ngưỡng 0,0645): IoU 0,504 (bản đầy đủ zero-shot 0,497), **kết thúc sớm 0,421** (bản đầy đủ 0,056), 566 lần gọi VLM (bản đầy đủ khoảng 159).
  - Kết luận tạm cho P4 (segmentation): **lợi thật**: chi phí giảm khoảng 3,5 lần và ít kết thúc sớm hơn hẳn, IoU không giảm. Chờ test để xác nhận.
- **[C3 v3b, test]**
  - Bình thường: AUROC 0,778, IoU 0,411.
  - Token rỗng: 0,784 / 0,448.
  - Xáo đặc trưng: 0,778 / 0,382.
  - → Dù cổng ≠ 0, **bỏ token latent không làm tệ đi**; xáo chỉ làm IoU giảm nhẹ, AUROC không đổi → v3b chưa mang lại lợi ích đo được. Còn v3b seed 1–2 và `hub_v3bd_rb2`.
- **[lỗi]** `hub_v3bd_rb2` (chưng cất): lệch kích thước từ vựng giữa thầy và trò (248.078 / 248.320, do trò thêm token placeholder). Sửa: tính KL trên từ vựng của thầy. Đã xếp lại.
- **[§8 ablation, val]** (mốc zero-shot đầy đủ: IoU 0,497, kết thúc sớm 0,056, 159 lần gọi VLM):

  | Biến thể | IoU | Kết thúc sớm | Recall | Lần gọi VLM | Token |
  | --- | --- | --- | --- | --- | --- |
  | Bỏ gợi ý segmentation | 0,500 | 0,105 | 0,87 | 159 | 206 nghìn |
  | Bỏ P3 (độ lệch 0) | 0,455 | 0,105 | 0,87 | 162 | 213 nghìn |
  | Thêm P5 + OCR | 0,497 | 0,056 | 0,87 | 159 | 211 nghìn |
  | Thêm P7 | 0,462 | 0,059 | 0,83 | 156 | 208 nghìn |
  | Bỏ segmentation | 0,504 | 0,421 | 0,87 | 566 | 760 nghìn |

  - P7 gộp 59 → 56 mốc và làm mất một biển thật (recall 0,87 → 0,83): luật gộp khi bị che quá rộng.
  - Val chỉ có 23 vùng → chưa kết luận. Đã xếp 8 biến thể trên test (chia 2 GPU).

## 29/11 (tiếp): hàng đợi chạy xong, bảng ablation và bảng chính

- **[lỗi, đã sửa]** `hub_v3bd_rb2` lần 2 chết vì **hết bộ nhớ GPU** khi backward (thầy + trò trên một card 32 GB, logits đầy đủ L × V, 4,5 GB bị phân mảnh). Lỗi từ vựng đã sửa trước đó không phải nguyên nhân.
  - Sửa (commit f195a8c): ở nhánh chưng cất chỉ chiếu logits trên phần đáp án (`logits_to_keep`), cho cả thầy lẫn trò. CE tính tay, bằng đúng CE kiểu HF (test `tests/test_latent_hub_distill.py`).
  - Sửa luôn lỗi lệch vị trí: logits ở vị trí t dự đoán token t+1; bản cũ so KL ở vị trí nhãn, bỏ sót token đầu của đáp án.
  - Chạy lại với `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` trên GPU1.
- **Tính tất định:** `abl_full_test` cho đúng kết quả của `vlm_perc_text_q4b_test_v3` (IoU 0,4486), `abl_full_val` đúng bằng `vlm_perc_text_q4b_val_v3` (0,4972).
- **[§8, test] Ablation theo perception:** `make_ablation_perception.py` → `ABLATION_PERCEPTION.md` + `ablation_perception.json`. Hiệu ứng = có − không; paired clip bootstrap 2000 lần.

  | Bộ | Kết luận | Bằng chứng chính |
  | --- | --- | --- |
  | P2 phân loại mã | lợi thật | đúng mã +0,185 [+0,018; +0,343]; IoU −0,012 [−0,040; 0] (không giảm có ý nghĩa) |
  | P3 độ lệch 36 frame | lợi thật | IoU +0,033 [+0,011; +0,064] |
  | P3 mốc bắt đầu (điểm đi ngang so với lúc thấy biển) | lợi thật | IoU +0,172 [+0,078; +0,263]; recall 0,84 so với 0,64 |
  | P4 segmentation | lợi thật (chỉ giảm chi phí) | IoU −0,004 [−0,041; +0,050]; kết thúc sớm 0,023 so với 0,049 (CI chứa 0); 406 so với 1.575 lần gọi VLM, −74,8 % token |
  | Gợi ý segmentation trong prompt | lợi thật | IoU +0,033 [+0,002; +0,075]; AUROC 0,834 so với 0,762; token +1,3 % |
  | P5 biển phụ + OCR | không đo được | mọi CI chứa 0; token +1,0 % |
  | P7 giao thông hỗn hợp | không đo được | test trung tính (IoU +0,014 [0; +0,041]); val 0,462 so với 0,497 do gộp nhầm |

  - Độ tin cậy: 0 % bịa id, 0 % không parse được, 0 % abstain ở mọi biến thể; VLM đổi mã của perception 2,8 % (2,2 % khi có P7).
  - Hiệu ứng kết thúc sớm của segmentation thấy rõ trên val (0,056 so với 0,421) nhưng không có ý nghĩa trên test.
  - Thời gian chạy Mask2Former không nằm trong `cost.json`, nên quy tắc không tính phần này.
- **[C4, test] Latent so với văn bản** (`make_tables.py`, T2 / T2b / T5; mọi run đã áp ngưỡng khớp tỉ lệ nền):

  | Kênh | IoU (mean ± sd, 3 seed) | AUROC nút giao |
  | --- | --- | --- |
  | Text | 0,455 ± 0,034 | 0,786 |
  | Text serial2 (khớp thông tin) | 0,473 ± 0,010 | 0,790 |
  | MLP v2 | 0,496 ± 0,033 | 0,775 |
  | Encoder v2 | 0,446 ± 0,015 | 0,783 |
  | v3b | 0,469 ± 0,048 | 0,790 |

  - Paired so với serial2 (đối chứng chính): MLP ΔIoU +0,024 [−0,014; +0,073], ΔAUROC −0,015 [−0,036; −0,000] p = 0,049; encoder −0,027 [−0,068; +0,009] / −0,007; v3b −0,004 / +0,001. Không biến thể latent nào hơn văn bản khớp thông tin.
  - MLP hơn text thường về IoU (+0,041 [+0,021; +0,060]), nhưng không hơn serial2 → phần lợi đến từ việc đưa thông tin perception đầy đủ vào, không phải từ kênh latent.
  - Đối chứng (T5): encoder s0 / s1 / s2 thay token bằng rỗng → ΔAUROC +0,002 / +0,005 / +0,014, mọi CI chứa 0. v3b: bình thường − rỗng = −0,006 [−0,013; −0,001], tức token latent hơi có hại.
  - → **C4 (latent hơn văn bản) không đứng** ở quy mô này: kênh văn bản là đủ. Còn chờ `hub_v3bd_rb2`.
- **[T3, phát hiện]** "Không ASP" cho IoU 0,477, cao hơn bản đầy đủ (0,460). Toàn bộ chênh lệch là **một** biển (`MOVI1586|m3`):
  - nút giao xác nhận J123 nằm 0,88 s sau điểm đi ngang;
  - bộ chọn điểm kết thúc bỏ qua nó (biên 1 s), nhưng `zone.lp` vẫn coi là hợp lệ → abstain `earlier_valid_event_skipped`;
  - không sửa sau khi thấy test (AUDIT B8). Trên dữ liệu này ASP không làm tăng IoU; vai trò của nó là kiểm tra nhất quán và xử lý P.102 / biển không áp cho đường mình.
- **[C4, test] `hub_v3bd_rb2`** (v3b + chưng cất KL từ `hub_serial2_rb2`, 1 seed; chạy xong 04:34, val loss tốt nhất ở epoch 1):
  - IoU 0,492, AUROC 0,793.
  - Paired seed 0 so với serial2: ΔIoU +0,016 [−0,026; +0,073], ΔAUROC −0,009 [−0,035; +0,012]. So với text: −0,003 / +0,001.
  - → Chưng cất cũng không làm latent hơn văn bản. **Kết luận C4 chốt: không đứng; kênh văn bản là đủ ở quy mô này.**
  - Hàng đợi trống, không còn job nào trên server.

## 29/11 (tiếp): đối chiếu lại goal.md và kiểm chứng ontology (PLAN §9, §11, §12)

- **Đối chiếu goal.md** (PLAN §11), theo yêu cầu người dùng:
  - Còn thiếu: perception chưa đều tốt (P5 0,435, OCR CER khoảng 0,6, P7 / P0 / P6 chưa đo); latent chưa làm theo từng bộ; chưa có bảng chi phí; chưa có số so sánh hallucination với VLM đơn; chưa có `RESULTS.md`.
  - Quyết định của người dùng: train lại P5, đo P7 / P0; latent làm từng bộ, **gộp biển chính + biển phụ thành một bộ "biển"** (PLAN §12).
- **Kiểm chứng ontology** (`scripts/ontology_check.py --n 5000 --mutation` → `ONTOLOGY_CHECK.md`, `ontology_check.json`):
  - Bản cài độc lập bằng Python viết theo đặc tả: `src/verdict/ontology/reference.py`. Test: `tests/test_ontology_check.py`.
  - O1: 0 lỗi; 4 ghi chú (DP.133 / DP.135 trỏ tới P.121 / P.126 chưa có mục; họ night_speed_limit chỉ có 1 mã).
  - O2a: 642 tình huống theo path (53/53 mã), 0 sai; 3.315 cặp mã, ASP trùng tham chiếu.
  - O3b: 0/5.000 khác biệt giữa ASP và bản tham chiếu.
  - O3a: mutation mở rộng sang `relations.lp`: **27/27** mutant bị bắt, sau 2 sửa:
    - **[phát hiện] mệnh đề chết:** "override khi biển sau là biển hết cấm" không bao giờ kích hoạt được (biển DP là `marker` → `no_zone` → không là biển sau đang có hiệu lực). Đã bỏ khỏi `relations.lp`; biển hết cấm vẫn kết thúc vùng qua `ends_at` (test L06, L20). Lắp ráp lại `vlm_perc_text_q4b_test_v3` và `hub_enc_rb2_test` với ASP mới: dự đoán **giống hệt**.
    - **[lỗ hổng test]** điều kiện "cùng mã nhưng khác tham số thì không chồng lấp" chưa được kiểm. Đã thêm ca: biển làn R.412a khác làn → bổ sung, cùng làn → chồng lấp (`asp/tests/relations/10_...`).
  - O2b: pipeline chỉ đi qua path "kết thúc ở nút giao" (+ mở, không vùng, chồng lấp / bổ sung). DP.134, DP.135, vị trí dừng đỗ, biển cùng họ chỉ được kiểm bằng tình huống. Quan hệ vàng 59/59 khớp quy tắc 28/11.
  - **[phát hiện, chờ Nhân]** 4 vùng vàng kết thúc ở `same_family_sign` (val MOVI1572 m3, s14; test MOVI1586 m1, MOVI1592 m1), trái ontology và quy tắc 28/11. Đã thêm vào `questions_for_human.md`; không tự sửa nhãn.
  - O3c (đối chiếu văn bản luật) cần người.
  - Sửa phụ: `asp_mutation_check.py` giữ nguyên kiểu xuống dòng của file (bản cũ đổi CRLF / LF khi khôi phục).

## 29/11 (tiếp): chất lượng perception (PLAN §11, quyết định của người dùng)

- **[P5 v3]** Hai nguyên nhân của P5 v2 yếu (streetview test 0,435):
  - (1) crop lệch hình dạng: crop train (star092304) cắt sát biển và chữ bên dưới, crop streetview là ảnh cận cảnh cho VLM (rộng ±1,2 bề ngang, thu về 256 px), nên biển phụ nhỏ và lẫn nền;
  - (2) mỗi biển phụ chỉ có 1 crop (18 crop train streetview).

  v3: crop streetview cùng hình dạng với star092304, 5 frame gần nhất cho mỗi biển phụ (lúc train và trung bình xác suất lúc dự đoán), thêm bản làm xấu kiểu dashcam cho mọi crop star092304 ở train / val (`perception_plates.py build_v3 / train_v3`, `plates_v3.json`).

  | Tập | v2 loại / có-không | v3 loại / có-không |
  | --- | --- | --- |
  | star092304 test (363) | 0,945 / 0,970 | 0,953 / 0,967 |
  | streetview test (46 biển phụ) | 0,435 / 0,848 | **0,674** / 0,826 |

  - Lỗi còn lại: S.508 → S.505a 4, S.509 → none 4, none → S.509 3. Chưa đạt tiêu chí ≥ 0,7 (thiếu 1–2 biển phụ). 43 / 111 biển phụ đã duyệt không ghép được với sự kiện perception, như v2.
  - Pipeline: `plate_info` dùng crop v3 khi trọng số là `plates_v3`; nhánh v2 giữ lại để tái tạo run cũ. Ablation chạy lại: `abl_plates3_{val,test}`.
- **[P7] Kiểm theo nhiệm vụ** (`perception_quality.py p7_merge`): 14 lần nối mảnh biển "bị xe che": 3 đúng, **4 nhầm** (nối hai biển vàng khác nhau), 7 không kiểm được. Biển vàng mất sau khi nối: train 81 → 80, val 33 → 31, test 70 → 70. → luật nối của P7 có hại; khớp với ablation.
- **[P7, P0] Mẫu 40 frame** (ngẫu nhiên phân tầng 50/50 theo cờ vạch qua đường của P0, seed 0; agent đếm trước khi xem output; `labels/perception_check/sample_labels.json`, `sample_scores.json`):
  - P7 xe máy: P7 đếm được 113 / 207 → recall theo số lượng **0,55**, precision 1,00 (model COCO, không fine-tune, bỏ sót xe máy trong dòng xe dày).
  - P7 ô tô / buýt / tải: recall 0,88, precision 0,90.
  - P0 vạch qua đường ở vùng gần: precision 0,90, recall 1,00 (trên mẫu phân tầng).
  - Ứng viên nút giao P4 (vạch qua đường HOẶC mở một bên): recall 1,00, precision 0,56 với frame có nút giao. Riêng "mở một bên": 0,46 / 0,43; luật chặt "mở cả hai bên" chỉ bắt 1 / 14.
  - Hạn chế: một người đếm (agent), số xe trong dòng xe dày sai khoảng ±2.
- **[P5 v3, ablation]** `abl_plates3_test`: vẫn "không đo được" (mọi CI chứa 0; token +1,0 %), giống v2. Lý do: các metric trong bảng (vùng, áp cho đường mình, mã) không phụ thuộc loại biển phụ. Giá trị của P5 chỉ hiện ở metric khung giờ / loại xe, mà paper chưa chấm. Ghi là hạn chế.
- **[§12 G1, bộ biển = biển chính + biển phụ]** (`latent_gates.py plate_feats / g1` → `latent_g1.json`; train 115 = train + RoadBuddy, val 43, test 93):
  - Áp cho đường mình (BA): văn bản 0,964 / văn bản + thô 1,000 trên val; hiệu +0,036 [0,000; +0,083] → **không qua** (CI chạm 0, cận biên); test 0,916 / 0,930.
  - Đúng mã: 0,767 / 0,721; hiệu −0,047 [−0,125; 0,000] → **không qua** (thô còn kém hơn); test 0,774 / 0,753.
  - → Bộ biển không cần latent: xác suất P2 + hình học + xác suất loại P5 (đều có trong văn bản) đã chứa gần hết thông tin.
- **[§12 kết luận latent theo từng bộ]**
  - Biển (+ biển phụ): không qua G1 → văn bản.
  - Nút giao: văn bản serial2 đã chứa đủ bảng 9 × 18 (thông tin như nhau). Adapter v3b đã train 3 seed + chưng cất: không qua G2 (token rỗng ≥ bình thường) và G3 → văn bản.
  - Giao thông (P7): chưa có mục tiêu có nhãn cho G1, và bản thân P7 yếu (xe máy recall 0,55, luật nối có hại) → không làm latent; cần sửa P7 trước.
  - Điểm đi ngang (P3): một số → văn bản.
  - → **Không bộ nào qua cổng, nên không có gì để gắn dần.** Kết luận C4 giữ: ở quy mô này kênh văn bản là đủ, và lý do đã được kiểm theo từng bộ.
- **[chi phí, đo 29/11]** `perception_timing.py` (200 frame MOVI1580, đúng cấu hình pipeline): P0 0,0257 s / frame (bước 10) → 220 s trên test; P1 0,0107 s / frame (bước 2) → 458 s; P7 0,0202 s / frame → 864 s; P2 / P5 khoảng 0,004 s / crop. Test = 19 clip, **57,2 phút** (bản nháp bảng chi phí ghi nhầm 32 phút, đã sửa).
  - Tổng VERDICT (không P7) khoảng **703 s** GPU, so với VLM đơn 4B 218 s và 27B 464 s → **claim "rẻ hơn" chỉ đúng phía VLM** (3,2 lần ít token, 4B thay vì 27B), không đúng tổng thời gian khi perception chạy tuần tự từng ảnh. `COST_HALLUCINATION.md`.
- **[T6] Kiểm định paired cho các claim** (`make_tables.py`):
  - Ontology ở VLM đơn: IoU +0,047 / +0,042 / +0,061 (chỉ 27B có CI không chứa 0), nhưng kết thúc sớm tăng (4B +0,545, 27B +0,444).
  - 4B + perception so với 4B đơn: IoU +0,390 [+0,303; +0,492].
  - 4B + perception so với 27B đơn: IoU +0,355 [+0,250; +0,462].
  - So với Perception + luật: IoU −0,066 (không khác), kết thúc sớm −0,263, đúng "áp cho đường mình" +0,188.
- **`RESULTS.md`**: bảng claim đứng / không đứng, ablation, chất lượng perception, hạn chế.

## 29/11 (tiếp): push và phân tích độ nhạy biên 1 s

- **Push** (người dùng cho phép): 83 commit lên `origin/main` (30184b8..4103eb1). Đã kiểm trước: tác giả đều là Pigeon102, không có dòng co-author, không có `.env` / `kaggle.json`, không đụng `docs/design/M1_dac_ta.md`. Bộ 103 biển `needs_human` (trong `labels/streetview_v3/annotations/*.json`) và `questions_for_human.md` giờ đã có trên GitHub cho Nhân.
- **[AUDIT B8, độ nhạy, làm sau khi đã thấy test]** Thêm `--end_margin` cho runner (mặc định 1,0 = mọi run đã báo) và bảng T7 (`make_tables.py`):
  - Lắp ráp lại 16 run VLM với biên 0 s: 0 abstain "bỏ qua sự kiện sớm hơn" (trước đó 1–2 mỗi run); Zone IoU đổi ≤ 0,001.
  - Perception + luật: chạy lại với biên 1 s thì **dự đoán giống hệt** run cũ (`perc_rules_cls_test_m1`). Với biên 0 s: 0,515 → 0,525, abstain 8 → 0.
  - → Kết luận không đổi. Chênh lệch "không ASP" ở T3 là do bản đó vô tình chọn nút giao kế tiếp; với biên 0 s, biển đó kết thúc ở nút giao sai.
- **T3** giờ lấy hệ chính (kênh văn bản zero-shot, `vlm_perc_text_q4b_test_v3`) làm gốc, vì latent không được giữ (C4).
- Bỏ: seed v3bd (không cần cho kết luận). Để sau: mục 5 (đối chiếu luật cho P.130, P.131a, P.127, P.102), chờ người dùng / Nhân.

## 29/11 (tiếp): thứ bậc metric, T8, latent v4, xe vi phạm

- **Người dùng:** (1) "xét cả xe vi phạm, nhận diện xe"; (2) "metric đã chốt thì làm theo; đo từng phần rồi metric cuối". → PLAN §13: thứ bậc ba tầng (từng perception → từng bước suy luận → metric cuối = Zone IoU đầu–cuối, kèm tỉ lệ vùng sai) + kế hoạch bài toán xe vi phạm (cần nhãn, P7 tốt hơn, bộ phát hiện xe đứng yên).
- **[T8] Metric từng bước còn thiếu của METRICS.md** (`make_tables.py`, test):
  - **Quan hệ** (17 cặp vàng, 10 cặp có cả hai biển được ghép): zero-shot 5 / 10, Perception + luật 1 / 10, MLP 2 / 10, các run LoRA khác 5 / 10.
    - Lỗi không đến từ ASP: 3 cặp nhầm mã P.130 ↔ P.131a, 1 cặp đảo thứ tự điểm đi ngang, 1 cặp trùng điểm đi ngang.
    - Khi cả hai mã đúng: 2 / 4 (2 cặp còn lại là đảo thứ tự / trùng thời điểm).
  - **Loại biển phụ đầu–cuối** (trường `plate` của form biển, 27 biển phụ đã duyệt có biển chính được ghép): zero-shot 6 / 27 = 0,22; + P5 v3 5 / 27 = 0,19. Run LoRA không hỏi biển phụ.
    - → VLM chưa dùng được gợi ý P5 (P5 v3 đúng 0,674 khi đứng riêng); ghi là phát hiện.
  - **AURC:** 0,19–0,40 tuỳ run (zero-shot 0,277, Perception + luật 0,237).
- **Latent v4** (`LATENT_V4_RESEARCH.md`, `latent_v4.py`): cổng R1 cho 4 câu hỏi (nút giao, áp cho đường mình, mã, cùng một biển hay không); đang chạy.
- **[P7 v2, fine-tune, thất bại → không dùng]** YOLO11-m fine-tune trên "Mean of transportation" v16 (CC BY 4.0, 1.646 ảnh camera giao thông TP.HCM; Kaggle khoakait/transportation-in-ho-chi-minh-city), đóng băng 10 tầng đầu, 60 epoch, chọn theo val của bộ đó (`perception_vehicles_ft.py`, `vehicles_ft*.json`).
  - Test của chính bộ đó: mAP50 0,601 (xe máy 0,406, ô tô 0,493).
  - Trên 40 frame streetview đếm tay (cùng ảnh 960 × 540, conf 0,25, imgsz 960):

    | Model | Xe máy recall / precision | Ô tô recall / precision |
    | --- | --- | --- |
    | COCO | 0,686 / 0,979 | 0,936 / 0,811 |
    | Fine-tune | 0,058 / 1,00 | 0,692 / 0,923 |

  - → Lệch góc nhìn (camera trên cao so với dashcam), nhãn xe máy của bộ đó kém. **Giữ COCO.**
  - Phát hiện phụ: không qua ByteTrack, recall xe máy là 0,69, so với 0,55 khi đếm qua track → tracker làm rơi xe. Không chỉnh ngưỡng trên chính mẫu 40 frame (đó là tập đánh giá).
  - Không có bộ công khai dashcam VN (CCTV Đà Nẵng chỉ cấp theo yêu cầu; Roboflow cần đăng nhập) → muốn P7 tốt hơn cần gán box trên streetview.
- **[Nhãn vi phạm]** Agent Sonnet đề xuất xong 77 vùng (`labels/violations/proposals.json`): 22 có, 25 không, 30 chưa chắc. Có 5 vùng lệch bên đường (MOVI1584, MOVI1589) và 1 vùng thiếu `side`. Đã thêm vào `questions_for_human.md`; chờ Nhân duyệt trước khi chấm test.
- **[R1 v4, 3 câu hỏi]** (`latent_v4_r1_all`, CV 5 fold theo clip trên train + val, test chỉ tham khảo):
  - nút giao: AUROC 0,872 → bối cảnh viết tay 0,874 / bước quan hệ 0,884, hiệu +0,012 [−0,027; +0,061];
  - áp cho đường mình: 0,959 → 0,953 / 0,988, +0,029 [−0,008; +0,077];
  - mã: 0,781 → 0,766 / 0,781.
  - **Chưa câu nào qua.** Câu "cùng một biển hay không" đang chạy lại (lần đầu lỗi trước khi ghi file).
- **[R1 v4, câu 4 "cùng một biển hay không"]** 60 cặp (38 khác / 22 cùng), 18 clip:
  - chỉ cặp mốc: AUROC 0,636;
  - thêm bối cảnh viết tay: 0,690, hiệu +0,054 [−0,015; +0,131];
  - **bước quan hệ v4: 0,903, hiệu +0,267 [+0,091; +0,408] → QUA R1** (câu duy nhất qua).
  - Test chỉ tham khảo (43 cặp): 0,813 / 0,872 / 0,828, nên phần hơn trên test nhỏ hơn nhiều so với CV.
  - Câu này hiện do luật nối của P7 xử lý (3 đúng / 4 nhầm), không phải câu hỏi cho VLM. Bước tiếp theo là quyết định đường đi (xem tin nhắn cho người dùng).
- **[v4 (A): bộ "cùng một biển?" làm bộ nối mốc]** (`latent_v4.py merge_eval` → `LATENT_V4_MERGE.md`; train trên mọi cặp có nhãn của train + val, ngưỡng 0,5 đặt trước; lắp ráp lại câu trả lời đã lưu của hệ chính trên test).
  - 62 cặp, 33 có nhãn; AUROC logistic 0,865, bước quan hệ 0,830.

  | Biến thể | Zone IoU | Recall | Precision | Δ IoU |
  | --- | --- | --- | --- | --- |
  | Không nối | 0,449 | 0,836 | 0,447 | — |
  | Logistic | 0,421 | 0,782 | 0,558 | −0,028 [−0,079; +0,021] |
  | Quan hệ v4 | 0,405 | 0,746 | 0,631 | −0,044 [−0,109; +0,020] |
  | **Nhãn vàng (trần)** | **0,392** | 0,764 | 0,500 | −0,056 [−0,123; +0,016] |

  - → Nối làm tăng precision nhưng giảm recall: điểm đi ngang sau khi nối trượt khỏi cổng ±5 s, và mốc trùng vốn đang "bù" cho nhau. Ngay cả nối đúng tuyệt đối cũng không giúp Zone IoU.
  - Nhãn "cùng một biển" lấy theo biển vàng gần nhất, nên có thể gộp hai biển khác nhau trên cùng cột (P.130 / P.131a chung họ).
  - **Quyết định: không làm (B)** (câu hỏi VLM mới), vì trả lời đúng câu này không cải thiện metric cuối. Latent v4 dừng ở đây; kết luận C4 không đổi.

## 29/11 (tiếp): so sánh với paper khác: chỉ khi chạy được baseline của chính họ

- **Người dùng:** so sánh với paper khác phải dùng chính baseline của họ chạy thử trên bài này; không chạy được thì không đưa vào.
- **Kiểm tra:**
  - **MapDR / RuleVLM** (ModelScope MIV-XJTU/RuleVLM, CC BY-NC-SA 4.0): có adapter + `evaluate.py`. Nhưng đầu vào bắt buộc gồm:
    - ảnh biển đã cắt;
    - ảnh nhìn trước có **đường tâm làn chiếu từ HD map** (cần bản đồ vector + hiệu chỉnh camera);
    - token đường tâm làn qua MEE.

    Prompt tiếng Trung, đầu ra theo lược đồ luật làn của MapDR, không có phạm vi. Dữ liệu dashcam không có HD map → không chạy được nguyên bản. VLE-MEE không có trọng số công khai.
  - **DriveReg** (arXiv 2410.04759): repo `Vickycth/driving-with-regulation` chỉ có README rỗng → không có code.
  - → **Không có hàng "paper khác" nào trong bảng.**
- **Hai bản cài theo ý tưởng** đổi thành ablation của chính hệ (không gắn tên paper):
  - `make_extent_ablation.py` (độ dài hằng số, trước gọi là "kiểu MapDR") → `EXTENT_ABLATION.md`, run `const_extent_test`;
  - `run_llm_end_ablation.py` (VLM tự quyết điểm kết thúc theo luật truy xuất, không ASP; trước gọi là "kiểu DriveReg") → run `llm_end_q4b_test`.
  - T10 = ablation "điểm kết thúc được quyết định thế nào".
- **Khác:** VLM + perception với 9B 0,449, 27B 0,424 (4B 0,449); chưa áp ngưỡng / chấm Gemma, Idefics (đang chạy).

## 29/11 (tối): 5 model, ablation điểm kết thúc, đẩy kết quả

- **Model mới:** Qwen3.5-9B + perception, Qwen3.8-27B + perception (`--max_num_seqs 8`); Gemma-4-E4B (google/gemma-4-E4B-it, Apache-2.0) VLM đơn × 2 + perception; Idefics3-8B (HuggingFaceM4/Idefics3-8B-Llama3, Apache-2.0, `--max_model_len 8192`, ảnh không cắt `longest_edge 364`) VLM đơn × 2 + perception. Ngưỡng nút giao khớp tỉ lệ nền của train.
- **T9** (thí nghiệm 2 theo model), Zone IoU VLM đơn có ontology → + perception:

  | Model | VLM đơn | + perception | Δ |
  | --- | --- | --- | --- |
  | Qwen 4B | 0,059 | 0,449 | +0,390 |
  | Qwen 9B | 0,074 | 0,449 | +0,376 |
  | Qwen 27B | 0,093 | 0,424 | +0,331 |
  | Gemma-4-E4B | 0,000 | 0,498 | +0,498 |
  | Idefics3-8B | 0,000 | 0,015 | +0,015 (không có ý nghĩa) |

- **[parser]** Idefics3 trả lời bằng dict kiểu Python → thêm phương án dự phòng `ast.literal_eval` (+ `null` / `true` / `false`) vào `vlm_window.parse_json`, áp cho mọi model (test mới). Kiểm bằng `replay_vlm_window.py --check`: 10 run VLM đơn dựng lại **giống hệt**. Chỉ run Idefics3 + perception đổi: đọc được 1 → 86 / 145, nhưng 82 / 86 nói "không áp" → IoU 0,015. Bản cũ lưu ở `preds_before_literal_parser.json`.
- **T10, ablation điểm kết thúc** (cùng perception, cùng câu trả lời VLM):
  - VLM tự quyết theo luật truy xuất từ ontology: **0,018** (chọn "open" 81 / 94 lần, lý do sai luật như "chưa gặp DP.135");
  - độ dài hằng số: 0,412 (trong ±3 s 0,114, sớm 0,386);
  - luật cứng không ASP: 0,465;
  - VERDICT: 0,449 (trong ±3 s 0,535, sớm 0,023).
- **So sánh với paper khác: không đưa vào** (không chạy được baseline của họ: RuleVLM cần HD map, DriveReg không có code). `RESULTS.md` §1b.
- **Đẩy kết quả:** `export_runs.py` → `experiments/verdict/runs/` (mọi run: dự đoán, metric, cấu hình, câu trả lời thô).

## 30/11: thêm model, ablation đầu vào, lỗi script tải và kiểm tra lại toàn bộ

- **Model:**
  - LLaVA-OneVision-7B (llava-hf/llava-onevision-qwen2-7b-ov-hf, Apache-2.0): + perception 0,458. VLM đơn lỗi 2 lần (66.718 token > 32.768; `image_grid_pinpoints` dạng list không hash được trong vLLM) → chạy lại với `--max_frames 12`.
  - InternVL3.5-8B (OpenGVLab/InternVL3_5-8B-HF, Apache-2.0): đang tải / chạy (VLM đơn với `crop_to_patches: false`).
  - Qwen 27B đã kiểm: `unsloth/Qwen3.8-27B-NVFP4`, base model Qwen/Qwen3.8-27B (64 tầng, có thị giác), lượng tử hoá NVFP4.
- **T11, ablation đầu vào** (4B):
  - bỏ luật ontology khỏi prompt: IoU 0,217, BA 0,587;
  - bỏ ảnh: IoU 0,427, AUROC nút giao 0,678, sớm 0,222.
- **Idefics3 ảnh 728 px:** đọc được 7 / 145, IoU 0. → lỗi do model, không do cấu hình 364 px.
- **[LỖI, đã sửa] `fetch_runs.py`** tạo file 0 byte khi file không có trên server (515 file rỗng, một phần đã lên GitHub trong `runs/`), và có thể ghi đè `preds.json` đã áp ngưỡng ở máy.
  - Sửa: kiểm tra file trên server trước khi tải; không tải đè `preds.json` / `thr.json` nếu đã áp ngưỡng ở máy.
  - Xoá mọi file rỗng.
  - **Kiểm lại:** áp lại ngưỡng khớp tỉ lệ nền cho 42 run test + 26 run val, so với `preds.json` hiện có → **khớp tuyệt đối, không run nào bị ghi đè**.
- **Script kiểm tra mới** `verify_results.py` (chạy trước mỗi lần push): run trong bảng tồn tại, ngưỡng đúng giao thức, Zone IoU bảng = `score.py`, tài liệu không nhắc run không tồn tại.
- **[30/11, đợt 2]** Zone IoU test:
  - LLaVA-OneVision-7B đơn (12 frame): không / có ontology 0,036 / 0,029 (báo biển ở 210 / 210 cửa sổ, 795 biển → bịa nhiều).
  - InternVL3.5-8B đơn: 0,000 / 0,000 (JSON hợp lệ 100 %, nhưng chỉ 5 / 210 cửa sổ có biển → quá dè dặt).
  - InternVL3.5-8B + perception: 0,394 (BA 0,952, AUROC 0,743).
  - T9: perception giúp 6 / 7 model (trừ Idefics3).
  - `verify_results.py` sửa: tên nhãn hàng T5 (tiền tố run) không bị tính là run thiếu. Kiểm: 35 / 35 giá trị khớp `score.py`, OK.

## 30/11: áp nhãn duyệt vòng 4, sửa lỗi chấm `drop_ignored`, chấm lại toàn bộ

- **Áp `labels/streetview_v3/inventory_decisions.csv`** (người dùng: áp cả quyết định người + claude-visual, ghi nguồn), script `scripts/streetview_apply_review_decisions.py` (idempotent):
  - keep 34 (30 claude-visual, 4 người), alt 5, other 26 (người), not_sign 9 (người), duplicate 1; 28 chưa giải quyết giữ nguyên;
  - mỗi mục có `review_round4` (nguồn, mã cũ). Diff chỉ gồm các mục đổi (34 file).
  - Nhãn vàng: train 52 → 51 vùng; test 55 vùng (1 vùng vào, 1 vùng ra, 2 vùng đổi mã), không vùng 25 → 24; quan hệ vàng 59 → 58.
- **[LỖI CHẤM, đã sửa]** `score.drop_ignored` xoá mọi dự đoán gần một mục bị loại cùng họ, **trước khi ghép cặp**, kể cả khi dự đoán đó trùng một biển vàng hợp lệ.
  - Phát hiện khi vòng 4 đánh dấu "trùng" đúng tại thời điểm của biển thật (MOVI1584 r1 / r2, MOVI1581 m2, MOVI1582 s6: dự đoán đúng bị xoá → IoU 0).
  - Sửa: chỉ xoá dự đoán không nằm trên biển vàng hợp lệ nào (`keep` = vùng + không vùng), ở `score.py` và `make_tables.evaluate`.
  - **Lỗi có từ trước:** với nhãn cũ, hệ chính đúng ra là 0,497 (đã báo 0,449). Mọi phương pháp có perception tăng khoảng 0,05; VLM đơn gần như không đổi.
  - Chấm lại 100 run (`score.py`), sinh lại mọi bảng; `verify_results.py` OK (36 / 36).
- **Số chính mới** (test): VERDICT 0,496 [0,399; 0,604]; Perception + luật 0,560; Qwen 9B / 27B + perception 0,511 / 0,483; Gemma 0,544; LLaVA-OV 0,515; InternVL3.5 0,455; Idefics3 0,000 (dự đoán "không áp" trên mốc trùng nay được ghép); LoRA văn bản 0,511, văn bản cùng lượng thông tin 0,531; latent MLP 0,550, encoder 0,504, v3b 0,520, v3bd 0,554.
- **Kết luận thay đổi duy nhất:** ablation "bỏ ảnh" không còn khác có ý nghĩa về IoU (0,454, −0,042 [−0,150; +0,041]); vẫn khác rõ về nút giao (AUROC 0,844 → 0,687, sớm 0,022 → 0,229).
- **T10:** độ dài hằng số giờ là 16,8 s (trung vị 51 vùng train mới); nhãn bảng đọc W từ kết quả, không gõ cứng.
- **[30/11, thí nghiệm nhóm B]**
  - T11 trên Gemma-4-E4B: bỏ luật 0,482 (−0,062, không có ý nghĩa), bỏ ảnh 0,419 (−0,126 [−0,270; +0,005]); AUROC nút giao 0,811 → 0,685 / 0,682. → C2e chỉ đứng cho Qwen 4B; C3f đứng cho nút giao trên cả 2 model.
  - T12: VLM đơn 4B ảnh 1280 × 720 (16 frame, 1 fps) 0,059 so với 0,058 → độ phân giải không phải nguyên nhân. Bản bật thinking (tối đa 6.144 token) đang chạy: 2 / 14 cửa sổ đầu ra được JSON (phần suy nghĩ dùng hết token).
  - `make_error_analysis.py` → `ERROR_ANALYSIS.md`: VERDICT sai chủ yếu kết thúc muộn (19 / 55), Perception + luật sai chủ yếu kết thúc sớm (13 / 55).
  - `make_figures.py` → `figures/` (3 hình, bảng màu dataviz đã kiểm định; đã sửa chú giải màu của hình 3).
  - `latent_v4.py merge_eval` chấm lại: 0,482 / 0,466 / 0,454 (logistic / quan hệ / nhãn vàng) so với 0,496 → kết luận không đổi.
- **[30/11] Độ nhạy theo ngưỡng** (`threshold_sensitivity.py` → `THRESHOLD_SENSITIVITY.md`; lắp ráp lại, không gọi model):
  - Ngưỡng cố định 0,5: VERDICT 0,018 (zero-shot hiếm khi > 0,5), 27B 0,596 → một ngưỡng chung không dùng được.
  - Perception + VLM ≥ 0,349 ở mọi tỉ lệ 0,15–0,30 và ngưỡng chọn trên val, so với VLM đơn ≤ 0,093 → kết luận chính vững.
  - Thứ tự 4B / 9B / 27B đổi theo ngưỡng → hạ claim "model lớn không giúp" thành "không kết luận được" (RESULTS C3b').
  - VERDICT với ngưỡng chọn trên val: 0,546 (giao thức 0,496); báo song song.
  - AUDIT B4 cập nhật.
- **[30/11] T12, VLM đơn bật thinking** (`vlm_alone_onto_q4b_think_test`, Qwen3.5-4B có ontology, `--thinking --max_tokens 6144`):
  - Zone IoU 0,002, recall 0,018 (mặc định 0,058 / 0,273).
  - 57 / 210 cửa sổ đóng `</think>`, 153 cửa sổ hết token khi đang suy nghĩ; đọc được 24 / 210; trung bình 33 s và khoảng 15.500 ký tự mỗi cửa sổ; chỉ 2 cửa sổ báo có biển.
  - → suy luận dài hơn không cứu được VLM đơn (RESULTS C3h). Hạn chế: giới hạn 6.144 token (nâng lên thì chi phí còn cao hơn, vốn đã khoảng 16 lần bản thường).
  - Hàng đợi trống, không còn run nào.
- **[30/11] Bản nháp paper IEEE** (`docs/paper/verdict_ieee/`, theo bố cục bài 2311.17948: dataset + baseline; 4 RQ):
  - `main.tex` + `refs.bib`; hình tiếng Anh sinh bằng `make_figures.py --lang en` → `figures/en/*.pdf` (bản tiếng Việt không đổi).
  - Trích dẫn: 19 mục arXiv được kiểm trên trang gốc (tác giả, tiêu đề); mục chưa kiểm lại nơi đăng ghi `% CHECK` trong `refs.bib`.
  - Chạy lại `verdict_data_stats.py`: `data_stats.json` còn số trước vòng 4 → nay train / val / test 51 / 23 / 55 vùng, 233 quy định trong phạm vi, 181,2 phút. Sửa số cũ trong README, DESIGN, PLAN (quan hệ 46 / 12, không phải 45 / 14).
  - `make_cost_table.py`: câu "Zone IoU 0,449" gõ cứng → đọc từ run (0,496); bảng thời gian job chỉ lấy đúng cấu hình mặc định (không lẫn thinking / ảnh lớn / model khác).
  - Chưa biên dịch PDF trên máy (không có TeX); số trang ước lượng khoảng 7 trang (4.100 từ + 9 hình / bảng).
- **[30/11] Viết lại paper theo góp ý** (văn xuôi kiểu 2311.17948, bảng bỏ CI, chỉ đánh dấu † khi hiệu có ý nghĩa; phần chi tiết chuyển xuống Appendix A–G):
  - Hình từ video thật (MOVI1585, test, vùng r2 / s2 P.131a): `make_paper_scenes.py` (server: frame, Mask2Former, YOLO26-M, P2; chạy CPU khi GPU bận) → `results/verdict/paper_scenes/MOVI1585/`; `make_paper_figures.py` tô mặt đường (mask P0) ở frame mà luật đang có hiệu lực → `docs/paper/verdict_ieee/figures/`.
  - Cảnh: vùng vàng f747–f1255; VERDICT f709–f1300 (J81, trễ 1,8 s); Perception + luật kết thúc ở J80 f1151 (vạch qua đường giữa dãy, VLM cho P = 0,12 < 0,27); VLM đơn 27B không ra vùng. ASP thật: `relation(s24,s25,overlap)`, `zone_end_event(s24,j81)`.
  - Bảng chính: điền đúng "trong ±3 s" cho 9B 0,500, 27B 0,449, LLaVA 0,458, InternVL 0,417 (trước để trống); hàng "bắt đầu từ lúc thấy biển" dùng run `abl_first_test` 0,298.
  - Thinking cho mọi model có chế độ này (Qwen 4B / 9B / 27B, Gemma-4-E4B; có và không ontology): 7 run đang trong hàng đợi GPU 0 / 1. InternVL3.5, LLaVA-OV, Idefics3 không có công tắc thinking.
  - O3c: Nhân đã đánh dấu `verified: true` 5 mã (commit b2cb66f); `ontology_check.py` đọc cờ này thay vì dòng gõ cứng → O3c đạt. 77 test pass.
- **[30/11] Áp lượt duyệt cuối của Nhân** (`scripts/streetview_apply_checks.py`, idempotent; chạy lần 2 không đổi gì):
  - review_28: 10 / 28 mục `ok` (6 trùng, 4 đổi mã: MOVI1540 s4 P.124b, MOVI1555 s3 P.107a, MOVI1556 s4 / s6 P.104); 18 mục skip / unsure giữ nguyên.
  - Biển chỉ VLM đơn báo: L5, L9, L21 thêm (P.102, không áp; L9 "không áp" lấy từ ghi chú, cột để trống). L14, L15/16, L19, L20 trùng nhãn đã có (cùng mã, lệch điểm đi ngang ≤ 43 frame) → không thêm, chỉ điền bên đường cho MOVI1587 r3.
  - Điểm đi ngang MOVI1544 r1 569, MOVI1555 n3 3553; MOVI1595 r3 áp = yes (thành vùng test mới).
  - Điểm kết thúc: MOVI1586 m1 → MOVI1586 f3334 (Nhân). MOVI1572 m3 / s14 → MOVI1573 f2775, MOVI1592 m1 → MOVI1593 f3040: Nhân ghi "vẫn mở" (chưa tới nút giao lúc gặp biển cùng họ); chuỗi clip liên tục nên không bị cắt; biển sau là chồng lấp nên hai vùng kết thúc ở cùng nút giao đầu tiên (QCVN 26.8) = điểm kết thúc đã gán của biển sau.
  - MOVI1585 s10 = trùng m3 (relations_check, Nhân).
  - Vi phạm: `violations_review_sheet.py apply` → 77 vùng, yes 3 / no 69 / unsure 5 → không đủ để đánh giá bộ phát hiện.
  - Sinh lại: data_stats (test 53 vùng, 26 biển không vùng; train 50), gold_relations (62: 49 / 13; test 20), mọi bảng; chấm lại 106 run bằng `score.py`; `verify_results.py` OK (42 / 42).
  - Số chính: VERDICT 0,496 → 0,524; Perception + luật 0,560 → 0,590; 27B đơn 0,093 → 0,097; MLP latent 0,550 → 0,580 (vs gói văn bản +0,035 có ý nghĩa, vs khớp thông tin +0,020 không). Mọi kết luận giữ nguyên.
  - Độ phủ ứng viên nút giao ±3 s trên test 1,00 → 0,96 (49 / 51) vì 4 điểm kết thúc dời; paper sửa "every" → "nearly every".
  - `threshold_sensitivity.py`: câu kết luận cũ lấy min cả cột ngưỡng cố định 0,5 (0,021) mà vẫn ghi "không phụ thuộc ngưỡng" → sửa: min trên các tỉ lệ + chọn trên val (0,370 > 0,097), ngưỡng cố định báo riêng.
- **[30/11] Hàng đợi GPU:** dừng 27B thinking (rc 143), chèn thử token rỗng / xáo cho MLP latent 3 seed lên đầu; 27B thinking chuyển xuống cuối GPU0.
- **[30/11] Thử token rỗng / xáo cho MLP latent** (`hub_mlp_rb2{,_s1,_s2}_test_{null,shuffle}`): Zone IoU thường − rỗng gộp 3 seed +0,029 [−0,052; +0,121] p = 0,47 (seed 0 / 1 +0,043, seed 2 +0,001); rỗng và xáo cho IoU như nhau; AUROC nút giao không đổi; 3 / 6 / 8 trên 145 câu trả lời form biển đổi khi thay token rỗng. Encoder gộp 3 seed +0,005 [−0,009; +0,018]. → MLP dùng token một chút, không có ý nghĩa thống kê. Paper RQ4 cập nhật.
- **[30/11] Thinking, không ontology:** 4B 0,000 (recall 0; −0,012 [−0,033; −0,000] p = 0,022 so với trả lời thẳng); Gemma-4-E4B 0,000 (recall 0,189 so với 0,094; IoU như bản thường). Bảng VI paper điền 2 ô.
- **[30/11] Độ đồng thuận (IAA), Nhựt gán lần hai 30 mục mù** (`labels/streetview_v3/iaa/second_annotator_nhut.csv`, `iaa_results.md`):
  - Mã 22 / 30 (23 / 30 khi gộp P.130 / P.131a); "áp" 22 / 29, kappa −0,06; đi ngang trong 1 s 18 / 22 (median 0,72 s); điểm kết thúc trong 3 s 8 / 19.
  - Tách nguyên nhân (thêm vào `iaa_compute.py`, file của người gán không sửa): "áp" biển có vùng 19 / 20, biển cấm vào 3 / 9 (khác định nghĩa: nhãn vàng "không" khi biển chặn đường xe không đi vào; người gán 2 "có" khi biển quay về xe); điểm kết thúc 8 / 15 khi cả hai cho điểm, 5 mục người gán 2 ghi "vẫn mở" trong khi nhãn vàng có nút giao ngay sau ranh clip; lệch mã chủ yếu ở cột có nhiều biển (box detector không chỉ rõ biển nào). 3 ô trống trong file của người gán (MOVI1573 s2 "áp", MOVI1571 r4 và MOVI1556 s2 mã) để nguyên.
  - Paper: 1 câu ở Annotation + Appendix "Inter-Annotator Agreement" (bảng).
- **[30/11] Font PDF:** Tectonic (XeTeX) không lấy được Times của IEEEtran nên mọi PDF build bằng Tectonic trước đây dùng Latin Modern (sai mẫu, ngắt trang khác: phần chính tràn trang 9). Thêm `\ifXeTeX` + TeX Gyre Termes (bản Times) trong `main.tex`; pdfLaTeX / Overleaf không đổi. Phần chính hết ở trang 8.
- **[30/11] Thinking:** 9B có ontology, 27B có ontology, Gemma có ontology xong. 9B không ontology crash (model viết `...` trong danh sách; bộ đọc dict Python biến thành Ellipsis) → `vlm_window.update` bỏ qua phần tử không phải dict (đếm vào `dropped`), thêm test; dựng lại 4 run cũ giống hệt; chạy lại 9B không ontology trên GPU1.
- **[30/11] Latent cho Gemma-4-E4B** (theo yêu cầu: 4 model không kịp trong 5 giờ, khoảng 34 giờ GPU → chỉ Gemma): `latent_hub.py` đọc model từ `VERDICT_HUB_MODEL` (mặc định Qwen3.5-4B, đường Qwen không đổi); với Gemma dùng token `<unused0..2>` làm placeholder (Gemma-4 E có bảng embedding theo từng tầng trên cả từ vựng, không mở rộng từ vựng), cỡ token đo trên đầu ra embedding (Gemma nhân hệ số trong forward), phần trả lời lấy theo chat template (`<turn|>`), LoRA chỉ trên `language_model`; `infer` lấy model từ config của run. 9 job (MLP latent / văn bản khớp thông tin / văn bản gói VERDICT × 3 seed) xếp sau các run thinking.
- **[30/11] Latent Gemma chạy trên edr-server** (2 × RTX 5090, đĩa còn khoảng 39 GB; mọi thứ trong `~/verdict_tmp`, sẽ xoá khi xong): venv riêng (torch 2.14 cu130, transformers 5.22.2, peft 0.22), model tải vào cache riêng. 6 job (MLP latent, văn bản khớp thông tin × 3 seed) trên edr; 3 job văn bản gói VERDICT ở server chính sau thinking.
  - Lỗi đầu: MLP latent giai đoạn 1 "does not require grad": tokenizer Gemma-4 tách `<unused0>` thành 4 token thường → không có placeholder nào được thay. Sửa: khai báo các `<unusedN>` là token đặc biệt (có sẵn trong từ vựng: id 6–8, từ vựng không đổi, có assert). Kiểm: 3 / 3 placeholder trong prompt. 2 job MLP chạy lại.
- **[30/11] Kết quả latent Gemma-4-E4B** (6 job trên edr-server, 3 job văn bản gói ở server chính; LoRA + log lưu cả ở server chính `results/verdict/hub_*gemma4e4b*`, `server_logs/edr/`): gói văn bản 0,503 ± 0,023, khớp thông tin 0,491 ± 0,031, MLP latent 0,484 ± 0,056. MLP − gói −0,019 [−0,034; −0,002] p = 0,031; MLP − khớp −0,008 [−0,018; +0,006]. → lợi ích MLP trên Qwen4B không lặp lại. Kết thúc sớm khoảng 0,50 ở cả 3 kênh Gemma LoRA (ghi nhận, chưa điều tra).
- **[30/11] edr-server đã dọn:** xoá `~/verdict_tmp` (venv, model, dữ liệu, log), đĩa trống lại 47 GB như trước; không có file mới trong `~/.cache`; không đụng code / môi trường của người khác.
- **[30/11] Thinking đủ 8 cấu hình:** 9B 0,034 → 0,000 (p = 0,065), 0,060 → 0,000 (p < 0,001); 27B 0,038 → 0,002, 0,097 → 0,017 (đều có ý nghĩa); Gemma có ontology 0,000 → 0,011 (không). Paper Bảng VI, đoạn thinking, Bảng V (thêm Gemma), abstract và kết luận cập nhật.
- **[30/11] make_tables:** thêm T2c (latent / văn bản ở model khác: Gemma, Gemma + PLE pad, Qwen 9B, tự bỏ run chưa có) và T12b (thinking 8 cấu hình, hiệu ghép theo clip); số khớp paper Bảng V, VI.
- **[30/11] Gemma latent, cách mới (`VERDICT_PLE_PAD=1`):** tại vị trí placeholder, embedding theo từng tầng (PLE) đặt bằng PLE của token pad, đúng như Gemma xử lý token ảnh / audio của chính nó (trước đó placeholder mang PLE của `<unusedN>` chưa từng được train vào cả 42 tầng). Lưu `ple_pad` trong config của run. Chạy 2 seed MLP trên edr-server; Qwen3.5-9B latent / văn bản 2 seed trên server chính (giảm từ 3 seed theo yêu cầu).
- **[30/11] Latent, 2 seed:** Qwen3.5-9B: gói văn bản 0,519 ± 0,026, khớp thông tin 0,504 ± 0,024, MLP 0,529 ± 0,011 (+0,010 [−0,023; +0,039], +0,025 [−0,014; +0,066], không có ý nghĩa). Gemma-4-E4B MLP với PLE của token pad: 0,523 ± 0,018, hơn gói văn bản +0,034 [+0,013; +0,060], hơn khớp thông tin +0,039 [+0,016; +0,073], hơn MLP cách cũ +0,054 [+0,027; +0,084] (đều có ý nghĩa). → cách chèn token theo đúng cách Gemma chèn token ảnh là quyết định. Paper Bảng V, đoạn RQ4, đoạn "why", kết luận cập nhật; seed 3 (s2) đang chạy cho cả 9B và Gemma-PLE.
- **[30/11] Trang:** bản `main.tex` của Nhân (commit 72c1772) build bằng font Times đã đẩy mục VII + VIII sang trang 9 (vượt 8 trang) trước khi có sửa đổi này; báo nhóm để cắt.
- **[30/11] Gemma MLP latent với PLE của token pad, 3 seed:** 0,556 ± 0,059 (AUROC 0,775); hơn gói văn bản +0,054 [+0,022; +0,087] p = 0,001, hơn văn bản khớp thông tin +0,065 [+0,029; +0,106] p < 0,001. Bảng V cập nhật.
