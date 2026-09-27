# Báo cáo việc 5 — Ghép gold với dự đoán trong X6

Ngày 27/09/2026. Trạng thái: **xong. 6 test mới (kỳ vọng tính tay), toàn bộ 183 test pass.** Đi kèm là hai sửa lỗi ở stage `reason`, vì nếu không sửa thì các con số X6 sẽ sai.

## 1. Mục tiêu

X6 là thí nghiệm cuối, chấm zone trên tập gold D9. Trước việc này, `experiments/x6_zone/run.py` ghép dự đoán với gold **theo id**. Nhưng id dự đoán (`S<track>`, đặt theo track của detector) và id gold (`<file>:r1`, đặt bởi tool gán nhãn) không bao giờ trùng nhau, nên không ghép được cặp nào.

## 2. Hai lỗ hổng ở stage `reason` (đã sửa)

| Lỗ hổng | Hậu quả với X6 | Sửa |
| --- | --- | --- |
| Ứng viên bị validator loại, hoặc MLLM không trả IR, **không có dòng** trong `zones.jsonl` | Biển hệ thống đã thấy nhưng abstain bị đếm là **bỏ sót**, nên recall và coverage đều sai | Ghi một dòng cho **mọi** ứng viên; lý do abstain `validator:<mã>` hoặc `no_ir`; kèm `detector_sign` (mã top-1) để vẫn ghép được |
| `priority.lp` **không được nạp** khi chạy pipeline, chỉ `zone.lp` được nạp | Quy tắc ưu tiên (Điều 4, P.127 thắng P.127a) chỉ chạy trong test | Stage `reason` giải cả clip cùng `priority.lp`; mỗi dòng có `effective` và `overridden_on` |

Mỗi dòng dự đoán nay có: `clip_id, regulation, sign, detector_sign, start_s, zone, end_event, end_type, abstain, effective, confidence`.

## 3. Cách ghép (lập luận)

1. **Cùng clip, cùng mã biển.** Đoán sai mã là một lỗi thật: tính thành một dự đoán thừa cộng một gold bị bỏ sót, không bao giờ ghép cho qua. Riêng ứng viên không có IR thì dùng `detector_sign` để ghép; nếu ghép được thì tính là *abstained*, vì hệ thống đã thấy biển nhưng không kết luận, và đó không phải là bỏ sót.
2. **Khoảng cách = |điểm bắt đầu dự đoán − điểm bắt đầu gold| trên trục s.** Hai giá trị cùng tính từ `ego_s.csv` của clip (gold quy đổi frame → s qua `import_annotations.py --x6-gold`), nên so trực tiếp được. Cặp cách nhau quá `match_gate_m` (mặc định 20 m) thì không ghép.
3. **Ghép tối ưu:** trước hết tối đa số cặp, sau đó tối thiểu tổng khoảng cách. Cách tham lam (ghép cặp gần nhất trước) có thể ra kết quả tệ hơn. Test `test_optimal_not_greedy` dựng một ví dụ mà cách tham lam chỉ ghép được 1 cặp, còn cách tối ưu ghép được 2. Mỗi clip có rất ít biển cùng mã, nên duyệt hết hoán vị (≤ 5 phần tử) là đủ; lớn hơn thì dùng cách tham lam và có ghi chú trong code.

## 4. Chỉ số (định nghĩa)

Mỗi gold có một trong ba trạng thái: **missed** (không có dự đoán nào ghép được), **abstained** (ghép được nhưng không có zone), **decided**.

| Chỉ số | Định nghĩa |
| --- | --- |
| `coverage` | decided / số gold |
| `zone_iou_decided` | IoU trung bình trên các gold decided; đầu mở kéo tới `clip_end` |
| `zone_iou_e2e` | IoU trung bình trên **mọi** gold; missed và abstained tính 0 |
| `correct_at_iou` | Số gold decided có IoU ≥ `iou_ok` (0,5), chia cho số gold |
| `end_type_acc` | Trong các gold decided có lý do kết thúc: loại kết thúc dự đoán (loại sự kiện, `open` hoặc `length`) có trùng lý do gold không. `video_end` được coi là `open` |
| `precision`, `recall` | Của quy định: số cặp / số dự đoán, số cặp / số gold |
| `aurc` | Diện tích dưới đường risk–coverage trên các gold decided, xếp theo `confidence`; đúng khi IoU ≥ `iou_ok`. Dự đoán không có `confidence` được coi là 1,0, và số lượng được báo trong `confidence_missing` |
| `abstain_reasons` | Đếm lý do abstain (của ASP hoặc validator) |

Đầu ra: `metrics.json`, và `per_gold.jsonl` (một dòng mỗi gold và mỗi dự đoán thừa, gồm trạng thái, khoảng cách, hai zone, IoU, loại kết thúc) để soi lỗi từng trường hợp.

## 5. Thay đổi

| File | Thay đổi |
| --- | --- |
| `src/verdict/eval/zone_match.py` | Mới: `match`, `score`, `per_gold_rows` |
| `experiments/x6_zone/run.py` | Viết lại: đọc `results/work/*/zones.jsonl` (hoặc `--predictions`), gold từ config hoặc `--gold`; `--gate-m`, `--iou-ok` |
| `configs/experiments/x6_zone.yaml` | `match_gate_m: 20.0`, `iou_ok: 0.5` |
| `src/verdict/pipeline/execute.py` | Stage `reason`: một dòng cho mọi ứng viên, `priority.lp`, các trường mới |
| `src/verdict/reasoning/asp_runner.py` | `run(..., extra=[...])`; `ZoneResult.suppressed`, `overridden_on` |
| `src/verdict/pipeline/stages.py` | `reason` v0.2, thêm input `validation.jsonl`, `asp/priority.lp` |

## 6. Kiểm chứng

`tests/test_zone_match.py`, gồm 6 test:
- chỉ ghép cùng mã và trong ngưỡng;
- ghép tối ưu thắng tham lam;
- ứng viên không có IR được tính là abstained;
- một bộ 4 gold / 4 dự đoán, mọi chỉ số tính tay: P = R = 0,75; coverage 0,5; IoU decided 0,9; IoU đầu cuối 0,45; loại kết thúc 2/2; AURC 0;
- loại kết thúc sai được tính sai;
- chạy `run.py` đầu cuối qua subprocess.

## 7. Giới hạn

- **Ngưỡng 20 m là giả định**, chưa được hiệu chỉnh. Khi có D8 và X4, nên chọn theo sai số thật của s (ví dụ 2σ của X4) và báo độ nhạy của kết quả theo ngưỡng.
- Chưa tách **lõi chắc chắn / dải bất định** của ZoneIoU như trong kế hoạch, vì cần σ của s ở hai đầu zone.
- Gold có `start_before_clip` (quy định đã có hiệu lực từ trước clip) sẽ có điểm bắt đầu tại frame 0, trong khi pipeline không thấy biển nên không có dự đoán → luôn là missed. Khi báo cáo nên tách riêng nhóm này.

## 8. Cách review

1. Đọc docstring đầu `src/verdict/eval/zone_match.py` và bảng ở mục 4.
2. Xem `test_scores_by_hand` trong `tests/test_zone_match.py`: mỗi con số có chú thích cách tính.
3. Cân nhắc ngưỡng `match_gate_m` trong `configs/experiments/x6_zone.yaml`.
