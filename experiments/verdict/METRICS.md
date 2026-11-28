# Metric của thực nghiệm VERDICT

**Code:** `src/verdict/eval/verdict_metrics.py`, dựa trên `zone_match.py` và `metrics.py`. **Test:** `tests/test_verdict_metrics.py`. **Việc:** M1 trong [PLAN.md](PLAN.md).

## 1. Đơn vị chấm và trục thời gian

- **Đơn vị:** một quy định, tức một biển vật lý cùng mã của nó.
- **Trục thời gian:** giây trên trục liên tục của chuỗi clip. Khi chấm, mọi thời điểm (điểm đi ngang, điểm kết thúc) được đổi sang trục này: t = t0(clip) + frame / fps.
  - *Vì sao không dùng mét:* streetview không có GPS hay tốc độ. Thời gian là đại lượng duy nhất đo được chính xác từ video.
  - *Giới hạn:* cùng một sai số tính bằng giây nghĩa là quãng đường dài hơn khi xe chạy nhanh. Paper phải nói rõ điều này. Phụ lục có thêm phân bố độ dài vùng tính bằng giây.
- **Đáp án (gold):** từ `labels/streetview_v3/annotations` qua `verdict.eval.streetview.gold_rows`.
  - Nhóm có vùng: biển theo đoạn, áp cho đường mình.
  - Nhóm không có vùng: P.102, và biển không áp cho đường mình (`not_ego_road`).
  - Không chấm: nhãn "không chắc", nhãn đã bị loại hoặc gộp. Dự đoán rơi vào trong ±5 s quanh các nhãn này bị bỏ qua, không tính là sai.

## 2. Ghép cặp dự đoán với đáp án

Ghép một–một trong cùng chuỗi clip, cùng **nhóm biển**, khi điểm bắt đầu lệch nhau không quá **5 s**. Chọn cách ghép tối đa số cặp, rồi tối thiểu tổng độ lệch.

**Vì sao ghép theo nhóm:** P.130 và P.131a có cùng loại phạm vi (theo đoạn, cùng quy tắc kết thúc). Ở 720p, chính người gán cũng không tách được hai mã này ở xa: 39 mục ở lượt 4 có mã độ tin cậy thấp, phần lớn là cặp này. Nếu ghép theo mã, mỗi lần nhầm mã sẽ bị tính hai lần lỗi (một ca bỏ sót cộng một ca báo sai), dù vùng tìm ra vẫn đúng. Độ chính xác mã vẫn được báo riêng (`code_acc_matched`).

**Vì sao gate 5 s:** sai số điểm đi ngang của perception có median khoảng 10 frame (0,4 s), và 95% dưới 2 s. Hai biển cùng nhóm thường cách nhau trên 5 s; khi cách nhau gần hơn, cách ghép một–một vẫn giữ đúng thứ tự.

## 3. Metric chính

| Metric | Định nghĩa | Vì sao dùng |
| --- | --- | --- |
| Recall / precision quy định | ghép được / số đáp án; ghép được / số dự đoán | Tách lỗi "không thấy biển" khỏi lỗi "sai vùng" |
| Zone IoU | IoU của [bắt đầu, kết thúc] trên trục thời gian. Báo hai kiểu: trên các vùng đã quyết, và đầu-cuối (bỏ sót hoặc abstain tính 0) | Đo cùng lúc "bắt đầu từ đâu, đến đâu" |
| Đúng ở IoU ≥ 0,5 | tỉ lệ đáp án có vùng dự đoán với IoU ≥ 0,5 | Dễ đọc; dùng để vẽ coverage–risk |
| Sai số điểm kết thúc | median \|t_kết thúc dự đoán − t_kết thúc đáp án\|; tỉ lệ trong ±3 s; tỉ lệ **kết thúc sớm** (< −3 s); tỉ lệ kết thúc muộn hoặc `open` sai | Kết thúc sớm và kết thúc muộn có hệ quả pháp lý khác nhau (bỏ sót vi phạm, hoặc phạt sai), nên báo tách riêng |
| Tỉ lệ vùng sai | trong số biển không có vùng (P.102, không áp), tỉ lệ bị dự đoán ra vùng | Lỗi nguy hiểm nhất: áp luật ở nơi luật không có hiệu lực |
| "Áp cho đường mình": balanced accuracy, MCC, coverage | trên các biển có nhãn có / không | Lớp lệch (val: 23 có, 15 không). Luôn trả "có" thì accuracy đạt 0,6 nhưng balanced accuracy chỉ 0,5 và MCC = 0 |
| Độ chính xác quan hệ | chồng lấp / bổ sung / bác bỏ, trên các cặp biển có vùng gặp nhau | Kiểm khái niệm tương tác luật |
| Độ chính xác loại biển phụ | có / không và loại (giờ / loại xe / chữ) | "Với cái gì": điều kiện của luật |

## 4. Metric về độ tin cậy

| Metric | Định nghĩa | Vì sao dùng |
| --- | --- | --- |
| Coverage–risk, AURC | xếp các vùng đã quyết theo độ tin cậy; risk = tỉ lệ IoU < 0,5 ở mỗi mức coverage; AURC là diện tích dưới đường | Hệ thống đáng tin khi lỗi dồn vào các mục nó ít chắc nhất; abstain phải làm giảm risk |
| Tỉ lệ bằng chứng bịa | câu trả lời dẫn id bằng chứng không có trong gói | Đo ảo giác trực tiếp, không cần đáp án |
| Tỉ lệ hợp lệ theo ontology | câu trả lời thỏa ràng buộc (mã có thật, biển phụ hợp lệ, sự kiện kết thúc đúng loại) | So VLM có và không có ontology |

## 5. Kiểm định thống kê

- **Khoảng tin cậy 95%:** bootstrap theo **clip**, 10.000 lần (`bootstrap_ci`). Các biển trong cùng clip tương quan với nhau (cùng đường, cùng ánh sáng, cùng cột biển). Lấy mẫu theo từng biển sẽ làm khoảng tin cậy hẹp sai.
- **So sánh hai phương pháp:** paired bootstrap trên cùng các clip (`paired_bootstrap`). Báo hiệu số, khoảng tin cậy 95% và p hai phía.
- **Tập nào để làm gì:**
  - mọi ngưỡng, prompt và lần chọn model đều làm trên **val**;
  - **test** chỉ chạy một lần cho mỗi phương pháp đã khóa;
  - bảng chính báo trên test; số trên toàn bộ dữ liệu chỉ để ở phụ lục.

## 6. Vì sao các metric đo đúng điều cần đo

1. **Code được kiểm bằng unit test** trên các ca dựng tay, cho từng metric:
   - nhầm mã nhưng vùng đúng;
   - kết thúc sớm, muộn, `open`;
   - lớp lệch;
   - bootstrap theo cụm;
   - paired bootstrap.
2. **Kiểm chéo bằng baseline đã biết:**
   - baseline "chỉ khi thấy biển" phải cho Zone IoU gần 0;
   - "đến nút giao kế" với sự kiện nút giao lấy từ đáp án phải cho IoU gần 1.

   Nếu không đúng như vậy thì metric có lỗi.
3. **Đáp án có độ tin cậy đo được:**
   - đồng thuận người–mô hình trên 31 mục: mã 30/30, áp hay không 27/30, điểm kết thúc 16/20;
   - frame đi ngang do người gán cho 69 vùng.

   Chạy thêm một mẫu sau lượt 4 trước khi khóa test.
