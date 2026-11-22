<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 1). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="tong-quan" class="section tab">

## Tổng quan và phạm vi

VERDICT xác định vùng hiệu lực của biển báo theo QCVN 41:2024 (bắt đầu, kết thúc, làn, loại xe) từ một video dashcam, rồi kết luận xe nào vi phạm. Bối cảnh là giao thông hỗn hợp Việt Nam, nhiều xe máy. Mọi kết luận phải truy ngược được về bằng chứng; thiếu bằng chứng thì hệ thống từ chối kết luận.

### Câu chuyện của bài

1.  **Bài toán chưa ai làm.** MapDR (CVPR 2025) gán luật với làn trên bản đồ HD nhưng không xác định luật hiệu lực tới đâu. Benchmark VLM (arXiv 2503.21505) hỏi trên từng ảnh. DashCop (WACV 2025) không xét biển. Chưa có công trình nào xác định vùng hiệu lực theo luật, kiểm chứng bằng luật, trong giao thông hỗn hợp.
2.  **Chia vai rõ ràng.**
    - Perception tạo bằng chứng có ID.
    - Code tính các fact tất định.
    - VLM chỉ quyết định các fact cần diễn giải (7 loại câu hỏi).
    - Ontology và ASP quyết định luật, và từ chối khi thiếu tiền đề.
3.  **Latent communication.** Bằng chứng của nhiều họ model khác nhau (CNN detector, OCR CTC, OCR seq2seq, ViT depth, Mask2Former, tracker, ReID) được đưa về **một không gian token chung, neo trong hệ tọa độ đường**. Token có thể giải mã ngược về đầu ra của từng model, nên chứng minh được là không mất thông tin. Từ đó token đi vào Qwen3.5-4B.
4.  **Bằng chứng thực nghiệm.** So sánh với các baseline (Z0, Z1, kiểu MapDR, VLM end-to-end, luật không VLM) và ablation từng thành phần: bỏ perception, bỏ latent, bỏ ASP, bỏ hub, bỏ hệ tọa độ đường, bỏ counterfactual, bỏ từng họ model.

### Đóng góp

<div class="tbl">

<table>
<colgroup>
<col style="width: 33%" />
<col style="width: 33%" />
<col style="width: 33%" />
</colgroup>
<thead>
<tr>
<th>#</th>
<th>Đóng góp</th>
<th>Chứng minh bằng</th>
</tr>
</thead>
<tbody>
<tr>
<td>C1</td>
<td>Hình thức hóa vùng hiệu lực theo QCVN 41:2024 cho giao thông hỗn hợp: vùng dọc trục s, quy định theo làn và loại xe (gồm biển ghép đặt bên đường), điểm đi vào, kết luận ba giá trị với từ chối có lý do. Ontology 53 biển + 7 biển phụ</td>
<td>Định nghĩa (tab 2), ontology, metric, độ đồng thuận nhãn</td>
</tr>
<tr>
<td>C2</td>
<td>Bộ dữ liệu dashcam Việt Nam: vùng hiệu lực, quy định theo làn, ID xe qua che khuất, vi phạm, gán trên cùng các đoạn video</td>
<td>Thống kê, độ đồng thuận (tab 10)</td>
</tr>
<tr>
<td>C3</td>
<td>Latent Evidence Hub: token theo thực thể từ các model chuyên biệt đóng băng, khác họ; neo hệ tọa độ đường; giải mã ngược được; nối vào VLM; VLM chỉ quyết định fact loại I; ASP giữ quyền kết luận</td>
<td>Ablation A0–A12 (tab 9), chứng nhận thông tin (tab 5)</td>
</tr>
<tr>
<td>C4</td>
<td>Thành phần perception cho giao thông hỗn hợp:
<ul>
<li>theo dõi xe trong hệ thế giới, giữ ID qua che khuất;</li>
<li>ghép người lái với xe;</li>
<li>phân tích biển ghép và gán ô ↔︎ làn;</li>
<li>vị trí và hướng mặt biển;</li>
<li>phát hiện nút giao / ngõ hẻm.</li>
</ul></td>
<td>Thí nghiệm X-T, X-P (tab 9)</td>
</tr>
</tbody>
</table>

</div>

### Phạm vi

<div class="grid2">

<div class="card">

#### Trong phạm vi

- **Vùng hiệu lực** cho 9 mã: P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a.
- **Quy định theo làn và loại xe:** P.127b, P.127c (DP.127 kết thúc), R.412a–h (R.412i–p kết thúc).
- **Vi phạm:**
  - xe mình đi vào đường cấm (P.101, P.102);
  - xe khác dừng / đỗ trong vùng cấm (P.130, P.131a);
  - xe khác đi sai làn dành riêng (R.412);
  - xe khác đi sai làn theo loại xe (P.127c).
- **Đầu vào:** chỉ video RGB một camera.

</div>

<div class="card">

#### Ngoài phạm vi (future work)

- **Mọi vi phạm tốc độ.** Không có nguồn tốc độ đáng tin cậy. Biển tốc độ vẫn được dựng vùng và gán theo làn.
- Vi phạm cần trạng thái đèn tại nút giao, rẽ sai hướng, khoảng cách an toàn.
- Bản đồ HD, định vị trên bản đồ, GPS làm đầu vào (GPS chỉ dùng làm đáp án đo sai số).
- Fine-tune VLM ngoài LoRA; fine-tune các model chuyên biệt, trừ detector xe nếu đo thấy kém.

</div>

</div>

### Hiện trạng (22/11/2026)

<div class="tbl">

| Thí nghiệm | Kết quả | Lưu ý |
|----|----|----|
| E1 detector biển | YOLO26-M: mAP50:95 0,86, 36 ms / ảnh |  |
| E2 ontology | 53 biển + 7 biển phụ; 48 test ASP | Entry biển theo làn còn `verified: false` |
| E3 perception (24 clip) | Biển 22 → 27/30; số trên biển 0 → 6/8; kết thúc nhầm 1 → 0 | Nhãn v2 chờ xác nhận |
| E4 vùng end-to-end | 27/30 vùng đúng; quyết định kết thúc 26/27 | <span class="bad">Trục s trong pipeline là tốc độ hằng số 8 m/s.</span> Metric bằng mét chưa tính được |
| E4b vùng trên mặt đường | Quỹ đạo lệch 2,7 m (trung vị) so với GPS | Thang đo lấy từ tốc độ overlay; sẽ đổi sang depth |
| E5 telemetry | Quãng đường lệch 8% (trung vị) | Nay chỉ dùng để kiểm tra chéo |
| E6 VLM | VLM một mình 1/30; trong pipeline 20/30; không hơn detector ở mã biển | Động cơ cho phân loại fact D / H / I |

</div>

<div class="warn">

Các phần chưa có trong pipeline:

- sự kiện nút giao (code mới là khung);
- phân tích biển ghép;
- vị trí biển;
- module xe đầy đủ;
- luật vi phạm (`asp/verdict.lp` mới là placeholder).

Các phần hình học, làn và xe hiện nằm trong script hoặc notebook, chưa có test.

</div>

</div>
