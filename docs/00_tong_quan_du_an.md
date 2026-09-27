# VERDICT — Tổng quan dự án

**VERDICT: Vision-Language Enforcement and Regulatory Zone Detection with Inferential Compliance Tracking**

Đồ án Tổng hợp (Programming Integration Project), học kỳ 261, Nhóm 6 — Trường Đại học Bách khoa, ĐHQG TP.HCM.

| Thành viên | Vai trò (theo slide báo cáo 13/09/2026) | Trong kế hoạch M1 |
| --- | --- | --- |
| Nguyễn Thiện Nhân | Dataset & knowledge base: dataset đa tầng có tọa độ dọc đường s, bộ luật ASP ban đầu từ ontology QCVN 41 | Người A — dataset + ontology |
| Đặng Võ Minh Nhựt | Architecture & spatial localization: kiến trúc end-to-end, ước lượng biên zone (s_start, s_end), bố cục biển và OCR | Người B — pipeline + model |

## 1. Dự án làm gì

VERDICT biến video từ camera hành trình (dashcam) thành **phán quyết tuân thủ luật giao thông có căn cứ và giải thích được**. Hệ thống không dừng ở câu hỏi "đây là biển gì" như các hệ thống nhận diện biển báo thông thường. Nó trả lời hai câu hỏi khó hơn:

1. **Một quy định giao thông có hiệu lực ở đâu, trong phạm vi nào?** Ví dụ biển "cấm rẽ trái" bắt đầu có hiệu lực từ đâu, hết hiệu lực ở nút giao nào, áp cho làn nào, loại xe nào, khung giờ nào.
2. **Với bằng chứng quan sát được từ camera, phương tiện có vi phạm quy định đó không?** Và nếu bằng chứng không đủ thì hệ thống phải biết **từ chối kết luận (abstain)** thay vì đoán.

Đối tượng nghiên cứu trung tâm là **Regulatory Zone**: mỗi quy định được biểu diễn như một đoạn hiệu lực trên trục dọc đường s, kèm làn, điều kiện và lý do kết thúc, thay vì một nhãn gắn với từng frame.

## 2. Vì sao bài toán khó

- Một biển báo chỉ có nghĩa pháp lý khi biết đủ: nội dung biển chính **và biển phụ** (giờ, loại xe, khoảng cách, ngoại lệ), biển áp cho làn nào, bắt đầu và kết thúc ở đâu.
- Luật có ngoại lệ, chồng lấn, ghi đè (biển mới thay biển cũ, biển hết cấm, giới hạn mặc định khi hết biển). Không thể viết thành các câu if-else rời rạc.
- Biển đã khuất khỏi khung hình nhưng quy định vẫn còn hiệu lực, nên phải nhớ trạng thái quy định theo không gian.
- Chỉ có video RGB từ một camera, không có GPS hay tốc độ, nên vị trí trên đường phải ước lượng và luôn có sai số.
- Mô hình ngôn ngữ-thị giác (VLM/MLLM) hay trả lời nghe hợp lý nhưng không có căn cứ, nên không thể để nó làm "thẩm phán".

## 3. Hướng tiếp cận

Pipeline chia vai rõ ràng; mỗi tầng làm đúng một việc:

```text
RGB dashcam
  → Perception        : phát hiện biển chính, biển phụ, đọc chữ, sự kiện dọc đường, vị trí s
  → Scene Observation : gom bằng chứng thành một đồ thị có id
  → MLLM (parser)     : chuyển bằng chứng thành Regulatory IR (JSON có cấu trúc)
  → Ontology          : kiểm kiểu và tính hợp lệ theo QCVN 41:2024
  → ASP (clingo)      : tính zone, kiểm chứng, suy luận vi phạm, abstain có lý do
  → Regulatory Zone + trace bằng chứng (M1)  →  Compliant / Violation / Abstain (M2)
```

Nguyên tắc: **Perception không suy luận. MLLM không phán xử. ASP không nhìn ảnh.** Mọi kết luận đều truy ngược được về bằng chứng và điều khoản luật.

Chi tiết kiến trúc đã chốt cho M1: [VERDICT_architecture_M1.md](VERDICT_architecture_M1.md).

## 4. Câu hỏi nghiên cứu

Theo slide báo cáo 13/09/2026:

- **RQ1** — Định nghĩa hình thức bài toán xác định phạm vi hiệu lực của quy định giao thông như thế nào, và xây dựng dataset đa tầng gán nhãn theo tọa độ dọc đường ra sao để đánh giá xuyên suốt từ nhận diện đến suy luận vi phạm?
- **RQ2** — Kiến trúc "Scope-then-Detect" kết hợp VLM để phân tích biển phụ có cải thiện đáng kể độ chính xác xác định zone và giải mã ngữ nghĩa quy định so với mô hình end-to-end truyền thống không?
- **RQ3** — Bộ suy luận defeasible dựa trên ASP xử lý các quy định QCVN 41 chồng lấn thế nào, đưa ra chuỗi bằng chứng giải thích được, và thực hiện cơ chế từ chối quyết định khi dữ liệu bị che khuất hoặc thiếu ra sao?

Bản proposal mở rộng ([proposal.md](../proposal.md)) tách thành 5 câu hỏi (regulatory grounding, regulatory state, symbolic reasoning, evidence và abstention, geometric representation).

## 5. Đóng góp dự kiến

Sau khi rà literature ([literature_review.md](../literature_review.md)), nhóm **không** claim các điểm sau là mới, vì đã có công trình làm: nhận diện biển báo (rất nhiều benchmark), "biển → quy định → làn" (MapDR, CVPR 2025), giữ quy định sau khi biển khuất (PAMR, AAAI 2026), đưa kết quả perception vào MLLM (DriveLM, TOKEN…), suy luận luật giao thông bằng logic (DDL, Traffic Scenario Logic).

Đóng góp nhóm giữ lại:

1. **Regulatory Zone có điểm kết thúc căn cứ luật**: zone kết thúc tại một sự kiện cụ thể (nút giao, biển hết cấm, biển cùng họ…) được chọn và kiểm chứng theo ontology QCVN 41:2024, không phải giữ ngầm trong model.
2. **Biểu diễn bằng chứng cho MLLM**: timeline sự kiện dọc trục s + subgraph QCVN, đo bằng ablation I0–I4 so với mức thông tin của MapDR.
3. **Chuỗi kiểm chứng Regulatory IR → Ontology → ASP** với abstain có lý do và trace về bằng chứng.
4. **Dataset/benchmark Việt Nam** có nhãn Regulatory Zone (tập gold nhỏ, đóng băng).
5. **Phân tích khả năng kiểm chứng**: quy định nào kiểm chứng được từ camera hành trình, quy định nào không.

## 6. Phạm vi: M1 và M2

| Milestone | Nội dung | Trạng thái |
| --- | --- | --- |
| **M1 — Build Regulatory Zone** | Perception biển chính/phụ/OCR, sự kiện kết thúc, ontology, dataset, MLLM → Regulatory IR → Ontology → ASP → zone | Đang làm; kế hoạch 12 tuần từ 28/09/2026: [VERDICT_ke_hoach_M1.md](VERDICT_ke_hoach_M1.md) |
| **M2 — Verification & Reasoning** | Trạng thái phương tiện và hành vi, suy luận vi phạm bằng ASP, abstain khi thiếu bằng chứng, chuỗi giải thích | Sau M1 |

Những thứ để dành cho M2 hoặc hướng phát triển: encoder học được (typed Q-Former), vòng chiếu zone ngược về ảnh, nhánh phương tiện, vạch kẻ đường, đèn giao thông, định vị trên bản đồ.

## 7. Trạng thái hiện tại (27/09/2026)

- **Đã xong**: thí nghiệm E1 (so sánh 4 detector, chọn YOLO26-M) và E2 (thử gộp biển báo + đèn giao thông, kết luận tách module). Chi tiết: [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md).
- **Đã chốt**: kiến trúc M1, kế hoạch 12 tuần, phân công, roadmap Người B.
- **Hạ tầng**: server GPU cũ (MIG H100) đã hết hạn; nhóm chuyển sang server RTX 3090.
- **Chưa có**: video own dashcam, nhãn biển phụ/OCR/sự kiện/zone, ontology.

## 8. Tài liệu liên quan

Xem [README.md](README.md) trong thư mục này để biết thứ tự đọc toàn bộ tài liệu.
