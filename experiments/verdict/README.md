# VERDICT: thực nghiệm và kết quả (hướng dẫn cho Nhân để viết paper)

Cập nhật 29/11/2026. Thư mục này chứa toàn bộ thực nghiệm của paper: kế hoạch, code chạy, bảng kết quả, nhật ký. **Mọi con số trong các bảng đều sinh tự động từ kết quả đã lưu**, không có số nào gõ tay. Muốn kiểm một số, xem mục 4 để biết nó đến từ script và run nào.

## 1. Đọc gì trước

| Thứ tự | File | Để làm gì |
| --- | --- | --- |
| 1 | `RESULTS.md` | **Bản tổng hợp để viết paper**: bảng chính, claim nào đứng / không đứng, latent, ablation, chất lượng perception, hạn chế |
| 2 | `RESULTS_TABLES.md` | Bảng đầy đủ T1–T12 (có CI, có tên run) |
| 3 | `METRICS.md` | Định nghĩa metric, vì sao dùng, kiểm định ra sao (viết phần Evaluation) |
| 4 | `DESIGN.md` | Dữ liệu, các bộ perception, cách VLM nhận thông tin (viết phần Method) |
| 5 | `REASONING.md` | ASP: phép toán, tính đúng, những gì được đảm bảo (viết phần Method / reasoning) |
| 6 | `AUDIT.md` | Rò rỉ dữ liệu, chọn tham số, bias (viết Limitations / Threats to validity) |
| 7 | `ONTOLOGY_CHECK.md` | Kiểm chứng ontology: nhất quán, mọi path có ca thử, so sánh với bản cài độc lập, mutation |
| 8 | `ABLATION_PERCEPTION.md` | Thêm / bớt từng perception: lợi thật hay chỉ là đánh đổi |
| 9 | `COST_HALLUCINATION.md` | Chi phí (token, thời gian GPU có cả perception, tham số) và hallucination |
| 10 | `ERROR_ANALYSIS.md` | Phân tích lỗi của hệ chính so với Perception + luật; kết quả theo mã và loại điểm kết thúc; ví dụ lỗi để viết phần Discussion |
| 11 | `figures/` | Hình cho paper (`make_figures.py`): 7 model, coverage–risk, phân bố điểm kết thúc |
| — | `PLAN.md`, `LOG.md` | Kế hoạch, và nhật ký từng bước, từng lỗi, từng quyết định (tra cứu khi cần) |
| — | `LATENT_HUB_RESEARCH.md`, `LATENT_V3_RESEARCH.md`, `LATENT_V4_RESEARCH.md`, `LATENT_V4_MERGE.md` | Thiết kế và kết quả kênh latent qua các phiên bản |

## 2. Bố cục paper gợi ý: mỗi phần lấy số ở đâu

| Phần paper | Nội dung | Nguồn |
| --- | --- | --- |
| Dataset | 61 clip streetview (3 chuỗi, khoảng 183 phút), chia liền mạch train / val / test (52 / 23 / 55 vùng); 24 clip RoadBuddy chỉ để train; quan hệ vàng 45 chồng lấp / 14 bổ sung / 0 bác bỏ | `DESIGN.md` §1, `PLAN.md` §2, `../../configs/datasets/streetview_splits.yaml` |
| Ontology | 60 mục (53 mã chính, 7 biển phụ), loại phạm vi, sự kiện kết thúc, quan hệ; kiểm chứng | `../../ontology/`, `ONTOLOGY_CHECK.md` |
| Method | perception P0–P7 → kênh văn bản (form biển, form nút giao) → ASP (`../../asp/zone.lp`, `relations.lp`) | `DESIGN.md` §2–3, `REASONING.md` |
| Thí nghiệm 1: VLM đơn, có / không ontology (Qwen3.5-4B, 9B, Qwen3.8-27B NVFP4, Gemma-4-E4B, Idefics3-8B, LLaVA-OneVision-7B, InternVL3.5-8B) | T1, T6 | `RESULTS_TABLES.md` |
| Thí nghiệm 2: có / không perception (5 model) | **T9** (theo model, so cặp có CI); T6 | `RESULTS_TABLES.md` |
| Thí nghiệm 3: latent so với văn bản | T2, T2b, T5; latent theo từng bộ; v4 | `RESULTS_TABLES.md`, `RESULTS.md` §3 |
| Ablation | perception (thêm / bớt từng bộ); ASP / pass point / abstain (T3); **điểm kết thúc được quyết định thế nào (T10)**; độ nhạy cổng ghép (T4); biên 1 s (T7) | `ABLATION_PERCEPTION.md`, `RESULTS_TABLES.md`, `EXTENT_ABLATION.md` |
| Từng bước suy luận | quan hệ, biển phụ đầu–cuối, AURC (T8) | `RESULTS_TABLES.md` |
| Chi phí và hallucination | | `COST_HALLUCINATION.md` |
| Ablation đầu vào của VLM | bỏ luật ontology khỏi prompt; bỏ ảnh (T11) | `RESULTS_TABLES.md` |
| VLM đơn: độ phân giải, chế độ suy luận | T12 (ảnh 1280 × 720; thinking) | `RESULTS_TABLES.md` |
| Phân tích lỗi, hình | | `ERROR_ANALYSIS.md`, `figures/` |
| So sánh với paper khác | Không có (không chạy được baseline của họ); lý do ghi ở `RESULTS.md` §1b, viết trong Related work | `RESULTS.md` §1b |
| Limitations | | `RESULTS.md` §5, `AUDIT.md` |

## 3. Kết quả chính trong một đoạn

Số dưới đây là sau 2 thay đổi ngày 30/11: áp kết quả duyệt `needs_human` và sửa lỗi chấm `drop_ignored`. Mọi số trước đó của các phương pháp có perception thấp hơn khoảng 0,05; kết luận không đổi.

- **VLM đơn (7 model) làm được rất ít:** Zone IoU test 0,000–0,093.
  - Qwen 4B / 9B / 27B có ontology: 0,058 / 0,058 / 0,093.
  - Ontology chỉ có ý nghĩa ở 27B.
- **VLM 4B + perception nhỏ (khoảng 0,27 B) + ASP đạt 0,496** [0,399; 0,604], hơn VLM đơn 27B +0,403.
  - Kết thúc sớm 0,022; "áp cho đường mình" BA 0,910.
  - Ít token hơn 3,2 lần, nhưng tổng thời gian GPU cao hơn vì perception chưa tối ưu.
- **Perception giúp 6 / 7 họ VLM** (T9): Gemma-4-E4B 0,544, LLaVA-OV 0,515, Qwen 9B 0,511, 27B 0,483, InternVL3.5 0,455. Model lớn hơn không giúp. Idefics3 thất bại (định dạng đầu ra, "không áp" gần như mọi biển).
- **Suy luận phạm vi** (T10): để VLM tự quyết điểm kết thúc theo luật truy xuất chỉ đạt 0,020; bỏ suy luận phạm vi (độ dài hằng số) đạt IoU 0,439 nhưng chỉ 11 % kết thúc đúng ±3 s (VERDICT 56 %).
- **Đầu vào** (T11): bỏ luật ontology khỏi prompt làm IoU giảm còn 0,234; bỏ ảnh làm phán nút giao kém hẳn (AUROC 0,844 → 0,687) nhưng IoU không khác có ý nghĩa.
- **So với Perception + luật** (không VLM, 0,560): VLM không làm tăng IoU, nhưng giảm kết thúc sớm (0,289 → 0,022) và trả lời đúng "áp" nhiều hơn.
- **Latent:** không phiên bản nào hơn kênh văn bản cùng lượng thông tin.
- **Ontology + ASP:** kiểm chứng đạt mọi bước tự động.

## 4. Tái tạo số liệu

Chạy từ thư mục gốc repo, với `PYTHONPATH=src` (Windows: `PYTHONPATH="src;scripts"`).

| Kết quả | Lệnh | Cần |
| --- | --- | --- |
| `RESULTS_TABLES.md` (T1–T8) | `python experiments/verdict/make_tables.py` | các run trong `results/verdict/` |
| `ABLATION_PERCEPTION.md` | `python experiments/verdict/make_ablation_perception.py` | run `abl_*` |
| `COST_HALLUCINATION.md` | `python experiments/verdict/make_cost_table.py` | `results/verdict/perception/timing.json`, `server_logs/` |
| `ONTOLOGY_CHECK.md` | `python scripts/ontology_check.py --n 5000 --mutation` | clingo |
| Latent v4 | `python experiments/verdict/latent_v4.py r1_all` / `merge_eval` | `results/verdict/hub/` |
| `EXTENT_ABLATION.md` | `python experiments/verdict/make_extent_ablation.py` | `abl_full_test` |
| Ablation VLM tự quyết điểm kết thúc | `python experiments/verdict/run_llm_end_ablation.py --run llm_end_q4b_test` | GPU |
| Dựng lại dự đoán VLM đơn từ câu trả lời thô | `python experiments/verdict/replay_vlm_window.py --run <run> --check` | `raw.jsonl` |
| Xuất kết quả các run vào git | `python experiments/verdict/export_runs.py` | `results/verdict/` |
| `ERROR_ANALYSIS.md` | `python experiments/verdict/make_error_analysis.py` | |
| Hình | `python experiments/verdict/make_figures.py` | matplotlib |
| **Kiểm tra trước khi push** | `python experiments/verdict/verify_results.py` | bảng + `results/verdict/` |
| Test ASP + ontology | `python -m pytest tests/test_asp_zone.py tests/test_ontology_check.py` | clingo |

- **Kết quả đã lưu:** `experiments/verdict/runs/<run>/` (có trên git, khoảng 9 MB) chứa cho mỗi run `preds.json`, metric, `config.json` (kèm commit), `thr.json`, `cost.json`, câu trả lời thô `raw*.jsonl`, `packets.json`. Đủ để chấm lại mọi bảng mà không cần server: chép `experiments/verdict/runs/*` vào `results/verdict/`, rồi chạy các lệnh trên. Ảnh, trọng số và cache chỉ có trên server.
- **Chạy lại một run** (GPU, vLLM): xem lệnh trong `config.json` của run đó, hoặc trong `LOG.md`.

## 5. Việc cần Nhân

Chi tiết trong `../../labels/streetview_v3/inventory/questions_for_human.md`.

1. **28 mục `needs_human` còn lại** (75 / 103 đã áp vào nhãn ngày 30/11: 40 người, 35 claude-visual). Danh sách riêng: `labels/streetview_v3/review_28/unsure_items.json`. Duyệt bằng công cụ (cần video `data/` và Python có OpenCV):
   ```
   py scripts/streetview_unsure_tool.py serve --items labels/streetview_v3/review_28/unsure_items.json --videos data --port 8773
   ```
   rồi mở http://localhost:8773. Phím: Enter / Y = mã của model đúng, 1 = mã thay thế, X = không phải biển, D = trùng, U = chưa chắc. Kết quả tự lưu vào `labels/streetview_v3/review_28/inventory_review_human.csv`; push file đó lên, Nhựt / agent sẽ gộp vào `inventory_decisions.csv`, áp vào nhãn và chấm lại.
   - 18 mục là nghi vấn P.130 (chữ X) hay P.131a (một vạch chéo): cùng họ nên Zone IoU không đổi, chỉ ảnh hưởng độ chính xác mã và quan hệ.
   - 10 mục ngoài phạm vi bài.
2. **Danh sách có thể thiếu nhãn** (L5, L9, L14, L21; có thể thêm L15/16, L19, L20).
3. **4 vùng kết thúc ở "biển cùng họ"**, trái ontology: val MOVI1572 m3, s14; test MOVI1586 m1, MOVI1592 m1.
4. **Nhãn xe vi phạm** (`labels/violations/proposals.json`, agent đề xuất):
   - 30 vùng chưa chắc;
   - 5 vùng lệch bên đường (MOVI1584 r1, r2, m1, s4; MOVI1589 r1);
   - 1 vùng thiếu bên đường (MOVI1592 m1).

   Duyệt xong mới chấm được phần vi phạm.
5. **Đối chiếu văn bản luật** (QCVN 41:2024) cho P.130, P.131a, P.127, P.102, DP.135 trong `ontology/entries/`. Nếu đúng thì đổi `verified: true`.

Nếu nhãn thay đổi sau khi Nhân duyệt: chạy lại `make_tables.py` và các script ở mục 4. Mọi bảng tự cập nhật, không cần chạy lại VLM, trừ khi đổi mốc biển của perception.

## 6. Quy ước khi viết

- **Tên thí nghiệm:** gọi bằng tên định nghĩa (VLM đơn, VLM + perception, LoRA văn bản, latent…), không dùng ký hiệu kiểu X1 / C3.
- **Báo kèm CI** cho mọi so sánh. Hiệu nào có CI chứa 0 thì viết "không khác có ý nghĩa".
- **Tách test khỏi val:** số chính là test; val chỉ dùng chọn tham số. Phân tích nào làm sau khi thấy test (T7) phải ghi rõ.
- **Không làm tròn quá tay:** giữ 3 chữ số như trong bảng.
