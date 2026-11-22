# Roadmap Người B — pipeline và train model M1

> **Lịch sử (22/11/2026):** file này viết khi dự án còn chia M1 / M2 thành hai giai đoạn. Nay vùng hiệu lực và kết luận tuân thủ làm chung. Xem [final/01_proposal.md](final/01_proposal.md) và [final/05_ke_hoach.md](final/05_ke_hoach.md).

Cập nhật: 26/09/2026 · Bản gốc có thể sửa và comment: https://claude.ai/code/artifact/80c6f9db-4f0d-49d4-b6b1-f1e22f1ca40d

## Tóm tắt

Người B dựng pipeline M1 và chạy mọi thí nghiệm trên một server RTX 3090 (24GB), từ tuần 1 (28/09/2026) đến tuần 12. Đích cuối là bảng kết quả X3 (ablation I0–I4 + oracle) và X6 (zone end-to-end + ablation A, C, G, E) trên tập gold D9. Kiến trúc đã chốt trong [`VERDICT_architecture_M1.md`](VERDICT_architecture_M1.md); roadmap này chỉ nói Người B làm gì, theo thứ tự nào, với config khởi đầu nào.

| Mốc | Tuần | Người B cần có |
| --- | --- | --- |
| M0 | 2 | Server chạy ổn, pipeline chạy rỗng end-to-end trên 3 clip ra `zones.json` + trace |
| M1 | 4 | Detector theo mã QCVN (X1) không thấp hơn E1; perception chạy được trên RoadBuddy và own dashcam |
| M2 | 7 | Bảng I0–I4 trên D8; X5 có recall sự kiện; X2 có CER |
| M3 | 9 | Pipeline chạy hết clip dev không lỗi |
| M4 | 10 | Bảng kết quả X3 + X6 trên gold, sinh tự động |

Phụ thuộc vào Người A: ontology v0.1 (tuần 2), v0.5 (tuần 4), video own dashcam D7 (tuần 3), nhãn sự kiện D6 (tuần 4), biển phụ D2 và OCR D3 (tuần 5), episode D8 (tuần 7), gold D9 (tuần 9). Trong lúc chờ, Người B luôn có việc làm được trên RoadBuddy và checkpoint E1.

## Tuần 1: dựng server RTX 3090

Mục tiêu tuần 1 là một server chạy job dài không sợ mất kết quả. Lần trước nhóm mất checkpoint E2 epoch 37 vì server hết hạn, và mất nhiều giờ vì xung đột phiên bản numpy/torch; các bước dưới đây là để không lặp lại.

1. **Hai môi trường conda riêng** (Python 3.10, torch bản chuẩn từ pytorch.org, không dùng bản NGC):
    - `verdict-train`: ultralytics, vietocr, Depth Anything 3, code temporal, clingo.
    - `verdict-mllm`: vLLM, transformers, peft. vLLM tự ghim phiên bản torch của nó, nên để chung môi trường sẽ lặp lại đúng lỗi lần trước.
    - Mỗi môi trường xuất `requirements.lock` và commit vào repo.
2. **Cấu trúc code** trong repo `VERDICT`: `pipeline/stages/` (mỗi stage một lệnh CLI), `pipeline/run.py`, `configs/`, `eval/`, `results/<exp>/<run>/`.
3. **Job tự resume**: `scripts/run_resumable.sh` chạy trong tmux; nếu thấy `last.pt` thì resume, process chết thì khởi động lại (tối đa N lần), mọi thứ ghi log. Checkpoint mỗi epoch.
4. **Đồng bộ ra ngoài**: cron mỗi đêm dùng rclone đẩy `results/` và checkpoint best lên Google Drive (hoặc HF Hub private). Dữ liệu gốc cũng nằm trên Drive, server chỉ giữ bản làm việc.
5. **Theo dõi thí nghiệm**: mỗi run ghi `config.yaml`, `commit.txt`, `metrics.json`; script tổng hợp sinh bảng từ các `metrics.json`. Metric detector dùng lại `scripts/compute_metrics.py` của E1.
6. **Mỗi lúc chỉ một job GPU**: 24GB không đủ để train detector và chạy MLLM cùng lúc; dùng một hàng đợi đơn giản.

Ngân sách VRAM trên 3090 (ước tính, đo lại trong tuần 1):

| Việc | Config | VRAM |
| --- | --- | --- |
| Train YOLO26-M | imgsz 640, batch 16, AMP | ~12–17GB (E1 đo được ~17GB khi tắt AMP) |
| Train YOLO26-M | imgsz 960, batch 6 | ~15GB (đã đo ở E2) |
| VietOCR | inference hoặc fine-tune | < 3GB |
| MLLM 3B | vLLM, bf16 | ~8–10GB |
| MLLM 7B | vLLM, bf16, context ~8k, ít ảnh mỗi gói | ~18–22GB, sát trần |
| LoRA MLLM | 3B bf16, hoặc 7B QLoRA 4-bit | ~12–18GB |
| Model temporal X5 | trên feature đã cache | < 4GB |

Xong tuần 1 khi: hai môi trường cài xong và có lock file; một job test (train YOLO26-M 2 epoch) bị kill giữa chừng tự resume được; cron đồng bộ đã chạy một lần.

## Thứ tự công việc

Tuần 1–2 không cần gì từ Người A; từ tuần 3 mỗi việc mở ra khi dữ liệu tương ứng tới. Tổng GPU ước tính khoảng 60–70 giờ trên 3090, dưới 10 giờ mỗi tuần.

| Tuần | Từ ngày | Việc của Người B | Cần có trước | GPU ước tính |
| --- | --- | --- | --- | --- |
| 1 | 28/09 | Dựng server (mục trên). Tải lại dữ liệu công khai: HF 82 lớp, VNTS, video RoadBuddy | — | ~1 giờ |
| 2 | 05/10 | Pipeline chạy rỗng trên 3 clip. Stage detect + track + chọn crop bằng checkpoint E1 trên RoadBuddy. Smoke test 2–3 MLLM với đầu ra JSON ràng buộc | Ontology v0.1 (cuối tuần) | ~3 giờ |
| 3 | 12/10 | **X1a**: fine-tune detector theo mã QCVN từ checkpoint E1. Chạy detector trên RoadBuddy + D7 để tạo pre-label biển phụ cho A | Class map (v0.1), D1, D7 | ~6 giờ |
| 4 | 19/10 | X1 eval. **X4** tọa độ s. Cache feature frame cho X5. Bộ dựng Scene Observation Graph + gói bằng chứng | Ontology v0.5, D7 | ~4 giờ |
| 5 | 26/10 | **X1b** thêm lớp biển phụ. **X2** VietOCR + grammar. Bắt đầu **X5**. X3 thử I0–I2 trên vài episode | D2, D3, D6 | ~8 giờ |
| 6 | 02/11 | X5 tiếp. X3: prompt, few-shot, ràng buộc đầu ra trên dev | Một phần D8 | ~6 giờ |
| 7 | 09/11 | Xong X5. **X3 chạy đủ I0–I4 + I4-oracle trên D8**, hiệu chỉnh confidence, chọn ngưỡng abstain | D8 | ~10 giờ |
| 8 | 16/11 | X3 LoRA nếu I4 zero-shot chưa đạt. **X6** ghép toàn pipeline trên clip dev, baseline Z0/Z1 | Ontology v1.0 | ~6–10 giờ |
| 9 | 23/11 | Sửa lỗi pipeline trên dev; chuẩn bị `eval/` đọc gold | D9 đóng băng | ~2 giờ |
| 10 | 30/11 | **X3 + X6 trên gold**: I0–I4, ablation A, C, G, E | D9 | ~4 giờ |
| 11 | 07/12 | Viết chương phương pháp và kết quả | — | — |
| 12 | 14/12 | Dự phòng, demo | — | — |

## Perception: X1, X2, X4, X5

Perception không phải chỗ tạo novelty, nên mọi config đều bắt đầu từ thứ đã chạy được ở E1/E2 và chỉ đổi khi số đo báo cần.

### X1 — Detector biển (tuần 3–5)

| | X1a: biển chính theo mã QCVN | X1b: thêm biển phụ `S.5xx` |
| --- | --- | --- |
| Dữ liệu | D1 (HF 82 lớp + VNTS, split cố định do A chia) | D1 + D2 |
| Khởi đầu từ | `e1_yolo26m_best.pt` (Release `checkpoints-v1`), không train lại từ COCO | Checkpoint X1a |
| Config | imgsz 640, batch 16, AMP, epochs 60, patience 7 | Như X1a; thử thêm imgsz 960 batch 6 vì biển phụ nhỏ |
| Metric | mAP50:95, recall biển nhỏ (bằng `compute_metrics.py`), mAP trên ~200 frame own dashcam | Recall biển phụ, độ chính xác ghép biển chính–phụ |
| Xong khi | mAP50:95 ≥ 0,85 trên test công khai | Recall biển phụ đủ cao để X3 có dữ liệu (ngưỡng chốt tuần 5) |

- Nếu ontology ánh xạ 82 lớp sang mã QCVN theo tỉ lệ 1:1 thì X1a chỉ là đổi tên lớp, không cần train lại. Chỉ train khi gộp thêm VNTS hoặc gộp/tách lớp.
- Biển phụ thử trước cách đơn giản nhất: thêm lớp vào cùng detector. Nếu recall thấp thì chuyển sang detector thứ hai (YOLO26-S) chạy trên vùng dưới biển chính, đã phóng to.
- **Tracker + chọn crop**: `model.track(tracker="bytetrack.yaml")`; điểm crop = diện tích box × confidence × độ nét (phương sai Laplacian); giữ top-3 crop mỗi track.
- **Ghép biển chính–phụ** (luật, không học): biển phụ nằm dưới, trùng ≥ 50% theo chiều ngang, khoảng cách dọc < 0,5 × chiều cao biển chính, cùng xuất hiện trong đa số frame của track.
- Đầu ra: `tracks.jsonl`, `sign_groups.jsonl`, `crops/`.

### X2 — OCR biển phụ (tuần 5)

1. Chỉ chạy trên biển phụ loại có chữ (`S.501`, `S.502`, `S.508`, `S.509`); loại hình vẽ lấy thẳng từ lớp detector.
2. Tách dòng: nhị phân hoá (Otsu), chiếu histogram theo chiều ngang, cắt theo khoảng trống.
3. VietOCR pretrained (`vgg_transformer`) trên từng dòng; chạy trên top-3 crop của track rồi vote.
4. Grammar chuẩn hoá bằng regex: khoảng giờ (`6h-22h`, `6:00 - 22:00`), mét (`500m`), tấn, danh sách loại xe. Không khớp grammar thì giá trị là `unknown`.

Metric: CER trên D3 và tỉ lệ chuẩn hoá đúng giá trị. Nếu CER cao hơn ngưỡng chốt ở tuần 5 (đề xuất 10%) thì fine-tune trên D3 + ảnh biển phụ tổng hợp (render chữ lên nền biển, rẻ và không cần gán nhãn). Đầu ra: `ocr.jsonl`.

### X4 — Tọa độ s (tuần 4–5)

Chỉ có video RGB, nên s là ước lượng có kèm độ bất định σ. Thử hai phương án trong tuần 4, giữ phương án ít trôi hơn:

- **A**: visual odometry đơn camera (ví dụ DPVO) cho quỹ đạo tương đối, lấy tỉ lệ thật từ độ sâu metric của Depth Anything 3.
- **B**: tỉ lệ từ mặt đường, giả định camera cao cố định ~1,2–1,5 m.

Vị trí biển trên s = s của frame cuối còn thấy biển + khoảng cách tới biển từ độ sâu. Metric: độ trôi của s trên vài đoạn A đo được khoảng cách trên bản đồ, và độ ổn định của vị trí biển tính từ các frame khác nhau trong cùng track. Đầu ra: `ego_s.csv` (frame, s, σ).

### X5 — Sự kiện kết thúc (tuần 5–7)

Trong 4 loại sự kiện, chỉ **nút giao** cần model riêng; biển hết cấm, R.420/R.421 và biển cùng họ lấy thẳng từ detector X1.

- Feature: một image encoder đóng băng (ví dụ DINOv2-S) chạy 5 fps, cache một lần cho mọi clip.
- Baseline trước: classifier từng frame "đang ở nút giao" + chọn đỉnh. Sau đó mới thử TemporalMaxer hoặc ActionFormer.
- Nhãn: D6 (~300 sự kiện), có loại nút giao (ngã tư lớn / hẻm).
- Metric: recall trong cửa sổ ±1 giây, precision, sai số vị trí (m). **Ưu tiên recall**: MLLM và ASP sẽ loại ứng viên thừa, nhưng không cứu được sự kiện bị bỏ sót.
- Đầu ra: `events.jsonl`.

## Bước cốt lõi X3 và ghép X6

X3 là thí nghiệm quan trọng nhất của M1, nên được chuẩn bị từ tuần 2 dù dữ liệu chính (D8) đến tuần 7 mới đủ. Năm biến thể I0–I4 và biến thể oracle chỉ là các cờ của bộ dựng gói, dùng chung một bộ đánh giá.

### Chọn MLLM (tuần 2)

- Ứng viên: model open-weight 3–8B đọc chữ tốt và nhận nhiều ảnh, ví dụ Qwen2.5-VL 3B/7B, InternVL3 2B/8B. Kiểm tra bản mới nhất lúc chọn.
- Chạy qua vLLM, đầu ra ràng buộc theo `output_schema.json` (guided JSON).
- Tiêu chí trên ~30 gói tự dựng từ RoadBuddy: tỉ lệ JSON hợp lệ, đọc đúng biển và biển phụ, thời gian mỗi gói trên 3090, VRAM. Chọn một model chính và một model dự phòng.

### Bộ dựng gói bằng chứng (tuần 4)

- Mỗi quy định ứng viên (mỗi nhóm biển) một gói, theo `evidence_packet.schema.json`.
- Ảnh: 1 crop biển chính, crop từng biển phụ, tối đa k crop sự kiện.
- Timeline: chỉ giữ sự kiện có loại nằm trong `ends_at` của các họ biển ứng viên, tối đa 5 sự kiện gần nhất.
- Subgraph QCVN: mã biển trong top-k của detector, kèm nghĩa, biển phụ hợp lệ, `ends_at`.

| Biến thể | Cờ bộ dựng gói |
| --- | --- |
| I0 | 8 frame chia đều trong clip, không có khối cấu trúc |
| I1 | + crop biển chính và biển phụ |
| I2 | + OCR đã chuẩn hoá + top-k lớp detector |
| I3 | + timeline trục s |
| I4 | + subgraph QCVN; IR qua validator + ASP |
| I4-oracle | Như I4 nhưng mọi thành phần lấy từ nhãn D8 |

### Prompt và giải mã

- System prompt nói rõ vai trò: đọc và chuyển bằng chứng thành IR, không phán xử; không chắc thì ghi `unknown`.
- Few-shot 2–3 ví dụ lấy từ phần train của D8.
- Chạy chính ở nhiệt độ 0. Để có confidence: lấy 5 mẫu ở nhiệt độ 0,7, confidence mỗi trường = tỉ lệ đồng thuận; hiệu chỉnh trên phần dev của D8 rồi chọn ngưỡng abstain theo đường risk–coverage.

### Metric

- F1 rút quy định theo cách của MapDR: một quy định đúng khi mọi trường chính đúng.
- Accuracy từng trường; độ chính xác của `termination.event`.
- ZoneIoU theo frame và theo s; tỉ lệ IR bị validator loại; ECE; risk–coverage.

### LoRA (tuần 8, chỉ khi cần)

Chỉ làm nếu I4 zero/few-shot dưới ngưỡng chốt ở tuần 7. Train trên phần train của D8 (~200 quy định), 3–5 epoch; model 3B dùng LoRA bf16, model 7B dùng QLoRA 4-bit. Chỉ đánh giá trên dev, không chạm D9.

### X6 — Ghép và ablation (tuần 8–10)

- Tuần 8: chạy toàn pipeline trên clip dev; baseline Z0 (zone = các frame thấy biển) và Z1 (từ biển tới nút giao kế tiếp).
- Ablation dùng lại output đã cache: A (zone theo frame vs theo s), C (MLLM tự ra zone, không IR + ASP), G (IR không qua validator + ASP), E (luôn quyết định vs có abstain).
- Tuần 10: chạy một lần trên D9 qua `eval/`; bảng kết quả sinh tự động từ các `metrics.json`. Không chỉnh gì sau khi đã xem số trên gold.

## Nhận và giao với Người A

Người B chỉ dùng bản ontology đã gắn tag và dataset có `manifest.json`; không tự sửa nhãn hay file build.

| Tuần | Nhận từ A | Giao cho A |
| --- | --- | --- |
| 2 | Ontology v0.1: `class_map.csv` | — |
| 3 | D1 đã chuẩn hoá + split; video D7 (3–5 giờ) | **Pre-label biển phụ** (vùng dưới biển chính) trên RoadBuddy + D7 để A gán D2; ~200 frame own dashcam có pre-label biển chính để A sửa, dùng đánh giá X1 |
| 4 | Ontology v0.5: `output_schema.json`, `evidence_packet.schema.json`, `facts.lp`, rule ASP; nhãn sự kiện D6 | Contact sheet dựng từ clip D7 để A gán D6 (nếu A cần) |
| 5 | D2 (box biển phụ), D3 (~300 crop có chữ) | Crop biển phụ có chữ để A ghi D3 |
| 5–7 | D8 theo từng đợt | Gói bằng chứng dựng từ model cho các episode D8, để A gán đáp án trên đúng gói đó |
| 8 | Ontology v1.0 | Số liệu I0–I4 trên dev để cả hai rà lỗi theo họ biển |
| 9 | D9 đóng băng (chỉ qua `eval/`) | — |
| 10 | — | Bảng kết quả cuối cùng |

Pre-label và gói bằng chứng từ model chỉ dùng cho train/dev. Tuyến đường của D9 không được xuất hiện trong bất kỳ thứ gì Người B dùng để train, chọn prompt hay chọn ngưỡng.

## Rủi ro của Người B

| Rủi ro | Dấu hiệu | Xử lý |
| --- | --- | --- |
| MLLM 7B không vừa 24GB khi gói có nhiều ảnh | vLLM báo thiếu bộ nhớ, hoặc phải giảm context quá nhiều | Giảm số crop mỗi gói, giảm độ phân giải ảnh đưa vào; nếu vẫn không được thì dùng model 3B làm chính |
| Dữ liệu từ A đến trễ | Tuần 3 chưa có D7, tuần 5 chưa có D2 | Làm trước trên RoadBuddy: X1, X2, và X3 mức I0–I2 đều chạy được; nhận gán một phần D2 (không đụng gold) |
| X4 trôi quá nhiều | Độ trôi lớn trên các đoạn đo được | Báo cáo ZoneIoU theo frame song song với theo s; dùng s chỉ cho thứ tự và khoảng cách tương đối trong timeline |
| X5 bỏ sót nút giao nhỏ | Recall thấp ở loại "hẻm" | Hạ ngưỡng để ưu tiên recall; để MLLM + ASP loại ứng viên thừa |
| I4 không hơn I2 | Bảng tuần 7 | Đổi cách biểu diễn timeline (khoảng cách tương đối, gửi crop từng sự kiện); LoRA tuần 8; nếu vẫn không hơn thì báo cáo kết quả âm |
| Xung đột phiên bản thư viện | Import lỗi sau khi cài gói mới | Hai môi trường riêng + lock file; cài gói mới thì thử trong môi trường sao chép trước |
| Mất kết quả khi server gặp sự cố | Job chết, ổ đĩa hỏng | Wrapper tự resume, checkpoint mỗi epoch, đồng bộ mỗi đêm ra Drive/HF |
