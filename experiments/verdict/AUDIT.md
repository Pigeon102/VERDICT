# Audit: rò rỉ dữ liệu, chọn tham số trên test, bias

Bắt đầu 29/11/2026, theo yêu cầu "kết quả đáng tin, không rò rỉ dữ liệu, không bias". Mỗi mục ghi: cách kiểm, kết quả, việc đã làm. Số liệu tái tạo được bằng các lệnh ghi trong [LOG.md](LOG.md).

## A. Rò rỉ giữa các tập

| # | Câu hỏi | Cách kiểm | Kết quả | Việc đã làm |
| --- | --- | --- | --- | --- |
| A1 | Train / val / test streetview có chung đoạn đường không (chuyến đi quay lại cùng phố)? | Chia theo đoạn liên tiếp. Ngoài ra so **toàn cảnh** tại mỗi biển (ảnh xám 64×36, tương quan chuẩn hóa) giữa các tập; mốc tham chiếu = cặp trong train cách nhau > 60 s | Test–train: lớn nhất 0,72; val–train: 0,78; train–train (> 60 s): p95 0,75, lớn nhất 0,81. Không cặp nào > 0,8. Xem bằng mắt hai cặp giống nhất: các phố khác nhau | Không có rò rỉ |
| A2 | Embedding biển có dùng được để kiểm A1 không? | Cosine embedding P2 | Không: mọi đĩa cấm đỗ có embedding gần như trùng nhau (0,999 ngay trong train) | Dùng toàn cảnh (A1) |
| A3 | Biển phụ star092304: một tấm biển có nằm ở hai tập không? | Gom nhóm v1: chữ (crop đọc được) **hoặc** ảnh đại diện (crop còn lại) | v1 rò rỉ **1 nhóm, 2 crop** | v2: union-find (chung chữ **hoặc** chung ảnh đại diện → một nhóm); kiểm lại: 0 nội dung và 0 nhóm ảnh đại diện nằm ở hai tập. P5 và OCR được chạy lại với cách chia mới |
| A4 | RoadBuddy có vào val / test không? | Code: chỉ `--with_rb` thêm vào train | Không | License CC-BY-NC; chỉ dùng train |
| A5 | Nhãn val / test có được dùng để train không? | Đọc code | Chỉ dùng **loss val** để dừng sớm LoRA / hub và chọn ngưỡng; test không được đọc khi train | Đúng quy trình |

## B. Chọn tham số trên test

| # | Tham số | Chọn trên | Ghi chú |
| --- | --- | --- | --- |
| B1 | Độ lệch điểm đi ngang (36 frame) | train | |
| B2 | Ngưỡng heuristic nút giao "chặt" (Perception + luật) | chain1 + 2 (thuộc train) | |
| B3 | Ngưỡng heuristic nút giao "lỏng" (ứng viên cho VLM) | **lỡ nhìn cả val và test** (29/11, script in độ phủ của cả hai tập) | Chọn lại chỉ bằng val: (0,02; 0,5) và (0,01; 0,4) cùng độ phủ val 0,846; chọn bộ ít ứng viên hơn trên val → **vẫn là (0,02; 0,5)**, nên kết quả không đổi. Paper ghi tham số được chọn trên val |
| B4 | Ngưỡng P(intersection) | train (khớp tỉ lệ nền 0,22, không dùng nhãn val / test; chốt 29/11 trước khi xem test) | Trước đó 0,15 chọn trên val cho zero-shot, sai khi áp cho LoRA. Độ nhạy: `THRESHOLD_SENSITIVITY.md` (VLM + perception luôn ≥ 0,349 so với VLM đơn ≤ 0,093; thứ tự giữa các model có perception đổi theo ngưỡng) |
| B5 | Checkpoint P2, P5 | crop val | |
| B6 | Thời điểm dừng LoRA / hub | loss val | |
| B7 | Cửa sổ 16 s, 2 fps, ảnh 640×360 của VLM đơn | đặt trước, không chỉnh | |
| B8 | Biên 1 s giữa điểm đi ngang và điểm kết thúc | đặt trước, **không sửa sau khi thấy test** | Phát hiện trên test (29/11): bộ chọn điểm kết thúc lấy nút giao xác nhận đầu tiên có t > điểm đi ngang + 1 s, còn `zone.lp` coi mọi sự kiện sau điểm bắt đầu là hợp lệ. Nút giao nằm trong khoảng (0; 1 s] sau điểm đi ngang làm ASP abstain (`earlier_valid_event_skipped`), IoU = 0 cho biển đó. Số lần trên test: 1 ở mỗi run VLM + perception (2 ở MLP s0), 8 ở Perception + luật, 5 ở ứng viên đều. Toàn bộ chênh lệch T3 "Không ASP" (0,477) so với đầy đủ (0,460) là đúng 1 biển này (`MOVI1586|m3`). Không sửa rồi chạy lại để tránh nhìn trộm test; paper nêu rõ như một hạn chế. Ảnh hưởng gần như đều giữa các kênh VLM, nên so sánh giữa kênh vẫn công bằng; Perception + luật bị thiệt nhiều hơn. **Phân tích độ nhạy (sau khi thấy test, T7):** biên 0 s → 0 abstain ở mọi run; IoU các run VLM đổi ≤ 0,001 (biển đó khi ấy kết thúc ở nút giao sai 0,88 s sau điểm đi ngang, IoU vẫn gần 0); Perception + luật 0,515 → 0,525. Kết luận không đổi |
| B9 | Loại dự đoán trên mục bị loại (`drop_ignored`) | sửa 30/11 | Lỗi: dự đoán gần một mục bị loại (trùng / không phải biển / chưa chắc) cùng họ bị xoá **trước khi ghép**, kể cả khi trùng biển vàng hợp lệ. Mọi phương pháp có perception bị đánh giá thấp khoảng 0,05 (hệ chính 0,449 → 0,497 với nhãn cũ). Sửa: chỉ xoá dự đoán không nằm trên biển vàng hợp lệ. Chấm lại toàn bộ; mọi kết luận giữ, trừ "bỏ ảnh" không còn khác về IoU. Không có tham số nào được chọn lại sau khi thấy test |

## C. Bias

| # | Bias | Bằng chứng | Hệ quả | Xử lý |
| --- | --- | --- | --- | --- |
| C1 | **Nhãn được gieo từ detector.** Lượt 1 bắt đầu từ bản nháp detector (ngưỡng 0,35); lượt 2 từ track detector chưa khớp; lượt 4 từ ứng viên detector cộng quét video theo bước | Test: 84/87 biển trong đáp án có track detector mạnh (điểm ≥ 0,25, ≥ 2 lần thấy) trong ±3 s, 3/87 chỉ có track yếu, 0/87 không có track. Val: 39/41, 1, 1 | Recall của phương pháp dùng detector bị thổi phồng; "VLM đơn" bị thiệt nếu nó tìm ra biển thật mà detector bỏ sót | Đang kiểm (C1a). Paper phải ghi |
| C1a | Dự đoán "sai" của VLM đơn có phải là biển thật bị thiếu nhãn không? | 105 dự đoán VLM đơn trên test không khớp đáp án nào trong ±15 s, gom thành 51 vị trí; agent Sonnet xem lại video (`audit_vlm_unmatched_review.json`) | 15 biển thật, 27 biển khác loại, 5 không có gì, 4 không chắc. Đối chiếu đáp án: phần lớn "biển khác loại" đã có trong đáp án (VLM đoán sai mã). L45–L51 = biển trong ngõ MOVI1598 r2, cố ý loại. L22 xe chưa đi ngang. **Thiếu nhãn chắc chắn: 4 biển** (L5, L9, L21 là P.102; L14 là P.131a). Có thể thiếu: 3 (L15/16, L19 có thể là biển đã có nhãn bị VLM báo sớm 15–20 s; L20) | Đáp án test thiếu khoảng **4–7 trên khoảng 90** biển trong phạm vi (≤ 8%), chủ yếu P.102 (không có vùng). Với Zone IoU (55 vùng), tác động tối đa 1–2 vùng → kết luận không đổi. Danh sách gửi Nhân duyệt (`questions_for_human.md`); nếu Nhân xác nhận thì bổ sung nhãn cho mọi phương pháp và chấm lại |
| C2 | Cổng ghép ±5 s thiệt cho VLM đơn (model báo lúc thấy biển thay vì lúc đi ngang) | 11–20% dự đoán VLM đơn cách đáp án 5–15 s (thường là sớm hơn) | Recall của VLM đơn bị hạ | Phân tích độ nhạy với cổng 15 s: recall VLM đơn tăng (4B không ontology 0,38 → 0,62), nhưng Zone IoU đầu–cuối vẫn ≤ 0,07 so với 0,51 của Perception + luật → **kết luận giữ nguyên**. Báo cả hai cổng |
| C3 | Độ phân giải không đều: VLM đơn xem 640×360, perception xem 1280×720 | Thiết kế | Có thể bị phản biện "VLM đơn bị thiệt" | Ghi trong paper; nếu còn thời gian chạy VLM đơn ở 1280×720 trên test (4B) |
| C4 | Đáp án do LLM (Sonnet) đề xuất; người mới duyệt một phần | Người duyệt: 31 mục (mã 30/30, áp hay không 27/30, điểm kết thúc 16/20) và 69 frame đi ngang; 103 mục lượt 4 chưa duyệt | Nhãn có thể sai có hệ thống theo cách LLM nhìn | Model được đánh giá (Qwen) khác họ với model gán nhãn (Claude); cần Nhân duyệt 103 mục; báo độ đồng thuận |
| C5 | Lệch lớp | "Áp cho đường mình": val 23 có / 15 không; nút giao: rất nhiều "không" | Accuracy thường bị thổi phồng | Dùng balanced accuracy và MCC; báo coverage |
| C6 | Ghép theo nhóm biển (P.130 và P.131a chung nhóm) | Thiết kế | Có thể che lỗi mã | Độ chính xác mã báo riêng |
| C7 | 24 clip RoadBuddy có nhãn chưa ai duyệt (Sonnet v2) | Nguồn nhãn | Nhiễu trong train | Chỉ dùng train; báo kết quả có và không có RoadBuddy nếu chênh lệch lớn |

## D. Độ tin cậy của quá trình chạy

- **Mỗi GPU một job**, chạy qua hàng đợi. Mọi run có `config.json` (gồm commit) và log riêng.
- **Sự cố đã gặp và đã sửa:** server hết RAM, xung đột thư viện (einops, Pillow), deadlock hàng đợi, tiến trình EngineCore mồ côi giữ GPU.
  - Mọi run bị ảnh hưởng đã chạy lại từ đầu; không ghép kết quả của run hỏng.
  - Từ giờ, dừng run vLLM thì phải dừng cả tiến trình con, rồi kiểm `nvidia-smi`.
- **Kết quả chỉ vào bảng khi:** có `preds.json` + `metrics_*.json` trên đúng tập, và commit ghi trong `config.json`.
