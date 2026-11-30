# VERDICT: kế hoạch thực nghiệm chính

**Nguồn yêu cầu:** [goal.md](../../goal.md). **Thiết kế chi tiết** (dữ liệu, perception, VLM, latent hub): [DESIGN.md](DESIGN.md). **Bắt đầu:** 28/11/2026. **Nhật ký:** [LOG.md](LOG.md). Mỗi bước làm xong, hoặc làm hỏng, đều ghi vào LOG kèm lệnh đã chạy, commit và đường dẫn kết quả.

**Quy tắc:**
- Một con số chỉ được đưa vào bảng khi có run tương ứng trong `results/verdict/<run>/`, gồm config, commit, log và metrics.
- Không chỉnh tham số trên tập test.
- Không ghi một thí nghiệm là "xong" khi chưa có file kết quả.

Trạng thái mỗi việc: `[ ]` chưa làm, `[~]` đang làm, `[x]` xong (đạt tiêu chí), `[!]` hỏng hoặc bị chặn (lý do ghi trong LOG).

## 0. Bài toán và claim

**Khái niệm.** Một mô hình hiểu luật giao thông khi nó biết ba điều về một biển báo: luật gì, áp dụng ở đâu (từ điểm nào đến điểm nào, cho đường nào), và với cái gì (điều kiện ghi trên biển phụ). Các quy định có thể **chồng lấp**, **bổ sung** hoặc **bác bỏ** nhau.

**Claim của paper:**

| Claim | Thí nghiệm kiểm chứng |
| --- | --- |
| C1. Khái niệm vùng hiệu lực và dataset là bài toán khó: VLM dùng một mình làm không được | §6, thí nghiệm "VLM đơn" |
| C2. Ontology cùng ASP làm kết luận kiểm chứng được và giảm ảo giác | §6: "VLM đơn" có và không có ontology; "VERDICT không ASP" |
| C3. Perception nhỏ, chuyên biệt, cộng VLM nhỏ tốt hơn VLM lớn dùng một mình | §6: VLM 4B có perception so với VLM 27B đơn |
| C4. Cách trao đổi perception–VLM quan trọng; kênh latent tốt hơn kênh văn bản (claim có điều kiện) | §6: kênh văn bản so với kênh latent |
| C5. Kết luận đáng tin: rủi ro bị chặn theo độ phủ, tức là abstain đúng lúc | Đường coverage–risk, tỉ lệ bằng chứng bịa |

## 1. Thu hẹp phạm vi (đề xuất, chờ bạn chốt; trong lúc chờ làm theo bản này)

**Trong phạm vi (được chấm điểm):**
- **Biển cấm theo đoạn:** P.130 (cấm dừng và đỗ), P.131a (cấm đỗ), P.127 (tốc độ tối đa; chỉ chấm vùng, không chấm vi phạm tốc độ). Đầu ra: điểm bắt đầu (xe đi ngang biển), điểm kết thúc và lý do, `open` khi bị cắt cụt.
- **Biển cấm đi vào P.102:** không có vùng; chỉ chấm câu hỏi "biển có áp cho đường xe đang đi không".
- **Quan hệ giữa các quy định:** chồng lấp / bổ sung / bác bỏ, giữa các biển trong phạm vi khi vùng của chúng gặp nhau (§1.1).
- **Biển phụ:** chỉ chấm có hay không có biển phụ và loại biển phụ (giờ, loại xe, chữ). Đọc chữ biển phụ chỉ là thí nghiệm perception, trên bộ star092304; ở 720p chữ không đọc được.

**Ngoài phạm vi (ghi rõ là future work):**
- biển cấm rẽ / quay đầu (P.123*, P.124*) và các biển cấm theo loại xe P.104, P.106a, P.117. Các biển này đã có nhãn trong dataset nhưng không chấm.
- biển theo làn (R.411, R.412, R.415a), phân biệt ngõ hẻm với nút giao, vi phạm (của xe mình và xe khác), tốc độ.

### 1.1 Quy tắc kết thúc và quan hệ (theo chỉ đạo 28/11)

Vùng của biển theo đoạn kết thúc ở nút giao đầu tiên sau điểm đi ngang. Nếu trước nút giao đó xuất hiện biển khác trong phạm vi, quan hệ giữa hai biển thuộc một trong ba loại:

| Quan hệ | Định nghĩa | Ví dụ | Hệ quả cho vùng |
| --- | --- | --- | --- |
| Chồng lấp | Biển mới nhắc lại, hoặc bao trùm / bị bao trùm bởi biển cũ; không thêm ràng buộc mới | P.131a lặp lại; P.131a nằm trong vùng P.130 | Cả hai còn hiệu lực đến nút giao; vùng cũ không bị cắt |
| Bổ sung | Biển mới thêm ràng buộc độc lập (hành vi khác, hoặc thêm điều kiện của biển phụ) | P.127 trong vùng P.131a | Hai vùng cùng tồn tại |
| Bác bỏ | Biển mới thay tham số hoặc chấm dứt biển cũ | P.127 60 sau P.127 80; biển hết hạn chế | Vùng cũ kết thúc tại điểm đi ngang biển mới (lý do `same_family_sign`) |

Quan hệ suy ra được hoàn toàn từ ontology (bảng `interactions` theo cặp mã và tham số). Nhãn quan hệ sinh tự động từ nhãn vùng, rồi người kiểm một mẫu.

## 2. Dữ liệu và cách chia

| Nguồn | Nội dung | Dùng cho | Chia |
| --- | --- | --- | --- |
| **Streetview** (tự quay, 09/09/2026) | 61 clip × 3 phút, 3 chuỗi liên tục, 181,2 phút; 334 quy định đang giữ (mọi mã), 233 trong phạm vi, 129 vùng (sau vòng 4, `data_stats.json`) | Bài toán chính | Theo đoạn liên tiếp của chuyến đi (bảng dưới) |
| RoadBuddy (CC-BY-NC) | 24 clip ngắn, nhãn v2 chưa duyệt đủ | Chỉ để train (adapter và few-shot); không dùng làm test | toàn bộ vào train |
| HF 82 lớp + VNTS (công khai) | Ảnh biển có box | Train / val / test detector và bộ phân loại biển | Theo split gốc của dataset |
| star092304 | 2772 crop biển phụ có nhãn chữ | Perception biển phụ: loại và chữ | Theo biển (gộp crop trùng: `dup_map.json`), 70/15/15 |
| Biển phụ streetview | 111 crop, loại do Nhân duyệt | Val / test bộ phân loại loại biển phụ | Theo split streetview |

**Cách chia streetview:** theo đoạn liên tiếp, để không lọt biển hay đoạn đường giữa các tập.

| Tập | Clip | Số vùng |
| --- | --- | --- |
| train | MOVI1536–1571 (chain1, chain2, đầu chain3) | 52 |
| val | MOVI1572–1579 | 23 |
| test | MOVI1580–1598 | 55 |

Số chi tiết (theo mã, P.102, câu hỏi "áp cho đường mình") được sinh tự động vào `data/verdict_sv/manifest.json` (việc D2).

**Rủi ro:** chuyến đi có thể quay lại cùng một con phố ở các tập khác nhau. Việc D2 phải kiểm bằng cách so ảnh biển và tên phố trên biển phụ.

## 3. Metric (chi tiết và chứng minh ở [METRICS.md](METRICS.md), việc M1)

| Metric | Đo cái gì | Vì sao dùng |
| --- | --- | --- |
| Recall / precision quy định | Tìm đúng quy định: cùng chuỗi, cùng mã, điểm bắt đầu trong ±5 s | Tách lỗi phát hiện khỏi lỗi vùng |
| Zone IoU trên trục thời gian | Độ trùng của vùng [bắt đầu, kết thúc] | Không có GPS hay tốc độ, nên dùng thời gian thay cho mét; vùng `open` chấm riêng |
| Sai số điểm kết thúc (s), độ chính xác lý do kết thúc | Hiểu "đến đâu" | Đúng vào phần khó nhất của bài toán |
| Tỉ lệ vùng sai cho biển không có vùng | Tạo vùng cho P.102 hoặc biển không áp | Lỗi nguy hiểm về mặt pháp lý |
| Balanced accuracy và MCC cho "áp cho đường mình" | Hiểu "cho đường nào" | Lớp lệch (khoảng 2 có : 1 không); accuracy thường sẽ đánh lừa |
| Độ chính xác quan hệ (chồng lấp / bổ sung / bác bỏ) | Hiểu tương tác luật | Khái niệm mới của paper |
| Coverage–risk, AURC | Độ tin cậy khi được phép abstain | Claim C5 |
| Tỉ lệ bằng chứng bịa | Câu trả lời dẫn id không tồn tại hoặc mâu thuẫn perception | Đo ảo giác trực tiếp |
| Tỉ lệ hợp lệ theo ontology | Câu trả lời thỏa ràng buộc của ontology | Claim C2 |

**Thống kê:** khoảng tin cậy 95% bằng bootstrap theo clip (10.000 lần). So hai phương pháp bằng paired bootstrap trên cùng các mục. Độ tin cậy của nhãn: đồng thuận người–mô hình (31 mục; chạy thêm một mẫu sau lượt 4).

## 4. Perception (việc P*): mỗi bộ huấn luyện và kiểm riêng

| Bộ | Nhiệm vụ | Cung cấp cho VLM | Dữ liệu train / đánh giá | Tiêu chí đạt |
| --- | --- | --- | --- | --- |
| P1. Phát hiện biển (YOLO26-M) | Box và lớp biển mỗi frame | Mốc biển có id, crop | HF82+VNTS; kiểm trên streetview val | Recall quy định trên val ≥ hiện tại (0,90 theo track); không giảm mAP trên test gốc |
| P2. Phân loại mã biển (crop) | P.102 / P.130 / P.131a / P.127 / khác; đọc số km/h | Mã kèm xác suất | Crop HF82+VNTS + crop streetview train | Macro-F1 trên crop streetview val > detector |
| P3. Track và điểm đi ngang | Gom box thành biển, ước frame xe đi ngang | `pass_t` kèm sai số | Offset hiệu chỉnh trên train (frame đi ngang do người gán) | Median sai số trên val ≤ 15 frame |
| P4. Sự kiện nút giao (segmentation + bộ phân loại nhỏ) | Thời điểm xe qua nút giao | Danh sách sự kiện có id và crop | Mask2Former + bộ phân loại học trên train | Sai số điểm kết thúc trên val: ≥ 60% trong ±3 s, sớm ≤ 15% |
| P5. Biển phụ | Có / không, loại (giờ / loại xe / chữ) | Loại kèm crop | star092304 + streetview train | Accuracy loại trên streetview val ≥ 0,7 |
| P6. Hình học "áp cho đường mình" | Biển ở bên nào, có nằm trên đầu dải phân cách hay đảo không, cột có ở mép đường mình không | Đặc trưng dạng số | Tính trực tiếp từ segmentation (không train) | Đặc trưng có tương quan với nhãn trên train (báo AUC) |

**Kênh trao đổi với VLM (việc C*):**
- **Văn bản:** gói JSON có id cho mọi bằng chứng, kèm crop.
- **Ảnh đánh dấu:** frame vẽ box và id lên ảnh (set-of-mark).
- **Latent hub:** đặc trưng perception đưa qua một adapter nhỏ (MLP hoặc Q-Former) thành soft token chèn vào Qwen3.5-4B; train LoRA bằng unsloth trên tập train.

## 5. Suy luận: validator và ASP (việc R*)

VLM chỉ điền form theo schema của ontology (mã, áp hay không, biển phụ, id sự kiện kết thúc, quan hệ). Validator kiểm form. ASP (clingo) suy ra vùng theo `Term(code)` và bảng quan hệ, và trả `Abstain` khi thiếu một tiền đề.

Phải viết rõ ([REASONING.md](REASONING.md)):
1. Phép suy luận vùng.
2. **Tính đúng:** nếu mọi sự kiện đầu vào đúng thì mọi kết luận đúng.
3. **Cận rủi ro:** P(kết luận sai) ≤ tổng xác suất sai của các tiền đề được dùng (cận hợp).
4. Ngưỡng abstain được hiệu chỉnh trên val.

## 6. Thí nghiệm (gọi bằng tên, không dùng ký hiệu)

**Tham chiếu không dùng VLM:**
- **"Chỉ khi thấy biển":** vùng là khoảng thời gian còn thấy biển.
- **"Đến nút giao kế":** mọi biển đều có vùng, kết thúc ở sự kiện nút giao kế tiếp.
- **"Perception + luật":** perception kết hợp ontology và ASP; câu hỏi loại I lấy giá trị mặc định.

**Thí nghiệm theo goal.md:**

| # | Tên | Mô hình | Biến thể |
| --- | --- | --- | --- |
| 1 | **VLM đơn** | Qwen3.5-4B, Qwen3.5-9B, Qwen3.8-27B (NVFP4 trên 1×5090, hoặc FP8 chia 2 GPU) | Không ontology (VLM trả thẳng vùng) / có ontology (VLM điền form, ASP suy vùng) |
| 2 | **VLM + perception, kênh văn bản** | Qwen3.5-4B (có thời gian thì thêm 9B) | Có / không perception; văn bản / ảnh đánh dấu |
| 3 | **VERDICT, kênh latent** | Qwen3.5-4B + adapter | So với #2 kênh văn bản |
| 4 | **Ablation VERDICT** | như #3 | Không ASP; không abstain; không quy tắc quan hệ; không điểm đi ngang (bắt đầu vùng từ lúc thấy biển) |

Mọi run đều: chỉnh trên val, chạy test một lần, ghi kết quả thô (câu trả lời VLM) để tính lại metric offline.

## 7. Danh sách việc và tiêu chí xong

| Id | Việc | Tiêu chí xong | Trạng thái |
| --- | --- | --- | --- |
| S0 | Server: repo, env `verdict` (vLLM, clingo, ultralytics), dữ liệu | `pytest` pass trên server; vLLM Qwen3.5-4B trả lời 1 câu hỏi kèm ảnh | [x] 29/11 |
| D1 | Áp 21 đề xuất sửa nhãn (xem frame từng cái) | Mỗi đề xuất ghi áp / không áp kèm lý do trong `inventory/corrections_decisions.json` | [x] 9 áp, 5 giữ nhãn người, 1 bác bỏ, 6 không đổi |
| D2 | Manifest và split | `data_stats.json`; script tái tạo được; đã kiểm trùng phố giữa các tập | [~] còn kiểm trùng phố |
| D3 | Bảng quan hệ trong ontology và nhãn quan hệ tự sinh | Có test; danh sách cặp kèm quan hệ; 20 cặp được người kiểm | [~] luật và nhãn xong; chờ người kiểm `relations_check.csv` |
| M1 | METRICS.md cùng code metric | Unit test cho từng metric; bootstrap CI | [x] |
| P1 | Detector | Recall quy định trên val ≥ hiện tại | [x] giữ E1, không train lại (recall theo nhóm trên val 0,87–0,91) |
| P2 | Phân loại mã biển | Macro-F1 trên val > detector | [x] 0,79 so với 0,68 (test 0,78 so với 0,73) |
| P3 | Điểm đi ngang | Median sai số trên val ≤ 15 frame | [x] val 5, test 9 frame |
| P4 | Ứng viên nút giao | (đổi 29/11) độ phủ điểm kết thúc trên val ≥ 0,8 | [x] heuristic lỏng: val 0,85, test 1,00, 9,3 ứng viên/phút; bộ học được thất bại |
| P5 | Loại biển phụ | Accuracy loại trên val ≥ 0,7 | [ ] |
| P6 | Hình học "áp cho đường mình" | Báo AUC trên train | [ ] (đặc trưng hình học đã đưa vào latent hub) |
| C1 | Kênh văn bản | Chạy được trên val, đầu ra đúng schema | [x] `run_vlm_perception.py` (v3) |
| C2 | Kênh ảnh đánh dấu | như trên | [ ] |
| C3 | Kênh latent | như trên | [~] code xong, chưa train |
| R1 | ASP: vùng, quan hệ, abstain; REASONING.md | Test ASP pass; có chứng minh tính đúng | [x] |
| X1 | VLM đơn × 3 model × có / không ontology | metrics trên test kèm CI | [~] 4B và 9B trên val xong; 27B chưa chạy được |
| X2 | VLM + perception (văn bản) | như trên | [~] v1, v2 trên val; v3 đang chạy |
| X3 | Kênh latent so với text + LoRA | như trên | [ ] |
| X4 | Ablation | như trên | [ ] |
| F1 | Tổng hợp: bảng và kết luận claim nào đúng, claim nào sai | `RESULTS.md` | [ ] |

## 8. Ablation theo từng perception: thêm / bớt từng bộ (yêu cầu 29/11)

**Câu hỏi:** mỗi bộ perception mang lại gì, phải trả gì, và có lợi thật hay chỉ là đánh đổi.

**Cách làm:**
- **Nền:** kênh văn bản zero-shot (`run_vlm_perception.py`, Qwen3.5-4B, ngưỡng chọn trên val). Ablation không cần train, nên rẻ và kiểm soát được.
- **Bớt (leave-one-out):** bỏ từng bộ khỏi hệ đầy đủ.
- **Thêm (add-one):** thêm từng bộ chưa có trong hệ cơ bản (P5, OCR, P7).
- **Kênh latent:** dùng token rỗng cho từng bộ lúc suy luận.
- Mọi biến thể chạy trên val để đọc xu hướng, rồi chạy test một lần.

| Bộ | Biến thể "bớt" | Biến thể "thêm" |
| --- | --- | --- |
| P2 phân loại mã | mã lấy từ detector | — |
| P3 điểm đi ngang | độ lệch 0 (frame cuối còn thấy) và bắt đầu từ lúc thấy biển | — |
| P4 ứng viên nút giao (segmentation) | không có segmentation: ứng viên lấy đều mỗi 2 s trong 120 s sau điểm đi ngang, VLM tự phán | — |
| Gợi ý segmentation trong prompt | bỏ dòng gợi ý | — |
| P5 loại biển phụ | — | thêm loại biển phụ (kèm xác suất) vào gói biển |
| P5b OCR nháp | — | thêm bản nháp OCR (kèm độ tin cậy) vào gói biển |
| P7 giao thông hỗn hợp | — | nối các mảnh track biển bị xe che + tóm tắt giao thông quanh biển trong gói |

**Đo cho mỗi biến thể** (cùng một script):

| Nhóm | Metric |
| --- | --- |
| Độ chính xác | Zone IoU đầu–cuối, đúng ở IoU ≥ 0,5, kết thúc sớm, BA "áp cho đường mình", độ chính xác mã, độ chính xác loại biển phụ (với P5) |
| Chi phí | số lần gọi VLM, tổng token đầu vào, thời gian GPU cho VLM (giây), số mốc biển (P7 làm thay đổi số này) |
| Độ tin cậy | tỉ lệ bằng chứng bịa (id không có trong gói), tỉ lệ VLM trả lời ngược perception (ví dụ đổi mã khi P2 rất chắc), tỉ lệ ASP abstain |

**Kết luận cho mỗi bộ** theo quy tắc cố định, dựa trên khoảng tin cậy paired bootstrap:
- **"Lợi thật":** tăng độ chính xác (CI không chứa 0) và chi phí không tăng, **hoặc** độ chính xác không giảm mà chi phí giảm.
- **"Đánh đổi":** tăng độ chính xác nhưng tăng chi phí, hoặc ngược lại.
- **"Không đo được":** CI chứa 0 và chi phí như nhau.

**Kết quả:** `experiments/verdict/ABLATION_PERCEPTION.md`, sinh bởi `make_ablation_perception.py` từ các run `abl_*`.

**Trạng thái (29/11):** [x] cài cờ cho runner; [x] chạy val; [x] chạy test; [x] bảng và kết luận (`ABLATION_PERCEPTION.md`). Chưa làm: biến thể latent token rỗng theo từng bộ (chỉ có bộ nút giao, xem T5 trong `RESULTS_TABLES.md`).

## 9. Kiểm chứng ontology: đáng tin, mọi path có ích và đều đi tới được (yêu cầu 29/11)

**Mục tiêu:** chứng minh ontology + ASP đúng và không thừa:
- mọi path (mã → loại phạm vi → điểm kết thúc / quan hệ → luật ASP) đều nhất quán;
- mọi path đều được ít nhất một ca đi tới;
- mọi luật đều thật sự được kiểm;
- kết luận của ASP trùng với một bản cài đặt độc lập của văn bản luật.

| Bước | Kiểm gì | Cách làm | Tiêu chí đạt |
| --- | --- | --- | --- |
| O1. Nhất quán tĩnh | Mọi tham chiếu trong ontology đều tồn tại | Script duyệt YAML: `extent.kind`, `ends_at`, `terminates`, `family`, `action_includes`, `supplements_allowed`, `detector_classes` đều trỏ tới mục đã định nghĩa | 0 tham chiếu treo |
| O2a. Path có ca kiểm | Mỗi path (mã, loại kết thúc) và mỗi quan hệ có ít nhất một tình huống ASP | Sinh tự động: mỗi cặp (mã trong phạm vi, loại sự kiện kết thúc) → một tình huống (biển + sự kiện) có kết quả mong đợi theo luật. Mỗi quan hệ chồng lấp / bổ sung / bác bỏ → một tình huống | 100% path có ca, mọi ca pass |
| O2b. Path đi tới được trong dữ liệu thật | Path nào xảy ra trên streetview, path nào không | Đếm trên nhãn và trên dự đoán (lý do kết thúc, quan hệ, abstain theo lý do) | Bảng phủ; path không xuất hiện ghi rõ là "chỉ kiểm bằng tình huống" (ví dụ bác bỏ, biển hết hạn chế) |
| O2c. Mã đi tới được từ perception | Mã nào detector đề xuất được | `ontology_class_coverage.py` | Mã không có lớp detector ghi là "không quan sát được" |
| O3a. Mọi luật đều được kiểm | Phá từng luật thì phải có test fail | Mở rộng `asp_mutation_check.py` sang `relations.lp` (mỗi luật quan hệ, no-zone, applies một mutant) | Mutation score 100% (không mutant nào sống sót) |
| O3b. Kiểm sai khác (differential) | ASP trùng với một bản cài đặt độc lập bằng Python của Điều 26 + quy tắc 28/11 | Sinh ngẫu nhiên N = 5.000 chuỗi biển / sự kiện / quan hệ / "áp cho đường mình"; so vùng, quan hệ, abstain giữa ASP và bản Python | 0 khác biệt; khác biệt nào thì sửa và thêm thành tình huống |
| O3c. Đúng văn bản luật | Mỗi mục trong phạm vi khớp QCVN 41:2024 | Người (Nhân) đối chiếu điều khoản, ghi `verified: true` kèm trích dẫn | 4 mã trong phạm vi + DP.135 đã kiểm |
| O4. Báo cáo | | `experiments/verdict/ONTOLOGY_CHECK.md` sinh tự động | Có bảng cho O1–O3 |

**Trạng thái (29/11):** [x] O1  [x] O2a  [x] O2b  [x] O2c  [x] O3a  [x] O3b  [ ] O3c (người: Nhân)  [x] O4 → `ONTOLOGY_CHECK.md` (`scripts/ontology_check.py --mutation`)

## 10. Kênh latent v3: thiết kế lại cách trao đổi perception → VLM (yêu cầu 29/11)

**Lý do:** v2 (hub encoder + pooler) và hub MLP chưa hơn kênh văn bản có LoRA; chênh lệch giữa các lần chạy lớn ngang chênh lệch giữa các phương pháp. Việc này phải nghiên cứu kỹ trước khi thiết kế lại.

| Bước | Nội dung | Tiêu chí xong |
| --- | --- | --- |
| L1. Research sâu | Chữ làm mất gì của từng perception (giá trị liên tục, phân phối xác suất, bản đồ không gian, mẫu thời gian), nên cần latent; chỗ nào chữ đã đủ. Adapter phù hợp cho từng loại. Cách chèn ngoài soft token đầu vào: cross-attention có cổng chèn vào lớp LLM, attention khởi tạo 0, deep prompt nhiều lớp, chèn vào KV cache, chỉ chèn ở lớp giữa. Cách train để kênh latent thực sự được dùng: chưng cất từ kênh chữ, căn chỉnh tương phản, information bottleneck | `LATENT_V3_RESEARCH.md` có trích nguồn (đang chạy) |
| L2. Probe "chữ hay latent" cho từng perception | Huấn luyện probe đọc lại đại lượng (ví dụ độ rộng đường theo thời gian, vị trí biển) từ (a) chữ, (b) token latent; chỉ dùng latent cho đại lượng mà chữ làm mất | Bảng quyết định cho từng perception |
| L3. Thiết kế v3 | Adapter riêng cho từng perception + cách chèn được chọn theo L1/L2; thử cả sửa lớp bên trong (cross-attention có cổng) | Code + test |
| L4. So sánh | v3 so với v2, hub MLP, chữ viết thành chữ, kênh chữ; ≥ 3 seed; xáo đặc trưng / token rỗng; ablation từng perception | Bảng có CI; kết luận claim C4 đúng hay sai |

## 11. Đối chiếu lại goal.md (29/11, theo yêu cầu "xem kĩ lại")

| Yêu cầu trong goal.md | Hiện trạng | Thiếu gì |
| --- | --- | --- |
| Gom dữ liệu, chia train / val / test | Xong (DESIGN §1, `configs/datasets/streetview_splits.yaml`, AUDIT A) | — |
| Metric: là gì, vì sao, kiểm định ở đâu, vì sao đúng | Xong (METRICS.md, REASONING.md) | Cập nhật AUROC nút giao là metric chính khi so kênh |
| **Mỗi perception được huấn luyện tốt, kiểm chứng đúng** | P1, P2, P3, P4 có số trên tập giữ lại | **P5 yếu** (loại biển phụ trên streetview test 0,435); **OCR yếu** (CER 0,56–0,67); **P7 chưa đo** trên dữ liệu VN (xe máy), không fine-tune; **P0 chưa đo** riêng (chỉ đo gián tiếp qua độ phủ P4); **P6 chưa đo** AUC. Thiếu một bảng chất lượng perception đầy đủ |
| VLM tận dụng tối đa thông tin perception | Kênh văn bản zero-shot, LoRA text, text serial2 | — |
| ASP: phép toán, chứng minh gì, tin cậy gì | REASONING.md; kiểm chứng ontology §9 đang làm (so sánh ngẫu nhiên: 0/2.000 khác biệt) | Hoàn tất §9 |
| Thí nghiệm 1: VLM đơn, có / không ontology, 4B / 9B / 27B | Xong (T1) | — |
| Thí nghiệm 2: có / không perception trên 4B | Xong (T1 so với T2; ablation theo bộ trong `ABLATION_PERCEPTION.md`) | — |
| Thí nghiệm 3: latent hub so với kênh văn bản | Đã thử hub chung (v2) và chỉ bộ nút giao (v3b, v3bd): không hơn văn bản | **Theo chỉ đạo mới: làm latent tốt cho từng perception một, kiểm chứng riêng, rồi mới gắn dần từng bộ** (§12) |
| Claim "mô hình nhỏ chuyên biệt rẻ hơn" | Có dữ liệu thô (cost.json, `secs` / `prompt_tokens` trong raw của VLM đơn) | **Chưa có bảng chi phí**: tham số, thời gian train, VRAM, thời gian suy luận / token, so với 27B |
| Claim "giảm hallucination" | Pipeline: 0 % bịa id | **Chưa có số so sánh** với VLM đơn (`unknown_ids`, vùng sai, precision) |
| Tổng hợp: claim nào đúng, claim nào sai | Chưa | `RESULTS.md` |

## 12. Latent theo từng perception (chỉ đạo 29/11: làm tốt từng bộ một rồi mới gắn)

Mỗi bộ đi qua cùng 3 cổng, theo thứ tự; bộ nào không qua thì dùng văn bản cho bộ đó ("chỗ nào không cần latent").

| Cổng | Kiểm gì | Tiêu chí qua |
| --- | --- | --- |
| G1. Có thông tin ngoài văn bản không | Probe nhỏ (logistic / MLP, train trên train, chọn trên val) dự đoán mục tiêu của bộ đó từ (a) đặc trưng thô, (b) các trường văn bản của bộ đó, (c) cả hai | (c) hơn (b) có ý nghĩa trên val (paired bootstrap). Không qua → bộ đó không cần latent |
| G2. Adapter riêng đã train tốt | Chỉ bộ đó dùng latent, các bộ khác dùng văn bản serial2; 3 seed; đối chứng token rỗng / xáo | Metric của bộ đó (biển: BA "áp cho đường mình", đúng mã; nút giao: AUROC; biển phụ: đúng loại) hơn đối chứng rỗng (CI không chứa 0) |
| G3. Hơn văn bản cùng lượng thông tin | So với LoRA serial2, cùng seed | CI của hiệu không chứa 0 theo hướng tốt |

| Bộ | Đặc trưng thô | Mục tiêu | Ghi chú |
| --- | --- | --- | --- |
| **Biển = biển chính + biển phụ đi kèm** (P1 crop, P2 xác suất, P6 hình học, P5 crop + loại, OCR nháp) | embedding crop biển chính 1280-d × 3, 15 số hình học, embedding crop biển phụ, xác suất loại biển phụ | đúng mã, "áp cho đường mình", loại biển phụ | Gộp theo chỉ đạo 29/11: biển phụ thuộc về biển chính nên chung một bộ. Làm sau khi train lại P5. Feature ceiling cũ: crop embedding thêm khoảng +0,007 BA
| Nút giao (P0 / P4) | chuỗi 9 × 18 tỉ lệ lớp segmentation | nút giao hay không | Đã làm v3b: không qua G3 |
| Giao thông (P7) | track xe quanh biển | biển bị che / loại xe | Chưa có mục tiêu có nhãn: cần quyết định |
| Điểm đi ngang (P3) | một số (thời điểm) | — | Không cần latent: đại lượng rời rạc, văn bản chính xác tuyệt đối |

Sau đó gắn dần: chỉ những bộ đã qua G2, thêm từng bộ một, mỗi bước so với bước trước (paired, cùng seed).

**Trạng thái §12 (29/11):** biển (+ biển phụ) không qua G1 (`latent_g1.json`); nút giao không qua G2 / G3 (v3b, v3bd); P7 chưa có mục tiêu có nhãn và tự nó còn yếu; P3 không cần. Không bộ nào qua → không gắn dần; văn bản là đủ (LOG 29/11).

**Quyết định 29/11 (người dùng):** (1) perception: train lại P5, đo P7 và P0 trên mẫu có nhãn, OCR báo đúng mức hiện tại; (2) latent: gộp biển chính + biển phụ thành một bộ "biển"; thứ tự: kiểm chứng ontology xong → train lại P5 → bộ biển qua G1–G3 → gắn với bộ nút giao (đã có v3b).

## 13. Thứ bậc metric: đo từng phần → metric cuối (chốt 29/11, theo METRICS.md) và bài toán xe vi phạm

### 13.1 Thứ bậc

| Tầng | Đo gì | Metric (định nghĩa ở METRICS.md) | Bảng |
| --- | --- | --- | --- |
| **1. Từng perception** | P1 phát hiện biển, P2 mã, P3 điểm đi ngang, P4 / P0 ứng viên nút giao, P5 biển phụ, P5b OCR, P7 nhận diện xe | P1 recall theo nhóm; P2 đúng mã theo biển; P3 sai số median (s); P4 phủ điểm kết thúc ±3 s + số ứng viên / phút; P0 vạch qua đường P / R; P5 đúng loại + có / không; OCR CER; **P7 recall / precision theo loại xe (xe máy, ô tô) + độ chính xác nối mảnh** | RESULTS.md §3 |
| **2. Từng bước suy luận** | xác nhận nút giao, áp cho đường mình, mã, điểm kết thúc, quan hệ, biển phụ, **vi phạm** | AUROC / NLL nút giao; BA + MCC + coverage "áp"; đúng mã (đã khớp); sai số điểm kết thúc (median, ±3 s, sớm, muộn); tỉ lệ vùng sai; **độ chính xác quan hệ**; **đúng loại biển phụ đầu–cuối**; **vi phạm: precision / recall theo xe** | T2, T6, **T8** |
| **3. Metric cuối** | toàn hệ: luật nào, áp ở đâu, từ đâu đến đâu | **Zone IoU đầu–cuối** (bỏ sót / abstain = 0), CI bootstrap theo clip; báo kèm tỉ lệ vùng sai (vì IoU đầu–cuối không phạt vùng thừa) | T1, T2 |
| Độ tin cậy | — | AURC (coverage–risk), tỉ lệ bằng chứng bịa, tỉ lệ hợp lệ theo ontology | **T8**, COST_HALLUCINATION.md |
| Chi phí | — | số lần gọi VLM, token, thời gian GPU (cả perception), tham số | COST_HALLUCINATION.md |

### 13.2 Xe vi phạm (người dùng yêu cầu 29/11; trước đó ghi là ngoài phạm vi)

- **Định nghĩa đo được từ dashcam:** trong vùng P.130 (cấm dừng, đỗ) hoặc P.131a (cấm đỗ) mà hệ đã suy ra, một **xe khác đang dừng hoặc đỗ** bên lề phía biển áp dụng là ứng viên vi phạm.
  - Với P.131a, chỉ tính đỗ: xe đứng yên, không có người lái, không ở làn chạy.
  - Với P.130, tính cả dừng.
  - Xe mình: không đo (không có tốc độ / GPS). Vi phạm tốc độ của P.127: không đo.
- **Cần:**
  - (1) P7 nhận diện xe tốt hơn (xe máy recall hiện 0,55);
  - (2) xác định xe đứng yên so với mặt đường khi xe mình đang chạy (vị trí box trôi theo luồng quang học của cảnh, không theo dòng xe);
  - (3) bên đường so với biển;
  - (4) **nhãn vi phạm**, hiện chưa có.
- **Nhãn:** gán trên các vùng vàng của test (và val để chỉnh). Mỗi vùng ghi danh sách xe đỗ / dừng bên lề (loại xe, khoảng thời gian thấy). Agent đề xuất, Nhân duyệt.
- **Metric:** precision / recall theo xe vi phạm (ghép theo thời gian ±2 s và loại xe), và theo vùng: vùng có ≥ 1 vi phạm, tính BA.
- **Trạng thái:** [ ] protocol nhãn; [ ] nhãn val / test; [ ] fine-tune P7 xe máy (cần box); [ ] bộ phát hiện xe đứng yên; [ ] chấm.

## 14. Nhận diện biển theo thành phần (đề xuất của nhóm, 29/11)

**Ý tưởng:**
- Không phân loại thẳng ra mã (P.130, P.131a, P.127 50, …).
- Nhận diện **loại biển** theo hình và màu: cấm = vòng đỏ, hiệu lệnh = tròn xanh, nguy hiểm = tam giác, hết cấm = vạch chéo xám.
- Sau đó nhận diện **các thành phần hình vẽ** bên trong: chữ "P", một vạch chéo hay chữ X, chữ số, hình xe (ô tô, tải, xe máy), mũi tên rẽ / quay đầu.
- Ontology ghép thành phần → ý nghĩa (hành vi bị cấm, tham số). Biển tốc độ đọc **số** thay vì học mỗi giá trị một lớp.

**Lợi ích kỳ vọng:**
- Tổng quát cho biển mới hoặc biển ít mẫu (biển ghép, biển địa phương), miễn là thành phần đã biết.
- Ít phụ thuộc bảng mã.
- Khớp với triết lý VERDICT: perception báo dữ kiện quan sát được, ontology / ASP suy ra luật.

**Cần làm:**
1. Thêm trường `components` cho mỗi mục ontology. Ví dụ:
   - P.131a = {nhóm: cấm, nền: xanh, vạch: một chéo, ký hiệu: không};
   - P.130 = {cấm, nền xanh, vạch X};
   - P.127 = {cấm, nền trắng, số: tốc độ};
   - P.102 = {cấm, nền đỏ, vạch ngang trắng}.

   Kiểm bằng ontology_check: không có hai mã trùng tổ hợp thành phần.
2. **Nhãn thành phần suy từ mã** (nhãn yếu, không cần gán tay) cho các bộ đã có: HF 82 lớp, VNTS, crop streetview của P2.
3. **Model:** yolo11s-cls backbone + nhiều đầu, gồm nhóm (5), nền (4), vạch (3), ký hiệu (k lớp), có số hay không. Số tốc độ do bộ đọc chữ số đọc trên crop (PP-OCR rec hoặc đầu phân loại 2 chữ số).
4. **Ghép mã** bằng ontology: tra tổ hợp thành phần → mã (hoặc "biển cấm chưa có trong ontology, hành vi = …").

**Đánh giá** (cùng metric P2: đúng mã theo biển trên val / test streetview):
- (a) Biển đã thấy: thành phần + ghép so với P2 hiện tại (0,80 / 0,80).
- (b) **Tổng quát:** bỏ hẳn một số mã khỏi train (ví dụ P.131b, P.131c, P.127 60, một biển cấm loại xe) rồi đo xem có ghép đúng không. P2 kiểu cũ không làm được việc này.
- (c) **Biển tốc độ:** đọc số so với phân loại theo giá trị.
- Đầu–cuối: chạy lại VLM + perception với mã từ bộ mới, chấm theo thứ bậc metric §13.

**Trạng thái:** [ ] trường components + kiểm; [ ] nhãn yếu; [ ] train; [ ] đánh giá (a)(b)(c); [ ] đầu–cuối.
