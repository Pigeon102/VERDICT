# VERDICT: vùng hiệu lực của biển báo theo luật từ video dashcam (proposal, bản 2)

Nhóm 6, Đồ án Tổng hợp HK261, Trường Đại học Bách khoa, ĐHQG TP.HCM. Nguyễn Thiện Nhân, Đặng Võ Minh Nhựt. Bản ngày 22/11/2026.

Bản này viết lại [proposal.md](../../proposal.md) theo những gì nhóm đã làm và đã đo được tới nay. Bản cũ vẫn giữ để đối chiếu. Mục 12 liệt kê những điểm đã đổi so với bản cũ.

Từ 22/11/2026, nhóm **không chia M1 / M2 thành hai giai đoạn nữa**. Vùng hiệu lực và kết luận tuân thủ là hai đầu ra của **cùng một hệ thống**, làm và đánh giá cùng lúc trên cùng bộ dữ liệu. Kế hoạch chung nằm ở [docs/final/05_ke_hoach.md](05_ke_hoach.md).

---

## 1. Tóm tắt

Từ một video dashcam, VERDICT xác định **mỗi biển báo quy định có hiệu lực ở đâu**: bắt đầu từ đâu, kết thúc ở đâu và vì sao, áp cho làn nào và loại xe nào, rồi từ đó kiểm tra **xe nào vi phạm**: xe mình (xe ghi hình) và các xe khác trong vùng. Mọi kết luận phải truy ngược được về bằng chứng trong video và điều khoản của QCVN 41:2024. Khi không đủ bằng chứng, hệ thống từ chối kết luận thay vì đoán.

Cách làm là neuro-symbolic:
- các mô hình perception tạo **bằng chứng có ID**;
- mô hình ngôn ngữ-thị giác (VLM) chỉ **điền một biểu mẫu** từ bằng chứng đó;
- **ontology** QCVN 41:2024 kiểm tra câu trả lời;
- **ASP** (clingo) quyết định vùng hiệu lực và vi phạm.

Bối cảnh là giao thông hỗn hợp ở Việt Nam: nhiều xe máy, ngõ hẻm dày, biển theo làn và theo loại xe.

---

## 2. Bài toán

**Đầu vào.**
- Video từ một camera dashcam, chỉ RGB.
- Dải chữ in trên video (tốc độ, giờ, GPS) nếu có. GPS chỉ dùng làm đáp án tham chiếu, không đưa vào hệ thống.

**Đầu ra 1: vùng hiệu lực.** Mỗi quy định được biểu diễn bằng:

| Thành phần | Ý nghĩa |
| --- | --- |
| `code`, `param` | Mã biển theo QCVN và tham số, ví dụ P.127 với 70 km/h |
| `s_start` | Vị trí xe đi ngang biển, tính dọc theo đường |
| `s_end`, `end_event` | Điểm kết thúc và lý do: nút giao, biển hết, biển cùng họ thay thế, hoặc `open` nếu còn hiệu lực khi video hết |
| `lane_scope`, `vehicle_scope` | Làn và loại xe chịu quy định |
| Vùng trên mặt đường | Các pixel mặt đường thuộc phần đường cùng chiều, có s ∈ [s_start, s_end) |
| Trace | ID bằng chứng và điều khoản luật dẫn tới kết luận |

**Đầu ra 2: kết luận tuân thủ.** Với mỗi xe v (xe mình hoặc xe khác) và mỗi quy định R đang có hiệu lực tại vị trí của xe: `Violation`, `Compliant` hoặc `Abstain`, kèm lý do và bằng chứng. Đầu ra 2 dùng trực tiếp đầu ra 1, nên hai phần được làm và chấm cùng nhau.

**Phạm vi mã (chốt 25/10):** 9 mã P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a; thêm P.127b/c và R.412 cho luật theo làn và loại xe. Ontology có nhiều mã hơn, nhưng chỉ các mã này được gán nhãn và chấm điểm. Các loại vi phạm được kiểm tra nằm ở V8.

---

## 3. Các vấn đề nghiên cứu

Mỗi vấn đề trình bày theo cùng một khuôn: vấn đề là gì, vì sao khó, nhóm đang làm thế nào, đã có kết quả gì, còn mở gì.

### V1. Vùng hiệu lực phải theo luật, không theo khung hình

- **Vấn đề:** cần xác định vùng hiệu lực bắt đầu và kết thúc ở đâu theo đúng QCVN 41:2024.
- **Vì sao khó:**
  - Biển đã khuất khỏi khung hình nhưng quy định vẫn còn hiệu lực.
  - Điểm kết thúc tùy loại biển: nút giao, biển hết, biển cùng họ thay thế.
  - Có ngoại lệ:
    - ngõ hẻm không kết thúc vùng (Điều 26.9);
    - biển cấm đi vào P.101/P.102 không có vùng, chỉ có ràng buộc tại điểm đi vào (Điều 26.3);
    - vùng bắt đầu từ chỗ xe đi ngang biển, không phải lúc camera thấy biển.
- **Cách làm:**
  - Mỗi biển trong ontology khai báo kiểu vùng, các sự kiện kết thúc, biển phụ được phép và điều khoản gốc.
  - ASP suy ra vùng từ các sự kiện trên trục s.
  - Vùng chưa kết thúc khi video hết được ghi là `open` (censoring).
- **Đã có:**
  - Đặc tả vùng hiệu lực ([docs/design/M1_dac_ta.md](../design/M1_dac_ta.md)).
  - Ontology 53 biển + 7 biển phụ; bộ luật ASP với 48 test.
  - Khi rà nhãn Gemini, nhóm phát hiện 5/7 điểm kết thúc nằm ở nút giao *trước* chỗ xe đi ngang biển. Phát hiện này cho thấy cần định nghĩa chặt điểm bắt đầu.
- **Còn mở:**
  - Chốt cách chấm P.101/P.102: chấm như ràng buộc tại một điểm, hay đưa ra ngoài phạm vi vùng.
  - Chưa có bộ tìm nút giao / ngõ hẻm để sinh sự kiện kết thúc.

### V2. Perception phải cho ra đúng từng dữ kiện mà luật cần

- **Vấn đề:** luật cần các dữ kiện cụ thể: mã biển, số trên biển, biển phụ, sự kiện dọc đường. Detector tốt trên benchmark chưa chắc cho ra đúng các dữ kiện này.
- **Vì sao khó:**
  - Biển nhỏ, nằm cao và chỉ rõ trong vài frame.
  - Một biển bị tách thành nhiều track.
  - Lớp của detector không đọc được số.
  - Biển phụ có chữ và hình loại xe.
- **Cách làm:** mỗi dữ kiện có một bộ phận riêng và được đo riêng.
  - Detector YOLO26-M (E1: mAP50:95 0,86, 36 ms mỗi ảnh) kết hợp ByteTrack.
  - OCR đọc số trên ảnh cắt của biển.
  - Luật gộp biển trùng.
- **Đã có** (E3, trên 24 clip, cùng đáp án, không dùng VLM):

  | Dữ kiện | Trước | Sau | Thay đổi |
  | --- | --- | --- | --- |
  | Tìm đúng biển xe đã đi qua | 22/30 | 27/30 | Detector chạy mọi frame, ngưỡng 0,15 |
  | Kết thúc nhầm | 1 | 0 | Biển cùng họ phải cách ≥ 3 s và khác số |
  | Số tốc độ đúng (P.127) | 0/8 | 6/8 | OCR trên ảnh cắt thay cho số đoán từ lớp |

- **Còn mở:**
  - Đọc biển phụ: giờ, loại xe, khoảng cách.
  - Gộp track ngay trong tracker; số track đã tăng từ 82 lên 166.
  - Biển thừa ngoài 9 mã tăng từ 18 lên 39. Hiện không làm sai vùng nhưng làm gói bằng chứng nặng hơn.

### V3. Vai trò của VLM: thẩm phán hay người điền biểu mẫu

- **Vấn đề:** VLM nên làm gì trong pipeline, và cần được cung cấp những gì.
- **Vì sao khó:**
  - VLM trả lời nghe hợp lý nhưng có thể không có căn cứ.
  - Khi chữ (kết quả của detector) và ảnh mâu thuẫn, VLM tin chữ.
- **Cách làm:**
  - Với mỗi biển ứng viên, VLM trả về đúng một quy định ở dạng JSON: mã, tham số, sự kiện kết thúc, ID bằng chứng.
  - Validator kiểm câu trả lời theo ontology, rồi ASP quyết định.
  - So sánh công bằng: mọi cấu hình có cùng schema và cùng danh sách mã biển kèm tên.
- **Đã có** (E6, Qwen3.5-4B, 82 câu hỏi, 41 quy định có nhãn):

  | Cấu hình | Biển nêu đúng | Vùng đúng | Tốc độ đúng |
  | --- | --- | --- | --- |
  | I0: VLM chỉ thấy frame | 15/41 | 1/30 | 0/8 |
  | I1: VLM chỉ thấy ảnh cắt biển | 10/41 | 6/30 | 0/8 |
  | I4: VLM với gói bằng chứng đầy đủ | 28/41 | 20/30 | 1/8 |
  | B0: không VLM, detector + luật (perception cũ) | 30/41 | 22/30 | 0/8 |
  | B0 với perception mới (E3) | 37/41 | 27/30 | 6/8 |

  Đọc bảng:
  - Một mình, VLM không dùng được: nó trích bằng chứng không tồn tại.
  - Có bằng chứng, VLM ngang chứ không hơn detector. Cả 14 lần VLM đổi mã của detector đều sai và đều bị validator chặn.
  - Trong 6 clip P.127, VLM chép số tốc độ có trong chữ thay vì đọc biển trên ảnh.
- **Hệ quả cho thiết kế:**
  - Mã biển lấy từ detector; validator luôn giữ.
  - Số tốc độ do bộ đọc OCR riêng đảm nhận.
  - Giá trị của VLM phải được chứng minh trên những dữ kiện detector không cho được: chữ và hình trên biển phụ, nút giao hay ngõ hẻm, biển có áp cho đường của mình không, và hành vi của xe (dừng, đỗ, chuyển làn).
- **Còn mở:**
  - Benchmark VLM trên các dữ kiện đó (mô hình ≤ 13B).
  - Chạy lại I0–I4 với perception mới.
  - Ngưỡng từ chối (abstain).

### V4. Kiểm chứng bằng luật và từ chối có lý do

- **Vấn đề:** đảm bảo không kết luận nào trái luật hay thiếu căn cứ được chấp nhận.
- **Cách làm:** validator kiểm theo thứ tự: mã có trong ontology, biển phụ được phép, sự kiện kết thúc hợp lệ với loại biển, ID bằng chứng có thật. Sau đó ASP giải; câu trả lời bị từ chối luôn kèm lý do.
- **Đã có:** validator chặn toàn bộ các lần VLM đổi mã sai; ASP có 48 test.
- **Còn mở:**
  - Luật chồng lấn và ưu tiên (defeasible) khi có nhiều biển cùng lúc.
  - Đo độ chính xác của các quyết định được chấp nhận theo mức coverage (đường coverage–accuracy).

### V5. Biết xe đang ở đâu dọc con đường khi chỉ có một camera

- **Vấn đề:** trục s của vùng hiệu lực cần quãng đường thật, không phải số frame.
- **Cách làm:**
  - Đọc tốc độ và giờ từ dải chữ trên video bằng OCR, cộng dồn tốc độ × thời gian thành quãng đường (E5).
  - Visual odometry (ORB + essential matrix trên các điểm tĩnh), lấy độ dài bước từ tốc độ đã đọc.
- **Đã có:**
  - Quãng đường lệch 8% (trung vị) so với GPS trên 17 clip.
  - Hình dạng quỹ đạo lệch 2,7 m (trung vị) so với GPS trên 14 clip.
- **Còn mở:**
  - 3/24 clip có dải chữ bị mờ.
  - 2 clip có hướng trôi 30–45°.
  - Tự tìm vị trí dải chữ trên khung hình.
  - Đo phương án không có telemetry (tốc độ hằng số).

### V6. Đặt vùng xuống mặt đường, dựng làn và định vị xe khác

- **Vấn đề:** để kết luận tuân thủ hỏi được "xe kia có trong vùng không, ở làn nào", vùng phải là một diện tích trên mặt đường chứ không chỉ là một khoảng trên trục s.
- **Vì sao khó:**
  - Chỉ có ảnh từ một camera.
  - Đường đủ kiểu: có dải phân cách, hai chiều không phân cách, đường cong, nút giao, ban đêm.
  - Xe máy che vạch kẻ.
- **Cách làm:**
  - MoGe-2 cho thông số camera và độ sâu theo mét; Mask2Former (Mapillary) phân đoạn mặt đường, vạch kẻ, dải phân cách, lề.
  - Mỗi pixel mặt đường được gán (s, độ lệch ngang) so với quỹ đạo, nên vùng nằm cố định trên đường.
  - Phần đường cùng chiều được cắt theo dấu hiệu, xếp theo độ tin cậy:

    | Dấu hiệu | Tỉ lệ frame |
    | --- | --- |
    | Biển một chiều | 5% |
    | Xe ngược chiều trên cùng mặt đường | 33% |
    | Vạch tim vàng | 1% |
    | Dải phân cách đã chặn sẵn | 61% |

  - Làn: vạch kẻ được khớp thành đường thẳng trên mặt phẳng đường của từng frame, rồi theo dõi qua các frame. Trong nút giao không đoán làn.
  - Xe khác: YOLO + ByteTrack; lấy điểm tiếp đất của xe để biết xe có trong vùng không, ở làn nào, có đứng yên ≥ 2 s không.
- **Đã có:** chạy trên cả 24 clip; video demo tổng hợp `results/zone_videos/VERDICT_demo_full.mp4`.
- **Còn mở:**
  - **Chưa chấm** độ chính xác của làn và của "xe trong vùng". Cần nhãn làn kiểu CULane, khoảng 200 nhãn (xe, frame), và so với một lane detector có sẵn (CLRerNet / UFLDv2).
  - Làn ở khúc cua cần khớp đường cong.
  - Đường hai chiều không có xe ngược chiều lẫn vạch vàng thì chưa tách được phần đường.
  - Trong nút giao lớn, xe cắt ngang bị tưởng là xe ngược chiều.

### V7. Biển theo làn và theo loại xe

- **Vấn đề:** một giàn biển có thể ghi 60 / 50 / 50 cho từng làn (P.127b), hoặc 80 / 60 theo loại xe (P.127c). Ngoài ra có làn dành riêng (R.412), chẳng hạn làn chỉ cho xe máy.
- **Đã có:**
  - Ontology đã thêm P.127b/c, DP.127, R.411, R.412a–p, R.415a/b, S.504, cùng hai trường mới `panels` (ô thứ i của biển áp cho làn i) và `reserved_for` (loại xe được đi). Ghi chép ở [docs/design/lane_signs_ontology_proposal.md](../design/lane_signs_ontology_proposal.md).
  - Hai lỗi tốc độ còn lại của E3 đều là giàn biển P.127c.
- **Còn mở:**
  - Tách giàn biển thành từng ô, đọc số và hình loại xe.
  - Gán ô với làn.
  - ASP áp quy định theo `lane_scope` và `vehicle_scope`.
  - Phân loại loại xe cho từng xe đã theo dõi.
  - Kiểm chứng các entry mới với văn bản gốc (hiện `verified: false`).

### V8. Kết luận vi phạm cho xe mình và xe khác

- **Vấn đề:** từ vùng hiệu lực và trạng thái của từng xe, kết luận `Violation`, `Compliant` hoặc `Abstain`, kèm lý do.
- **Vì sao khó:**
  - Mỗi loại vi phạm cần những dữ kiện khác nhau, và không phải dữ kiện nào cũng quan sát được từ camera.
  - Luật có ngoại lệ: xe buýt dừng ở trạm, xe dừng chờ đèn hoặc vì kẹt xe không vi phạm cấm dừng.
  - Sai số vị trí vài mét có thể biến một xe sát ranh giới thành "vi phạm".
- **Cách làm:** chỉ kiểm tra những vi phạm mà camera cho đủ bằng chứng; ASP kết luận, và mọi tiền đề thiếu đều dẫn tới `Abstain`.

  | Vi phạm | Xe | Dữ kiện cần | Đã có |
  | --- | --- | --- | --- |
  | Đi vào đường cấm (P.101, P.102) | Xe mình | Xe mình đi qua điểm đi vào (trục s, hướng) | Có điểm đi vào |
  | Dừng / đỗ trong vùng cấm (P.130, P.131a) | Xe khác | Xe trong vùng, đứng yên ≥ ngưỡng, không thuộc ngoại lệ | Có xe trong vùng và đứng yên; thiếu ngoại lệ |
  | Đi sai làn dành riêng (R.412) | Xe khác | Làn của xe, loại xe | Có làn; thiếu loại xe |
  | Đi sai làn theo loại xe (P.127c: "các loại phương tiện phải đi đúng làn đường") | Xe khác | Ô biển ↔ làn, loại xe theo ô, làn của xe, loại xe | Thiếu phân tích biển ghép, gán ô ↔ làn |

  **Vi phạm tốc độ nằm ngoài phạm vi** (future work): không có nguồn tốc độ đáng tin cậy. Biển tốc độ vẫn được dựng vùng và gán theo làn. Luồng đầy đủ: [docs/final/02_luong_he_thong.md](02_luong_he_thong.md).

- **Còn mở:**
  - Viết luật vi phạm và ngoại lệ trong ASP.
  - Ngưỡng `Abstain` khi xe nằm gần ranh giới vùng hoặc làn.
  - Nhãn vi phạm để chấm (xem V9, V10).

### V9. Giao thông hỗn hợp: xe máy

- **Vấn đề:** những đặc thù Việt Nam mà các công trình khác không xét:
  - luật theo loại xe và theo làn cho xe máy;
  - xe máy dừng sát lề trong vùng cấm dừng đỗ;
  - biển bị xe máy che;
  - ngõ hẻm dày đặc.
- **Cách làm:** dựa trên V6 (xe trong vùng, làn, đứng yên), V7 (luật theo làn và loại xe) và V8 (luật vi phạm). Mọi thí nghiệm vi phạm đều tách riêng kết quả cho xe máy và ô tô.
- **Còn mở:** toàn bộ phần đánh giá.

  | Thí nghiệm | Nhãn cần | Metric |
  | --- | --- | --- |
  | Xe trong vùng, xe máy và ô tô tách riêng | ~200 cặp (xe, frame) | Precision / recall theo loại xe |
  | Xe đứng yên trong vùng cấm | ~100 đoạn | F1, thời gian dừng |
  | Luật theo làn / loại xe | Các đoạn có R.412, P.127c | Đúng quy định cho từng xe |
  | Ngõ hẻm và điểm kết thúc | Sự kiện nút giao / ngõ hẻm trên video dài | Số kết thúc nhầm của Z1 so với VERDICT |
  | Biển bị che | Tỉ lệ bị che theo biển | Recall theo mức che |

### V10. Dữ liệu và đánh giá

- **Vấn đề:** cần tập kiểm tra để chứng minh phương pháp tốt hơn các cách khác.
- **Vì sao khó:** 24 clip RoadBuddy chỉ dài 4–12 s, nên chỉ 1/42 vùng kết thúc bên trong clip. Tập này không đánh giá được điểm kết thúc.
- **Đang có:**
  - 315 video đang gán nhãn ở vòng 2.
  - 24 clip subset có nhãn sửa (v2), do mô hình đề xuất và nhóm kiểm một phần. Nhân đang xác nhận lại, nên mọi số ở trên sẽ được chấm lại.
- **Còn mở:**
  - Tập video YouTube dài với nhãn người xác nhận: frame xe đi ngang biển, điểm kết thúc, sự kiện nút giao / ngõ hẻm.
  - Nhãn làn, nhãn xe trong vùng và nhãn vi phạm, gán trên cùng các đoạn video với nhãn vùng hiệu lực.
  - Đo độ đồng thuận giữa người gán nhãn.

---

## 4. Câu hỏi nghiên cứu

| RQ | Câu hỏi | Vấn đề | Chứng minh bằng |
| --- | --- | --- | --- |
| RQ1 | Có hình thức hóa được vùng hiệu lực theo luật (bắt đầu, kết thúc, làn, loại xe, censoring) để gán nhãn và chấm được từ video dashcam không? | V1, V10 | Đặc tả + ontology + metric; độ đồng thuận nhãn |
| RQ2 | Bằng chứng có ID cộng kiểm chứng bằng luật có cho vùng hiệu lực đúng hơn VLM end-to-end và các heuristic không? VLM cần được đưa gì, và quyết định những dữ kiện nào? | V3, V4 | Z0, Z1, I0, kiểu MapDR, B0, VERDICT trên cùng tập (mục 7) |
| RQ3 | Từng thành phần perception cải thiện dữ kiện nào và cải thiện kết quả cuối bao nhiêu? | V2, V5 | Ablation từng thành phần (mục 7.2) |
| RQ4 | Biểu diễn vùng trên mặt đường cùng làn có cho phép kết luận vi phạm theo làn và loại xe, cho xe mình và xe khác (đặc biệt xe máy), trong giao thông hỗn hợp không? | V6, V7, V8, V9 | Thí nghiệm vi phạm (V8, V9) |
| RQ5 | Từ chối có lý do có giảm kết luận sai khi bằng chứng thiếu hoặc bị che không? | V4, V8 | Đường coverage–accuracy |

---

## 5. Khoảng trống và đóng góp

**So với các công trình gần nhất:**

| Công trình | Làm gì | Thiếu gì so với VERDICT |
| --- | --- | --- |
| MapDR, CVPR 2025 | Trích luật từ biển, gán luật với làn trên bản đồ HD (hơn 10.000 clip ở Trung Quốc) | Không xác định luật hiệu lực tới đâu dọc đường; không có suy luận luật để kiểm chứng; chủ yếu ô tô |
| Benchmark VLM cho lái xe, arXiv 2503.21505 | Hỏi biển áp cho làn nào | Hỏi trên từng ảnh; không có vùng theo thời gian; không có giao thông hỗn hợp |
| DashCop, WACV 2025 | Vi phạm của xe hai bánh (mũ bảo hiểm, chở ba) | Không xét biển và vùng |
| PAMR (AAAI 2026), DriveLM, DDL | Nhớ quy định sau khi biển khuất; đưa perception vào MLLM; logic luật giao thông | Từng mảnh riêng, không ghép thành vùng theo luật kiểm chứng được |

**Khoảng trống:** chưa có công trình nào xác định vùng hiệu lực theo luật (bắt đầu, kết thúc, làn, loại xe) từ video dashcam đơn, kiểm chứng bằng luật, trong giao thông hỗn hợp nhiều xe máy.

**Đóng góp:**

| # | Đóng góp | Bằng chứng tới nay |
| --- | --- | --- |
| C1 | Bài toán vùng hiệu lực theo luật cùng ontology QCVN 41:2024 có các ngoại lệ (Điều 26.3, 26.9) | Ontology 53 + 7, đặc tả, metric |
| C2 | Phương pháp neuro-symbolic: bằng chứng có ID, VLM điền biểu mẫu, ontology và ASP quyết định và từ chối | E6: VLM một mình 1/30, trong pipeline 20/30 |
| C3 | Perception có ý nghĩa: mỗi thành phần sửa một dữ kiện đo được | E3: tốc độ 0 → 6/8, biển 22 → 27/30, kết thúc nhầm 1 → 0 |
| C4 | Kết luận tuân thủ trong giao thông hỗn hợp: vùng trên mặt đường, làn, luật theo làn và loại xe, xe mình và xe khác (xe máy) | Hạ tầng đã chạy; chưa có luật vi phạm và nhãn |
| C5 | Bộ dữ liệu dashcam Việt Nam có nhãn vùng hiệu lực, xe trong vùng và vi phạm trên cùng các đoạn video | 315 video đang gán, 24 clip subset |

Nhóm **không** claim là mới: nhận diện biển báo, việc đưa kết quả perception vào MLLM nói chung, hay BEV như một phương pháp. Các backbone (YOLO, MoGe, Mask2Former, Qwen) đều có thể thay thế.

---

## 6. Pipeline hiện tại

```text
dashcam video
 → detect_track     YOLO26-M (biển) + ByteTrack; YOLO11m (xe)
 → telemetry        OCR dải chữ: tốc độ, giờ → quãng đường s
 → crop_select      ảnh cắt biển; OCR số tốc độ
 → grouping, ego_s  gộp biển, vị trí xe đi ngang biển trên trục s
 → events           sự kiện: biển cùng họ, biển hết, nút giao (chưa có bộ tìm)
 → scene_graph      bằng chứng có ID
 → packet → VLM     Qwen3.5-4B điền biểu mẫu JSON
 → validate         ontology QCVN 41:2024
 → reason           ASP (clingo): vùng, trạng thái kết thúc, từ chối có lý do
 → geometry         MoGe-2 + Mask2Former + visual odometry: vùng trên mặt đường, làn, xe trong vùng
 → comply           ASP: luật vi phạm + ngoại lệ trên vùng và trạng thái từng xe → Violation / Compliant / Abstain
```

Nguyên tắc chia vai: **perception không suy luận luật; VLM không phán xử; ASP không nhìn ảnh.**

Hạ tầng: chạy trên Kaggle T4 (detector khoảng 17 s mỗi clip) và server RTX 3090.

---

## 7. Đánh giá

### 7.1 So sánh với phương pháp khác (RQ2)

Mọi phương pháp dùng cùng tập kiểm tra và cùng metric: đúng mã biển, đúng trạng thái kết thúc, sai số điểm bắt đầu và kết thúc (m), Zone IoU trên trục s, tỉ lệ kết thúc nhầm.

| Phương pháp | Mô tả | Trạng thái |
| --- | --- | --- |
| Z0 | Vùng = các frame thấy biển | Chưa chạy |
| Z1 | Biển → nút giao kế tiếp; không biết ngõ hẻm, biển hết, biển cấm đi vào | Chưa chạy |
| I0 | VLM end-to-end trên frame | Đã chạy: 1/30 |
| Kiểu MapDR | Trích luật + gán làn, không suy luận vùng theo thời gian | Chưa chạy (dựng lại theo bài báo) |
| B0 | Detector + luật, không VLM | Đã chạy: 27/30 |
| VERDICT | Perception + VLM + validator + ASP | Đã chạy với perception cũ: 20/30 |

**Điều kiện để kết luận:** phải có tập video dài với nhãn người xác nhận (V10).

### 7.2 Ablation perception (RQ3)

| Bỏ thành phần | Dữ kiện bị ảnh hưởng | Kết quả |
| --- | --- | --- |
| OCR số trên ảnh cắt | Tốc độ P.127 | 0/8 thay vì 6/8 |
| Luật gộp biển trùng | Kết thúc nhầm | 1 thay vì 0 (B0) |
| Cấu hình biển nhỏ | Tìm biển | 22/30 thay vì 27/30 |
| Bằng chứng có ID cho VLM | Mọi dữ kiện | 1/30 thay vì 20/30 |
| Telemetry (thay bằng tốc độ hằng số) | Quãng đường | Chưa đo |
| Bộ tìm nút giao / ngõ hẻm | Điểm kết thúc | Chưa có |
| Làn | Biển theo làn | Chưa có |

### 7.3 Metric theo tầng

- **Perception:** mAP, recall theo cỡ biển, độ chính xác đọc số, HOTA cho tracking, F1 làn (kiểu CULane), sai số quỹ đạo so với GPS.
- **Vùng hiệu lực:** đúng mã, đúng trạng thái kết thúc, sai số điểm bắt đầu / kết thúc, Zone IoU, tỉ lệ kết thúc nhầm, độ chính xác `lane_scope` / `vehicle_scope`.
- **Vi phạm:** precision / recall / F1 theo loại vi phạm và loại xe, tỉ lệ kết luận vi phạm nhầm, cho xe mình và xe khác.
- **Độ tin cậy:** tỉ lệ từ chối, độ chính xác trên các quyết định được chấp nhận, đường coverage–accuracy.

---

## 8. Kết quả đến 17/11/2026

| Thí nghiệm | Kết quả |
| --- | --- |
| E1. So sánh detector | YOLO26-M tốt nhất: mAP50:95 0,86, 36 ms mỗi ảnh |
| E2. Ontology QCVN 41:2024 | 53 biển + 7 biển phụ, gồm biển theo làn; 48 test ASP |
| E3. Perception trên 24 clip | Biển 22 → 27/30; tốc độ 0 → 6/8; kết thúc nhầm 1 → 0 |
| E4. Vùng hiệu lực end-to-end | 27/30 vùng đúng, quyết định kết thúc đúng 26/27, không có kết thúc nhầm |
| E4b. Vùng trên mặt đường + làn + xe | Quỹ đạo lệch 2,7 m so với GPS; làn và xe trong vùng chưa chấm |
| E5. Telemetry từ dải chữ | Quãng đường lệch 8% (trung vị) so với GPS |
| E6. VLM một mình và trong pipeline | 1/30 so với 20/30; VLM không hơn detector ở mã biển |

**Lưu ý:** các số trên 24 clip dùng nhãn v2 chưa được xác nhận hết. Tập này quá ngắn để đánh giá điểm kết thúc.

---

## 9. Phạm vi

| | Gồm | Ngoài phạm vi |
| --- | --- | --- |
| Vùng hiệu lực | 9 mã nhóm A + B; P.127b/c, R.412 cho luật theo làn và loại xe; biển phụ; sự kiện kết thúc; trục s; vùng trên mặt đường; làn | Biển nhóm C (`at_junction`), trừ khi còn thời gian |
| Kết luận tuân thủ | Các vi phạm ở V8: đi vào đường cấm cho xe mình; dừng / đỗ trong vùng cấm, sai làn dành riêng (R.412), sai làn theo loại xe (P.127c) cho xe khác | Mọi vi phạm tốc độ (future work), vi phạm cần đèn giao thông, rẽ sai hướng, khoảng cách an toàn |
| Chung | Một pipeline, một bộ nhãn, một lần chấm | Bản đồ HD, định vị trên bản đồ, encoder học được (typed Q-Former), fine-tune VLM |

## 10. Việc còn lại và phân công

Lịch theo tuần nằm ở [docs/final/05_ke_hoach.md](05_ke_hoach.md).

| Ưu tiên | Việc | Người | Vấn đề |
| --- | --- | --- | --- |
| 1 | Hoàn tất gán nhãn vòng 2 (315 video); xác nhận nhãn 24 clip | Nhân | V10 |
| 2 | Tập video YouTube dài có nhãn điểm bắt đầu / kết thúc và sự kiện nút giao / ngõ hẻm | Cả hai | V1, V10 |
| 3 | Chạy Z0, Z1, kiểu MapDR; chạy lại I0–I4 với perception mới | Nhựt | V3, RQ2 |
| 4 | Bộ tìm nút giao / ngõ hẻm | Nhựt | V1 |
| 5 | Làn: khớp đường cong, nhãn làn, so với lane detector có sẵn | Nhựt | V6 |
| 6 | Đọc từng ô của giàn biển, gán với làn, áp trong ASP; phân loại loại xe | Nhựt | V7 |
| 7 | Luật vi phạm và ngoại lệ trong ASP (V8); nhãn xe trong vùng, xe đứng yên và vi phạm (xe máy và ô tô tách riêng) | Cả hai | V8, V9 |
| 8 | Benchmark VLM trên dữ kiện detector không cho được (biển phụ, nút giao, hành vi xe) | Nhựt | V3 |
| 9 | Kiểm chứng các entry ontology mới; luật ưu tiên và ngoại lệ trong ASP | Nhân | V4, V7 |

---

## 11. Rủi ro

| Rủi ro | Ảnh hưởng | Cách giảm |
| --- | --- | --- |
| Không kịp có tập video dài có nhãn | Không chứng minh được RQ2 | Ưu tiên số 1; bắt đầu với 20–30 đoạn, mỗi đoạn vài phút |
| Nhãn sinh bởi mô hình còn sai | Số liệu lệch | Người xác nhận; báo cáo độ đồng thuận |
| Độ sâu từ một ảnh chỉ chính xác vài mét | Gán làn sai sát ranh giới | Từ chối khi xe nằm gần ranh giới; so với lane detector |
| VLM không hơn detector ở mọi dữ kiện | C2 yếu đi | Đóng góp vẫn đứng nếu VLM chỉ được dùng ở dữ kiện nó có giá trị; báo cáo trung thực |
| GPU giới hạn (T4, RTX 3090) | Chỉ dùng được mô hình ≤ 13B | Chọn mô hình nhỏ; chỉ đưa ứng viên có mã trong ontology vào VLM |

---

## 12. Những gì đã đổi so với proposal bản 1

| Bản 1 | Bản 2 | Lý do |
| --- | --- | --- |
| Đóng góp chính gồm BEV / road-centric | BEV là công cụ (V6), không phải đóng góp | Đúng như bản 1 tự ghi ở RQ5; nay đã có cách làm cụ thể |
| VLM giải mã biển chính và biển phụ, cả mã biển | Mã biển lấy từ detector; VLM chỉ dùng ở dữ kiện detector không cho được | Kết quả E6 |
| Không nói tới việc đọc số | OCR riêng cho số trên biển | E6: VLM và detector đều 0–1/8 |
| Không có giao thông hỗn hợp | Xe máy, luật theo làn và loại xe là trọng tâm của phần kết luận tuân thủ | Khoảng trống so với MapDR và DashCop |
| Chỉ có tọa độ s | Trục s cộng vùng trên mặt đường, làn, xe trong vùng | Kết luận tuân thủ cần biết xe có trong vùng không |
| Ablation A–F theo khung lý thuyết | So với Z0, Z1, I0, kiểu MapDR, B0, cộng ablation từng thành phần perception | Bám vào các phép đo đã có |
| Mục tiêu M1–M6, rồi hai milestone M1 (vùng) và M2 (phương tiện) | Một hệ thống, hai đầu ra (vùng hiệu lực và kết luận tuân thủ), làm và chấm cùng lúc | Đầu ra 2 dùng trực tiếp đầu ra 1; tách giai đoạn làm M2 bị dồn về cuối và thiếu nhãn |

---

## Nguồn

- Kế hoạch chung: [docs/final/05_ke_hoach.md](05_ke_hoach.md)
- Đặc tả vùng hiệu lực: [docs/design/M1_dac_ta.md](../design/M1_dac_ta.md)
- Định vị nghiên cứu: [docs/design/research_positioning.md](../design/research_positioning.md)
- Biển theo làn: [docs/design/lane_signs_ontology_proposal.md](../design/lane_signs_ontology_proposal.md)
- Kết quả trên 24 clip: [docs/reports/11_subset_for_test.md](../reports/11_subset_for_test.md)
- Deck tiến độ: `docs/slides/VERDICT_progress_nov_v9.pptx`
- [MapDR, CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Chang_Driving_by_the_Rules_A_Benchmark_for_Integrating_Traffic_Sign_CVPR_2025_paper.html); [arXiv 2503.21505](https://arxiv.org/pdf/2503.21505); [DashCop, WACV 2025](https://arxiv.org/html/2503.00428v1)
