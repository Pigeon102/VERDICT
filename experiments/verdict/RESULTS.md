# VERDICT: kết quả và claim nào đứng, claim nào không (cập nhật 30/11)

Tài liệu này tổng hợp từ các bảng sinh tự động; **mọi số lấy nguyên từ các file đó** (đường dẫn so với `experiments/verdict/`):

- `RESULTS_TABLES.md` (T1–T11, `make_tables.py`);
- `ABLATION_PERCEPTION.md`, `EXTENT_ABLATION.md`, `COST_HALLUCINATION.md`, `ONTOLOGY_CHECK.md`, `LATENT_V4_MERGE.md`;
- `latent_v4_r1_all.json`, `latent_g1.json`, `../../results/verdict/perception/*.json`.

Trước khi push, `verify_results.py` kiểm tra: run tồn tại, ngưỡng đúng giao thức, Zone IoU bảng = `score.py`.

**Thay đổi 30/11** (xem LOG; mọi số đã chấm lại):

1. **Áp kết quả duyệt `needs_human` vòng 4** (75 / 103 mục; 40 người duyệt, 35 claude-visual; 28 chưa giải quyết vẫn giữ như cũ).
2. **Sửa lỗi chấm điểm:**
   - `drop_ignored` xoá dự đoán nằm gần một mục bị loại (trùng, không phải biển, chưa chắc) **kể cả khi dự đoán đó trùng đúng một biển vàng hợp lệ** cùng họ.
   - Lỗi có từ trước, làm mọi phương pháp có perception bị đánh giá thấp khoảng 0,05 (hệ chính 0,449 → 0,497 với nhãn cũ; 0,496 với nhãn mới). VLM đơn gần như không đổi.
   - **Mọi kết luận giữ nguyên, trừ ablation "bỏ ảnh"** (mục 1, C3f).

Quy ước:

- **Test:** 19 clip, 57,2 phút; 55 vùng vàng, 24 biển không có vùng, 18 quan hệ vàng.
- **CI:** paired clip bootstrap, "hiệu [CI95]".
- **Ngưỡng P(nút giao):** khớp tỉ lệ nền của train, không dùng nhãn.

## 0. Thứ bậc metric (METRICS.md, PLAN §13)

1. **Metric cuối = Zone IoU đầu–cuối** (bỏ sót / abstain = 0), luôn kèm tỉ lệ vùng sai.
2. **Từng bước:** nút giao (AUROC), áp cho đường mình (BA), mã, điểm kết thúc (±3 s, sớm), quan hệ, biển phụ, vi phạm.
3. **Từng perception:** mục 4.
4. **Độ tin cậy, chi phí:** AURC, bằng chứng bịa, kết luận bị ASP từ chối, token, thời gian GPU.

### Bảng chính (test)

| Phương pháp | Zone IoU đầu–cuối | Trong ±3 s | Kết thúc sớm | Áp BA | AUROC nút giao | Vùng sai |
| --- | --- | --- | --- | --- | --- | --- |
| VLM đơn, có ontology: Qwen 4B / 9B / 27B | 0,058 / 0,058 / 0,093 | | | | – | 0 / 24 |
| VLM đơn, có ontology: Gemma-4-E4B / Idefics3-8B / LLaVA-OV-7B / InternVL3.5-8B | 0,000 / 0,000 / 0,029 / 0,000 | | | | – | |
| Perception + luật (không VLM) | 0,560 [0,449; 0,672] | 0,600 | 0,289 | 0,500 | – | 2 / 24 |
| **VERDICT: Qwen3.5-4B + perception + ASP (hệ chính)** | **0,496** [0,399; 0,604] | **0,556** | **0,022** | **0,910** | 0,844 | 2 / 24 |
| + perception với Qwen3.5-9B / Qwen3.8-27B | 0,511 / 0,483 | | | | | |
| + perception với Gemma-4-E4B / LLaVA-OV-7B / InternVL3.5-8B / Idefics3-8B | 0,544 / 0,515 / 0,455 / 0,000 | | | | | |
| LoRA văn bản / văn bản cùng lượng thông tin (3 seed) | 0,511 ± 0,038 / 0,531 ± 0,010 | 0,458 / 0,549 | 0,160 / 0,083 | 0,940 | 0,793 / 0,797 | 2 / 24 |
| Latent v2 MLP / encoder (3 seed) | 0,550 ± 0,028 / 0,504 ± 0,016 | | 0,167 / 0,111 | 0,940 | 0,782 / 0,791 | 2 / 24 |
| Latent v3b (3 seed) / + chưng cất (1 seed) | 0,520 ± 0,046 / 0,554 | | 0,097 / 0,104 | 0,940 | 0,798 / 0,801 | 2 / 24 |

## 1. Claim

| # | Claim (goal.md) | Kết luận | Bằng chứng chính |
| --- | --- | --- | --- |
| C1 | Khái niệm + dataset: luật áp ở đâu, phạm vi nào, quan hệ | **Có dataset, kèm hạn chế nhãn** | 61 clip, chia liền mạch (51 / 23 / 55 vùng); 58 quan hệ vàng (46 chồng lấp, 12 bổ sung, **0 bác bỏ**). Không có benchmark công khai nào chấm phạm vi hiệu lực |
| C2a | Ontology giúp VLM đơn | **Đứng một phần** | IoU có ý nghĩa chỉ ở 27B: +0,057 [+0,001; +0,115]; 4B +0,047 [−0,011; +0,116], 9B +0,026. Nhưng kết thúc sớm tăng (4B +0,545, 27B +0,500) |
| C2b | Ontology + ASP đúng và kiểm chứng được | **Đứng** | Kiểm tĩnh 0 lỗi; 642 tình huống đúng; trùng bản cài độc lập trên 5.000 ca; mutation 27 / 27; bỏ 1 mệnh đề chết |
| C2c | Suy luận phạm vi tất định cần thiết; để LLM tự suy luận thì không đáng tin | **Đứng** (T10) | Cùng perception, cùng câu trả lời VLM: VLM tự quyết điểm kết thúc theo luật truy xuất đạt 0,020 (chọn "chưa kết thúc" 81 / 94 lần); VERDICT 0,496, hiệu −0,476 [−0,576; −0,375]. Bỏ suy luận phạm vi (độ dài hằng số 16,8 s): IoU 0,439 (không khác có ý nghĩa) nhưng đúng ±3 s chỉ 0,109 so với 0,556, kết thúc sớm 0,478 so với 0,022 |
| C2d | ASP (kiểm + abstain) hơn luật cứng "nút giao đầu tiên" | **Không đứng trên dữ liệu này** | Luật cứng 0,513 so với 0,496 (+0,017 [−0,001; +0,059]); chênh lệch là 1 biển (biên 1 s, AUDIT B8 / T7). ASP chặn 23–40 % kết luận vùng không hợp lệ của VLM đơn (1 % ở hệ chính) |
| C2e | Luật ontology trong prompt cần cả khi có perception | **Đứng cho Qwen 4B, chưa tổng quát** (T11) | Qwen 4B bỏ luật: IoU 0,496 → 0,234 (−0,262 [−0,364; −0,167]), "áp" BA 0,910 → 0,555. Gemma-4-E4B bỏ luật: 0,544 → 0,482 (−0,062 [−0,195; +0,059], không có ý nghĩa); AUROC nút giao giảm ở cả hai (Qwen 0,844 → 0,811; Gemma 0,811 → 0,685) |
| C3a | Perception giúp VLM (thí nghiệm 2, 4B) | **Đứng** | +0,438 [+0,344; +0,543]; kết thúc sớm −0,523; trả lời đúng "áp" +0,506 |
| C3b | Model nhỏ chuyên biệt hơn VLM lớn | **Đứng về độ chính xác** | 4B + perception so với 27B đơn: +0,403 [+0,302; +0,511]; khoảng 4,3 B so với 27 B tham số; đúng ở mọi ngưỡng thử (`THRESHOLD_SENSITIVITY.md`) |
| C3b' | Có perception thì VLM lớn hơn không giúp | **Không kết luận được** | Ở ngưỡng giao thức: 4B 0,496, 9B 0,511, 27B 0,483. Nhưng thứ tự đổi theo ngưỡng: tỉ lệ 0,30 → 4B 0,515, 9B 0,579, 27B 0,568. Chỉ nói được "không thấy lợi thế nhất quán; chênh lệch nằm trong biên độ do ngưỡng" |
| C3c | … và rẻ hơn | **Đứng một phần** | Phía VLM: 534 nghìn so với 1,71 triệu token, 23 s so với 464 s, 9,3 so với 23,4 GB. **Tổng thời gian GPU cao hơn** (703 s so với 218 / 464 s), vì perception chạy tuần tự từng ảnh |
| C3d | VLM cần cho phần nào | **Một phần** | So với Perception + luật: IoU −0,064 [−0,181; +0,079] (không khác); kết thúc sớm −0,267 [−0,405; −0,138]; trả lời đúng "áp" +0,177 [+0,036; +0,306] |
| C3e | Perception giúp nhiều họ VLM (7 model, T9) | **Đứng cho 6 / 7** | Δ IoU (đều có ý nghĩa): Qwen 4B +0,438, 9B +0,453, 27B +0,390, Gemma +0,544, LLaVA-OV +0,486, InternVL3.5 +0,455. Idefics3 +0,000 (mục 5) |
| C3f | VLM thật sự dùng ảnh | **Đứng cho nút giao, không cho IoU** (T11, 2 model) | Bỏ ảnh, AUROC nút giao: Qwen 0,844 → 0,687, Gemma 0,811 → 0,682. Qwen: kết thúc sớm 0,022 → 0,229, đúng ±3 s 0,556 → 0,271. Zone IoU không khác có ý nghĩa: Qwen −0,042 [−0,150; +0,041], Gemma −0,126 [−0,270; +0,005]. "Áp" không cần ảnh |
| C3g | VLM đơn kém không phải vì ảnh nhỏ (phản biện AUDIT C3) | **Đứng** (T12) | Qwen 4B có ontology, ảnh 1280 × 720 (16 frame): 0,059 so với 0,058 ở 640 × 360 (+0,001 [−0,073; +0,061]) |
| C3h | Cho VLM suy luận nhiều hơn (thinking) không cứu được VLM đơn | **Đứng** (T12) | Bật thinking (tối đa 6.144 token): 0,002, recall 0,018, so với 0,058 (−0,057 [−0,125; −0,004], p = 0,023: kém hơn có ý nghĩa). Chỉ 57 / 210 cửa sổ suy nghĩ xong; 153 cửa sổ dùng hết token khi vẫn đang suy nghĩ; đọc được 24 / 210 câu; 33 s / cửa sổ (khoảng 16 lần bản thường). Hạn chế: giới hạn 6.144 token |
| C4 | Latent hiệu quả hơn văn bản | **Không đứng** | Mục 3 |
| C5 | Suy luận tất định giảm hallucination | **Đứng về cấu trúc, đo được một phần** | VLM đơn: trong 51 vị trí dự đoán thừa, 5 bịa hoàn toàn, 27 sai mã; LLaVA báo biển ở 210 / 210 cửa sổ (795 biển). Pipeline: 0 id bịa, 0 trả lời hỏng; VLM không tạo được mốc biển mới; vùng do ASP suy ra |
| C6 | Phát hiện xe vi phạm | **Chưa có số** | Nhãn đề xuất (77 vùng), chờ Nhân duyệt |

## 1a. Ngưỡng P(nút giao): vì sao chọn và có vững không (`THRESHOLD_SENSITIVITY.md`)

**Giao thức** (chốt 29/11, trước khi xem kết quả test của các run chính; LOG): ngưỡng là phân vị của P(nút giao) trên chính các ứng viên của run, sao cho tỉ lệ được gọi là nút giao bằng tỉ lệ nút giao của **train** (0,22 = 24 / 109 ứng viên có nhãn; ứng viên đều: 0,1318). Không dùng nhãn val / test.

**Lý do:**

1. Một ngưỡng cố định không dùng chung được giữa các model. Ở ngưỡng 0,5: VERDICT zero-shot còn 0,018 (gần như không ứng viên nào vượt 0,5), trong khi Qwen 27B + perception đạt 0,596.
2. Val chỉ có 35 ứng viên có nhãn; chọn trên val đã overfit (đặc trưng: AUROC val 0,91 → test 0,72; late fusion 0,89 → 0,74).
3. Tỉ lệ nền của train là đại lượng ổn định, áp như nhau mà vẫn tự chỉnh theo độ tự tin của từng model.

**Độ nhạy** (Zone IoU test, tỉ lệ 0,15 / 0,22 / 0,30 / chọn trên val):

| Phương pháp | 0,15 | 0,22 | 0,30 | Chọn trên val |
| --- | --- | --- | --- | --- |
| VERDICT | 0,434 | 0,496 | 0,515 | 0,546 |
| LoRA văn bản | 0,507 | 0,553 | 0,570 | 0,534 |
| Latent MLP | 0,489 | 0,577 | 0,577 | 0,545 |

- **Vững:** perception + VLM luôn ≥ 0,349, so với ≤ 0,093 của VLM đơn.
- **Không vững:** thứ tự giữa các model / kênh có perception (dao động khoảng ±0,05–0,1 theo ngưỡng).

Vì vậy, so sánh kênh dùng AUROC nút giao (không phụ thuộc ngưỡng) làm metric chính. Giao thức không phải tối ưu cho mọi run (VERDICT chọn trên val 0,546), nhưng được giữ vì đã chốt trước và không dùng nhãn.

## 1b. So sánh với phương pháp của paper khác

**Không có hàng so sánh với paper khác.** Theo yêu cầu, chỉ so khi chạy được chính baseline của họ:

- **MapDR / RuleVLM** (CVPR 2025) cần đường tâm làn chiếu từ HD map + token bản đồ; không có khái niệm phạm vi. VLE-MEE không có trọng số.
- **DriveReg** (arXiv 2410.04759): repo chỉ có README rỗng.

Ý tưởng của hai paper được dùng làm ablation của chính hệ (T10), không gắn tên paper.

## 1c. Phân tích lỗi (`ERROR_ANALYSIS.md`, 55 vùng test)

| Kết cục | VERDICT | Perception + luật |
| --- | --- | --- |
| Kết thúc đúng ±3 s | 25 | 27 |
| **Kết thúc sớm** (báo nút giao nhầm) | **1** | **13** |
| **Kết thúc muộn / mở** (bỏ sót nút giao) | **19** | 5 |
| Không ra vùng: VLM nói "không áp" | 3 | 0 |
| Không ra vùng: ASP abstain | 1 | 4 |
| Bỏ sót: dự đoán đã ghép cho biển vàng bên cạnh | 4 | 4 |
| Bỏ sót: sai họ mã / perception không thấy biển | 1 / 1 | 1 / 1 |

Hai hệ có IoU gần nhau nhưng sai ngược hướng:

- **VERDICT** thận trọng: bộ xác nhận nút giao bỏ sót nút giao, nên vùng kéo dài quá mức (phạt oan).
- **Perception + luật** báo nút giao nhầm, nên cắt vùng sớm (bỏ sót vi phạm).

Theo mã: P.130 (10 vùng) 0,519; P.131a (45 vùng) 0,491. Sau khi áp nhãn vòng 4, test không còn vùng P.127.

**Hình** (`figures/`, `make_figures.py`):

- `fig_models.png`: VLM đơn so với + perception, 7 model;
- `fig_coverage_risk.png`: xếp vùng theo điểm detector; ở độ phủ cao VERDICT rủi ro hơi cao hơn Perception + luật;
- `fig_end_decision.png`: phân bố điểm kết thúc của 4 cách quyết định (T10).

## 2. Từng bước suy luận (T6, T8)

| Bước | Hệ chính | Ghi chú |
| --- | --- | --- |
| Nút giao (AUROC) | 0,844 | LoRA 0,782–0,801 |
| Áp cho đường mình | BA 0,910 | LoRA 0,940 |
| Đúng mã (biển đã khớp) | 0,714 | |
| Điểm kết thúc | ±3 s 0,556, sớm 0,022 | |
| Quan hệ (18 cặp vàng, 11 có cả hai biển được ghép) | 5 / 11 | Lỗi do đầu vào ASP (nhầm mã P.130 ↔ P.131a, thứ tự, trùng thời điểm); khi cả hai mã đúng 2 / 5 |
| Loại biển phụ đầu–cuối | 5 / 28 (thêm P5 v3: 4 / 28) | VLM chưa dùng được gợi ý P5 |
| AURC | 0,257 | các run 0,18–0,39 |

## 3. Latent (C4)

| Phiên bản | Kết quả |
| --- | --- |
| v2 MLP / encoder; v3b; v3b + chưng cất | Không hơn văn bản cùng lượng thông tin (T2b: mọi CI về Zone IoU chứa 0); token rỗng không làm kém đi (T5) |
| Theo từng bộ (cổng G1–G3) | Biển + biển phụ không qua G1; nút giao không qua G2 / G3; P7, P3 không cần |
| v4: adapter từng bộ + bước quan hệ chung (thời gian, không gian, vai trò) | R1 (CV theo clip): nút giao +0,012, áp +0,029, mã 0,000: không qua. "Cùng một biển?" +0,267 [+0,091; +0,408]: qua; nhưng dùng làm bộ nối mốc không cải thiện Zone IoU (`LATENT_V4_MERGE.md`) |

**Kết luận:** ở quy mô này, kênh văn bản là đủ.

## 4. Ablation và chất lượng perception

| Bộ | Ablation (`ABLATION_PERCEPTION.md`) | Chất lượng riêng | Đạt? |
| --- | --- | --- | --- |
| P1 detector | — | recall theo nhóm val 0,87 | đạt |
| P2 phân loại mã | lợi thật: đúng mã +0,274 [+0,083; +0,455] | đúng theo biển val / test 0,80 / 0,80 | đạt |
| P3 điểm đi ngang | lợi thật: IoU +0,035 (độ lệch); +0,198 so với lúc thấy biển | sai số median 0,2 / 0,4 s | đạt |
| P4 ứng viên nút giao | lợi thật (giảm chi phí): ít hơn 3,9 lần lần gọi VLM, −74,8 % token | phủ ±3 s 0,85 / 1,00; mẫu 40 frame recall 1,00, precision 0,56 | đạt |
| Gợi ý segmentation | lợi thật: IoU +0,045 [+0,003; +0,107] | — | — |
| P0 segmentation | — | vạch qua đường P / R 0,90 / 1,00 | đạt |
| P5 biển phụ (v3) | không đo được | đúng loại streetview test 0,674 (v2 0,435), star092304 0,953 | gần đạt |
| P5b OCR | (gộp P5) | CER 0,56–0,67 | không đạt |
| P7 nhận diện xe | không đo được | xe máy recall 0,55–0,69, ô tô 0,88–0,94; luật nối 3 đúng / 4 nhầm; fine-tune dữ liệu TP.HCM thất bại | không đạt |

## 5. Hạn chế phải ghi trong paper

1. **Nhãn:**
   - LLM đề xuất, người duyệt một phần;
   - 35 quyết định vòng 4 do claude-visual (model) quyết; 28 mục chưa giải quyết;
   - test có thể thiếu 4–7 biển;
   - 4 vùng kết thúc ở "biển cùng họ", trái ontology;
   - nhãn RoadBuddy chưa duyệt (chỉ dùng train);
   - nhãn vi phạm mới là đề xuất.

   Model LoRA được train với nhãn train trước vòng 4 (train đổi 52 → 51 vùng).
2. **Quy mô nhỏ:** 55 vùng test; nhiều CI rộng.
3. **Biên 1 s** (AUDIT B8 / T7): làm sau khi thấy test; kết luận không đổi.
4. **0 ca bác bỏ:** quan hệ bác bỏ và biển hết cấm chỉ được kiểm bằng tình huống.
5. **Perception chưa tối ưu tốc độ:** claim "rẻ hơn" chỉ đúng phía VLM.
6. **Đếm thủ công một người** cho P7 / P0.
7. **Không có dữ liệu xe máy dashcam công khai ở VN.**
8. **Ablation "VLM tự quyết điểm kết thúc":** một prompt, chốt trước.
9. **Bộ đọc câu trả lời** chấp nhận cả JSON lẫn dict kiểu Python (Idefics3), áp như nhau; 10 run VLM đơn dựng lại giống hệt.
10. **Giới hạn 1.024 token** như nhau cho mọi model VLM đơn.
11. **Idefics3 hỏng do chính model:**
    - 1 / 145 câu JSON hợp lệ, 39 câu lặp vô hạn;
    - nói "không áp" 82 / 86 câu đọc được;
    - ảnh 728 px còn tệ hơn.
12. **LLaVA-OV đơn** dùng 12 frame / cửa sổ (mỗi ảnh khoảng 1.960 token); **InternVL3.5 đơn** mỗi frame một ô 448 px; **Qwen3.8-27B** là bản NVFP4.
13. **Hai kiểu thất bại VLM đơn:** InternVL3.5 quá dè dặt (5 / 210 cửa sổ có biển); LLaVA-OV bịa nhiều (210 / 210).
14. **Lỗi chấm `drop_ignored`** (đã sửa 30/11): số báo trước 30/11 cho các phương pháp có perception thấp hơn khoảng 0,05.

## 6. Còn mở

- **Nhân:** README §5.
- **Để sau:** nhận diện biển theo thành phần (PLAN §14); bộ phát hiện xe vi phạm (sau khi nhãn được duyệt).
- Không còn run nào đang chạy.
