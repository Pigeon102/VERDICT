# VERDICT: kết quả và claim nào đứng, claim nào không (cập nhật 29/11, tối)

Tài liệu này tổng hợp từ các bảng sinh tự động; **mọi số lấy nguyên từ các file đó** (đường dẫn đều so với `experiments/verdict/`):

- `RESULTS_TABLES.md` (T1–T10, sinh bởi `make_tables.py`);
- `EXTENT_ABLATION.md`;
- `ABLATION_PERCEPTION.md`;
- `COST_HALLUCINATION.md`;
- `ONTOLOGY_CHECK.md`;
- `LATENT_V4_MERGE.md`, `latent_v4_r1_all.json`, `latent_g1.json`;
- `../../results/verdict/perception/*.json`.

Quy ước:

- **Test:** 19 clip, 57,2 phút video, 55 vùng vàng.
- **CI:** paired clip bootstrap 2000 lần, ghi "hiệu [CI95]".
- **Ngưỡng P(nút giao):** khớp tỉ lệ nền của train, không dùng nhãn val hay test.

## 0. Thứ bậc metric (METRICS.md, PLAN §13)

1. **Metric cuối = Zone IoU đầu–cuối:** IoU của [bắt đầu, kết thúc] trên trục thời gian; bỏ sót hoặc abstain tính 0. Luôn báo kèm **tỉ lệ vùng sai**, vì IoU đầu–cuối không phạt vùng thừa.
2. **Từng bước suy luận:**
   - nút giao (AUROC);
   - áp cho đường mình (BA, MCC, coverage);
   - mã;
   - điểm kết thúc (±3 s, sớm, muộn);
   - quan hệ;
   - loại biển phụ đầu–cuối;
   - vi phạm.
3. **Từng perception:** mục 4.
4. **Độ tin cậy và chi phí:** AURC, bằng chứng bịa, token, thời gian GPU.

### Bảng chính (test)

| Phương pháp | Zone IoU đầu–cuối | Kết thúc sớm | Áp cho đường mình BA | AUROC nút giao | Vùng sai |
| --- | --- | --- | --- | --- | --- |
| VLM đơn 4B, không / có ontology | 0,012 / 0,059 | | | – | 0 / 25 |
| VLM đơn 9B, không / có ontology | 0,032 / 0,074 | | | – | 0 / 25 |
| VLM đơn 27B (NVFP4), không / có ontology | 0,032 / 0,093 | | | – | 0 / 25 |
| VLM đơn Gemma-4-E4B, không / có ontology | 0,000 / 0,000 | | | – | 0 / 25 |
| VLM đơn Idefics3-8B, không / có ontology | 0,000 / 0,000 | | | – | 0 / 25 |
| VLM đơn LLaVA-OneVision-7B (12 frame), không / có ontology | 0,036 / 0,029 | | | – | 2 / 25, 0 / 25 |
| VLM đơn InternVL3.5-8B, không / có ontology | 0,000 / 0,000 | | | – | 1 / 25, 0 / 25 |
| Perception + luật (không VLM) | 0,515 | 0,286 | 0,500 | – | 1 / 25 |
| **VLM 4B + perception, kênh văn bản (hệ chính)** | **0,449** [0,349; 0,556] | **0,023** | **0,942** | 0,833 | 1 / 25 |
| VLM 9B + perception | 0,449 [0,327; 0,569] | 0,067 | 0,963 | 0,798 | 1 / 25 |
| VLM 27B + perception | 0,424 [0,298; 0,543] | 0,067 | 0,979 | 0,775 | 1 / 25 |
| VLM Gemma-4-E4B + perception | 0,498 [0,404; 0,599] | 0,089 | 0,752 | 0,802 | 1 / 25 |
| VLM Idefics3-8B + perception | 0,015 [0,000; 0,053] | 1,000 (ít vùng) | 0,524 | 0,707 | 0 / 25 |
| VLM LLaVA-OneVision-7B + perception | 0,458 [0,366; 0,537] | 0,067 | 0,884 | 0,783 | 1 / 25 |
| VLM InternVL3.5-8B + perception | 0,394 [0,292; 0,509] | 0,133 | 0,952 | 0,743 | 1 / 25 |
| LoRA văn bản (3 seed) | 0,455 ± 0,034 | 0,163 | 0,963 | 0,786 | 1 / 25 |
| LoRA văn bản cùng lượng thông tin (3 seed) | 0,473 ± 0,010 | 0,089 | 0,963 | 0,790 | 1 / 25 |
| Latent v2 MLP / encoder (3 seed) | 0,496 / 0,446 | 0,170 / 0,119 | 0,963 | 0,775 / 0,783 | 1 / 25 |
| Latent v3b (3 seed) / + chưng cất (1 seed) | 0,469 / 0,492 | 0,096 / 0,089 | 0,963 | 0,790 / 0,793 | 1 / 25 |

Hai cột kết thúc sớm và BA của VLM đơn có ở T1 (chỉ tính trên vài vùng VLM đơn quyết được).

## 1. Claim

| # | Claim (goal.md) | Kết luận | Bằng chứng chính |
| --- | --- | --- | --- |
| C1 | Khái niệm + dataset: luật áp dụng ở đâu, phạm vi nào, quan hệ chồng lấp / bổ sung / bác bỏ | **Có dataset, kèm hạn chế về nhãn** | 61 clip streetview chia liền mạch (52 / 23 / 55 vùng), 59 quan hệ vàng (45 chồng lấp, 14 bổ sung, **0 bác bỏ**). Hạn chế ở mục 5 |
| C2a | Ontology giúp VLM đơn | **Đứng một phần** | IoU tăng ở cả 3 cỡ, chỉ có ý nghĩa ở 27B: +0,061 [+0,007; +0,118]; 4B +0,047 [−0,011; +0,117], 9B +0,042 [−0,027; +0,099]. Nhưng tỉ lệ kết thúc sớm cũng tăng (4B +0,545, 27B +0,444) |
| C2b | Ontology + ASP đúng và kiểm chứng được | **Đứng** | Kiểm tĩnh 0 lỗi; 642 tình huống theo path đều đúng; ASP trùng bản cài độc lập bằng Python trên 5.000 ca ngẫu nhiên; mutation 27/27. Đã tìm và bỏ 1 mệnh đề chết |
| C2e | Luật sinh từ ontology trong prompt giúp cả khi đã có perception | **Đứng** (T11) | Bỏ luật khỏi prompt (ASP vẫn dùng ontology): Zone IoU 0,449 → 0,217; "áp cho đường mình" BA 0,942 → 0,587 |
| C3f | VLM thật sự dùng ảnh, không chỉ đọc lại perception | **Đứng cho nút giao** (T11) | Bỏ ảnh: AUROC nút giao 0,833 → 0,678; kết thúc sớm 0,023 → 0,222; trong ±3 s 0,535 → 0,289. "Áp cho đường mình" không cần ảnh (BA 0,963) |
| C2c | Suy luận phạm vi tất định cần thiết; để LLM tự suy luận thì không đáng tin | **Đứng** (T10) | Cùng perception, cùng câu trả lời VLM: VLM tự quyết điểm kết thúc theo luật truy xuất từ ontology đạt 0,018 (chọn "chưa kết thúc" 81 / 94 lần, lý do sai luật), so với VERDICT 0,449: −0,430 [−0,532; −0,333]. Bỏ suy luận phạm vi (độ dài hằng số): IoU 0,412 (không khác có ý nghĩa) nhưng kết thúc đúng ±3 s chỉ 0,114 so với 0,535, kết thúc sớm 0,386 so với 0,023 |
| C2d | ASP (kiểm nhất quán + abstain) tăng IoU so với luật cứng "nút giao đầu tiên" | **Không đứng trên dữ liệu này** | Luật cứng không ASP: 0,465 so với 0,449 (+0,017 [−0,001; +0,058]); chênh lệch là 1 biển (biên 1 s, AUDIT B8 / T7). Giá trị của ASP là kiểm chứng được (ONTOLOGY_CHECK), chặn 23–40 % kết luận vùng không hợp lệ của VLM đơn, và xử lý P.102 / biển không áp; dữ liệu có 0 ca bác bỏ |
| C3a | Perception giúp VLM (thí nghiệm 2) | **Đứng** | 4B + perception so với 4B đơn: IoU +0,390 [+0,303; +0,492]; kết thúc sớm −0,522; trả lời đúng "áp cho đường mình" +0,475 |
| C3b | Model nhỏ chuyên biệt hơn VLM lớn | **Đứng về độ chính xác** | 4B + perception so với 27B đơn: +0,355 [+0,250; +0,462]; khoảng 4,3 B so với 27 B tham số. Có perception thì VLM lớn hơn không giúp: 4B 0,449, 9B 0,449, 27B 0,424; Gemma-4-E4B 0,498 (T9) |
| C3e | Perception giúp nhiều họ VLM (thí nghiệm 2, 7 model, T9) | **Đứng cho 6 / 7 model** | Δ Zone IoU (đều có ý nghĩa): Qwen 4B +0,390, 9B +0,376, 27B +0,331, Gemma-4-E4B +0,498, LLaVA-OneVision-7B +0,429, InternVL3.5-8B +0,394. Idefics3-8B +0,015 (không có ý nghĩa; mục 5) | Δ IoU: Qwen 4B +0,390, 9B +0,376, 27B +0,331, Gemma-4-E4B +0,498 (đều có ý nghĩa). Idefics3-8B +0,015 (không có ý nghĩa): model trả lời sai định dạng hoặc cắt cụt, và nói "không áp" với 82 / 86 biển đọc được |
| C3c | … và rẻ hơn | **Đứng một phần** | Phía VLM rẻ hơn: 534 nghìn so với 1,71 triệu token, 23 s so với 464 s, trọng số 9,3 so với 23,4 GB. Nhưng **tổng thời gian GPU cao hơn**: 703 s so với 218 s (4B đơn) / 464 s (27B đơn), vì perception chạy tuần tự từng ảnh |
| C3d | VLM cần cho phần nào | **Một phần** | So với Perception + luật: IoU −0,066 [−0,183; +0,073] (không khác); kết thúc sớm −0,263 [−0,438; −0,130]; trả lời đúng "áp cho đường mình" +0,188 [+0,059; +0,308] |
| C4 | Latent trao đổi hiệu quả hơn văn bản | **Không đứng** | Mục 3 |
| C5 | Suy luận tất định giảm hallucination | **Đứng về cấu trúc, đo được một phần** | VLM đơn: trong 51 vị trí dự đoán thừa, 5 vị trí bịa hoàn toàn và 27 sai mã. Pipeline: 0 id bịa, 0 trả lời hỏng; VLM không tạo được mốc biển mới; vùng do ASP suy ra. Dự đoán thừa của pipeline (57 / 103) chưa được xem bằng mắt |
| C6 | Phát hiện xe vi phạm (yêu cầu 29/11) | **Chưa có số** | Nhãn đề xuất xong (77 vùng: 22 có, 25 không, 30 chưa chắc), **chờ Nhân duyệt**. Bộ phát hiện xe đứng yên chưa viết |

## 1b. So sánh với phương pháp của paper khác

**Không có hàng so sánh với paper khác.** Theo yêu cầu, chỉ so khi chạy được chính baseline của họ trên bài này:

- **MapDR / RuleVLM** (Chang et al., CVPR 2025): có công bố trọng số adapter + script đánh giá. Nhưng đầu vào bắt buộc gồm đường tâm làn chiếu từ HD map (cần bản đồ vector + hiệu chỉnh camera) và token bản đồ; prompt và lược đồ luật dành cho luật làn đường của MapDR; không có khái niệm phạm vi. Dữ liệu dashcam không có HD map → không chạy được nguyên bản. VLE-MEE không có trọng số.
- **DriveReg** (Cai et al., arXiv 2410.04759): repo công bố chỉ có README rỗng.
- Không có benchmark công khai nào chấm phạm vi hiệu lực của biển (MVV chấm nhận diện biển, DriveQA chấm kiến thức luật). Đây là một điểm mới của dataset (C1).

Ý tưởng của hai paper được dùng làm **ablation của chính hệ** (T10), không gắn tên paper.

## 2. Từng bước suy luận (T6, T8)

| Bước | Hệ chính | Ghi chú |
| --- | --- | --- |
| Nút giao (AUROC) | 0,833 | LoRA các kênh 0,775–0,793 |
| Áp cho đường mình | BA 0,942, MCC 0,859, coverage 0,825 | LoRA BA 0,963 |
| Đúng mã (biển đã khớp) | 0,674 | VLM đơn 27B: 0,833 trên 12 biển khớp |
| Điểm kết thúc | trong ±3 s 0,535, sớm 0,023 | |
| Quan hệ (17 cặp vàng; 10 có cả hai biển được ghép) | 5 / 10 | Lỗi do đầu vào ASP, không do ASP: 3 nhầm mã P.130 ↔ P.131a, 1 đảo thứ tự, 1 trùng điểm đi ngang |
| Loại biển phụ đầu–cuối | 6 / 27 (thêm P5 v3: 5 / 27) | VLM chưa dùng được gợi ý P5 (P5 đứng riêng đúng 0,674) |
| AURC | 0,277 | các run 0,19–0,40 |

## 3. Latent (C4): đã thử những gì

| Phiên bản | Ý tưởng | Kết quả |
| --- | --- | --- |
| v2 MLP / encoder | token riêng cho từng bộ | không hơn văn bản cùng lượng thông tin; token rỗng không đổi kết quả |
| v3b (+ chưng cất) | chỉ bộ nút giao, chèn giữa tầng | không hơn; token rỗng còn tốt hơn một chút |
| Theo từng bộ (cổng G1–G3) | biển + biển phụ; nút giao; P7; P3 | không bộ nào qua |
| **v4: adapter từng bộ + bước quan hệ chung** (không gian, thời gian, vai trò) | cổng R1 (chỉ dùng đặc trưng, CV theo clip) cho 4 câu hỏi | nút giao +0,012, áp +0,029, mã 0,000: không qua. **"Cùng một biển?" +0,267 [+0,091; +0,408]: qua** |
| v4 (A): bộ "cùng một biển?" làm bộ nối mốc | lắp ráp lại hệ chính | Zone IoU 0,449 → 0,405 (quan hệ v4) / 0,421 (logistic) / **0,392 (nối theo nhãn vàng)**. Nối làm tăng precision nhưng giảm recall. Không làm tiếp câu hỏi VLM mới |

**Kết luận:** ở quy mô này, kênh văn bản là đủ. Bối cảnh quan hệ chỉ có ích cho câu "cùng một biển hay không", và câu đó không cải thiện metric cuối.

## 4. Ablation và chất lượng perception

| Bộ | Ablation (`ABLATION_PERCEPTION.md`) | Chất lượng riêng | Đạt? |
| --- | --- | --- | --- |
| P1 detector | — | recall theo nhóm, val 0,87 | đạt |
| P2 phân loại mã | lợi thật: đúng mã +0,185 [+0,018; +0,343] | đúng theo biển, val / test 0,80 / 0,80 (detector 0,73 / 0,64) | đạt |
| P3 điểm đi ngang | lợi thật: IoU +0,033; +0,172 so với bắt đầu lúc thấy biển | sai số median 0,2 / 0,4 s | đạt |
| P4 ứng viên nút giao | lợi thật (giảm chi phí): gọi VLM ít hơn 3,9 lần, −74,8 % token | phủ ±3 s 0,85 / 1,00; mẫu 40 frame: recall 1,00, precision 0,56 | đạt |
| Gợi ý segmentation | lợi thật: IoU +0,033 [+0,002; +0,075] | — | — |
| P0 segmentation | — | vạch qua đường P / R 0,90 / 1,00; "mở bên hông" 0,46 / 0,43 | đạt cho vạch qua đường |
| P5 biển phụ (v3) | không đo được (metric không phụ thuộc loại biển phụ) | đúng loại streetview test 0,674 (v2 0,435), star092304 0,953 | gần đạt (0,7) |
| P5b OCR | (gộp với P5) | CER 0,56–0,67; 2 / 309 bản nháp đủ tin cậy ở 720p | không đạt |
| P7 nhận diện xe | không đo được / có hại trên val | xe máy recall 0,55 qua track (0,69 từng ảnh), ô tô 0,88–0,94; luật nối 3 đúng / 4 nhầm. Fine-tune trên dữ liệu camera TP.HCM: xe máy 0,06, **không dùng** | không đạt |

## 5. Hạn chế phải ghi trong paper

1. **Nhãn:**
   - do LLM đề xuất, người mới duyệt một phần (103 mục chờ Nhân);
   - test có thể thiếu 4–7 biển;
   - 4 vùng kết thúc ở "biển cùng họ", trái ontology;
   - nhãn RoadBuddy chưa duyệt (chỉ dùng train);
   - nhãn vi phạm mới là đề xuất.
2. **Quy mô nhỏ:** 55 vùng test. Nhiều CI rộng; val 23 vùng chỉ đọc xu hướng.
3. **Biên 1 s** (AUDIT B8): phân tích độ nhạy làm sau khi thấy test (T7), kết luận không đổi.
4. **0 ca bác bỏ:** quan hệ bác bỏ và biển hết cấm chỉ được kiểm bằng tình huống.
5. **Perception chưa tối ưu tốc độ:** claim "rẻ hơn" chỉ đúng phía VLM.
6. **Đếm thủ công một người** cho P7 / P0 (40 frame).
7. **Không có dữ liệu xe máy dashcam công khai ở Việt Nam:** P7 vẫn là COCO.
8. **Ablation "VLM tự quyết điểm kết thúc":** chỉ một prompt, chốt trước, không tinh chỉnh.
9. **Bộ đọc câu trả lời** chấp nhận cả JSON lẫn dict kiểu Python (Idefics3). Áp như nhau cho mọi model: dựng lại 10 run VLM đơn ra giống hệt, nên chỉ ảnh hưởng run Idefics3 + perception.
10. **Giới hạn 1.024 token** như nhau cho mọi model: Idefics3 đơn bị cắt ở 13–81 / 210 cửa sổ do liệt kê quá nhiều biển.
11. **Idefics3 hỏng do chính model:**
    - trong 145 form biển: 1 câu JSON hợp lệ, 85 câu dict kiểu Python, 39 câu lặp vô hạn / bị cắt, 20 câu chỉ "no.";
    - nói "không áp" 82 / 86 câu đọc được.

    Chạy lại ở ảnh 728 px còn tệ hơn (đọc được 7 / 145), nên không phải do cấu hình ảnh 364 px.
12. **LLaVA-OneVision-7B đơn:** mỗi ảnh khoảng 1.960 token (anyres), nên dùng 12 frame / cửa sổ 16 s thay vì 32 frame để vừa ngữ cảnh 32k của model.
13. **Qwen3.8-27B** dùng bản lượng tử hoá NVFP4 (unsloth) để chạy trên một card 32 GB.
14. **Hai kiểu thất bại khác nhau của VLM đơn:**
    - **InternVL3.5-8B quá dè dặt:** JSON hợp lệ 100 %, nhưng chỉ báo biển ở 5 / 210 cửa sổ;
    - **LLaVA-OneVision bịa nhiều:** báo biển ở 210 / 210 cửa sổ, tổng 795 biển; recall 0,49 nhưng Zone IoU 0,029.
15. **InternVL3.5 đơn** nhận mỗi frame thành một ô 448 px (`crop_to_patches: false`) để 34 ảnh vừa ngữ cảnh. Frame gốc là 640 × 360, nên gần như không mất chi tiết.

## 6. Còn mở

- **Nhân:** xem `README.md`, mục "Việc cần Nhân".
- **Để sau:** nhận diện biển theo thành phần (PLAN §14); bộ phát hiện xe vi phạm (sau khi nhãn được duyệt).
