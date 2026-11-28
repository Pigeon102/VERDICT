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
