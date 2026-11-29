# Chi phí và hallucination (sinh tự động bởi `experiments/verdict/make_cost_table.py`)

## C1. Chi phí suy luận trên test (19 clip, 57.2 phút video)

| Phương pháp | VLM | Lần gọi VLM | Token đầu vào | Thời gian VLM (s, vLLM, 1 × RTX 5090) | Zone IoU đầu–cuối |
| --- | --- | --- | --- | --- | --- |
| VLM đơn, không ontology | Qwen3.5-4B (bf16) | 210 cửa sổ 16 s | 1,645,157 | 187.6 | 0.012 |
| VLM đơn, có ontology | Qwen3.5-4B (bf16) | 210 cửa sổ 16 s | 1,711,556 | 218.4 | 0.059 |
| VLM đơn, không ontology | Qwen3.5-9B (bf16) | 210 cửa sổ 16 s | 1,627,058 | 321.0 | 0.032 |
| VLM đơn, có ontology | Qwen3.5-9B (bf16) | 210 cửa sổ 16 s | 1,712,349 | 350.8 | 0.074 |
| VLM đơn, không ontology | Qwen3.8-27B (NVFP4) | 210 cửa sổ 16 s | 1,628,280 | 415.2 | 0.032 |
| VLM đơn, có ontology | Qwen3.8-27B (NVFP4) | 210 cửa sổ 16 s | 1,713,072 | 463.6 | 0.093 |
| VLM + perception (kênh văn bản, zero-shot) | Qwen3.5-4B (bf16) | 406 form (145 biển + 261 nút giao) | 534,516 | 23.3 | 0.449 |

### C1b. Tổng thời gian GPU trên test, có cả perception (đo 29/11, `perception_timing.py`)

Đo trên 200 frame đầu của MOVI1580 (sau 10 lần chạy làm nóng), đúng cấu hình pipeline, mỗi lần một ảnh như script của pipeline (P0 theo lô 4); tổng test = giây mỗi frame × số frame mỗi model xử lý (85,582 frame test / bước nhảy). Đây là phép tính từ số đo, không phải chạy lại toàn bộ.

| Thành phần | Bước nhảy | Giây mỗi frame | Giây trên test |
| --- | --- | --- | --- |
| P0 Mask2Former | 10 | 0.0257 | 219.7 |
| P1 YOLO26-M | 2 | 0.0107 | 458.2 |
| P2 phân loại mã (145 mốc × 4 crop) | — | 0.0036 mỗi crop | 2.1 |
| VLM 4B (406 form) | — | — | 23.3 |
| **Tổng VERDICT (không P7)** | | | **703.3** |
| (P7 YOLO11-m + ByteTrack, không dùng trong hệ chính) | 2 | 0.0202 | 864.2 |
| VLM đơn 4B có ontology | | | 218.4 |
| VLM đơn 27B có ontology | | | 463.6 |

→ Với perception chạy tuần tự, mỗi lần một ảnh như hiện tại, **VERDICT tốn nhiều thời gian GPU hơn** VLM đơn (703.3 s so với 218.4 s / 463.6 s). Phần rẻ hơn là phía VLM: ít hơn khoảng 3,2 lần token, model 4B thay vì 27B (trọng số 9,3 GB so với 23,4 GB). P1 chiếm phần lớn thời gian (bước nhảy 2 frame); chưa thử chạy theo lô hay bước nhảy lớn hơn, nên không ghi con số đã tối ưu.

## C2. Kích thước model

| Thành phần | Tham số | Ghi chú |
| --- | --- | --- |
| P0 Mask2Former Swin-L (pretrained, not trained) | 215.5 M | đếm từ trọng số |
| P1 YOLO26-M detector | 21.9 M | đếm từ trọng số |
| P2 yolo11s-cls code classifier | 5.4 M | đếm từ trọng số |
| P5 v3 yolo11s-cls plate classifier | 5.5 M | đếm từ trọng số |
| P7 YOLO11-m COCO (pretrained, not trained) | 20.1 M | đếm từ trọng số |
| **Tổng perception** | **268 M** | trong đó chỉ P1, P2, P5 được train (32.8 M) |
| Qwen3.5-4B (bf16) | khoảng 4 B (tên model) | trọng số 9.32 GB |
| Qwen3.5-9B (bf16) | khoảng 9 B (tên model) | trọng số 19.31 GB |
| Qwen3.8-27B (NVFP4) | khoảng 27 B (tên model) | trọng số 23.42 GB |

VERDICT = perception (khoảng 0,27 B tham số) + Qwen3.5-4B, so với VLM đơn 27B: ít hơn khoảng 6 lần tham số và đạt Zone IoU 0,449 so với 0,093.

## C3. Thời gian các job đã chạy (log hàng đợi, phút, gồm cả suy luận)

| Loại job | Số job | Trung vị | Nhỏ nhất – lớn nhất |
| --- | --- | --- | --- |
| LoRA train + val/test inference (latent) | 8 | 31.4 | 28.4 – 55.1 |
| LoRA train + val/test inference (latent3) | 4 | 41.3 | 30.3 – 42.7 |
| LoRA train + val/test inference (latent3, distill) | 1 | 32.7 | 32.7 – 32.7 |
| LoRA train + val/test inference (text) | 5 | 32.5 | 22.4 – 43.6 |
| LoRA train + val/test inference (text_serial) | 4 | 37.2 | 26.1 – 37.4 |
| P5 v3 build + train (60 epochs) + eval | 1 | 2.9 | 2.9 – 2.9 |
| VLM + perception zero-shot, one test run (4B) | 10 | 2.6 | 2.5 – 3.8 |
| VLM alone, one test run (27B) | 2 | 9.8 | 9.2 – 9.8 |
| VLM alone, one test run (4B) | 2 | 5.3 | 4.8 – 5.3 |
| VLM alone, one test run (9B) | 2 | 7.9 | 7.6 – 7.9 |

## H. Hallucination và lỗi bịa (test)

| Loại lỗi | VLM đơn 4B có ontology | VLM đơn 27B có ontology | VLM + perception 4B |
| --- | --- | --- | --- |
| Trả lời không parse được | 1/210 | 1/210 | 0/145 |
| Nhắc tới id không có trong đầu vào | 0 | 0 | 0 |
| Dự đoán biển không khớp đáp án (± 5 s) | 27/42 | 25/37 | 57/103 |
| Vùng trên biển không có vùng (P.102, không áp) | 0/25 | 0/25 | 1/25 |
| Đúng mã trên biển đã khớp | 0.4 | 0.8333 | 0.6739 |
| Kết luận vùng bị ASP từ chối (không hợp lệ theo ontology) | 17/43 (end_type_not_allowed 16) | 8/35 (earlier_valid_event_skipped 7) | 1/96 (earlier_valid_event_skipped 1) |

Dự đoán thừa của VLM đơn (gộp các run VLM đơn có lúc audit, mỗi vị trí ghi số run đã báo nó, tối đa 4; không khớp đáp án trong ±15 s; 51 vị trí, agent xem lại video, AUDIT C1a): 5 không có biển nào (bịa hoàn toàn), 27 là biển khác loại (sai mã), 15 là biển thật (phần lớn đã có nhãn nhưng báo sai thời điểm), 4 không chắc.

Dự đoán thừa của VLM + perception: mọi dự đoán xuất phát từ một track detector (có vật thể được detector thấy); phần thừa có thể là biển lặp trên cùng cột, biển ngoài phạm vi đáp án, biển thiếu nhãn hoặc detector nhận nhầm, **chưa được xem lại bằng mắt**, nên không tách được tỉ lệ từng loại. Về cấu trúc, VLM không tạo được mốc biển mới (chỉ trả lời về mốc perception đưa vào). Kết luận pháp lý (vùng, quan hệ) do ASP suy ra tất định từ các dữ kiện đã kiểm, nên không có bước nào để VLM tự phán phạm vi.
