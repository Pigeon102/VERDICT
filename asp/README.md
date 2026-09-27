# asp/

Chương trình **Answer Set Programming** (chạy bằng clingo). Đây là bước cuối của chuỗi kiểm chứng M1: nhận Regulatory IR đã qua ontology validator, tính zone, kiểm lựa chọn sự kiện kết thúc của MLLM, và abstain có lý do. Người A viết rule; Người B gọi qua `verdict.reasoning`.

| File | Nội dung | Trạng thái |
| --- | --- | --- |
| `zone.lp` | Tính zone `[start, end]`; kiểm `termination.event` có hợp lệ theo `ends_at` và có bỏ qua sự kiện hợp lệ nào sớm hơn không; zone mở; abstain | Có rule đầu tiên + 6 test |
| `priority.lp` | Ưu tiên theo Điều 4 (người điều khiển > đèn > biển > vạch…; biển tạm thời > cố định) và P.127 thắng P.127a / R.420 (B.27a b, D.17 d); `prevails/2`, `suppressed/1`, `effective/1` | Bản nháp theo QCVN + 3 test |
| `verdict.lp` | Suy luận vi phạm cho phương tiện | Placeholder (Milestone 2) |
| `tests/cases/*.lp` | Test rule, mỗi file một tình huống, tự khai `ends_at` | 6 cho `zone.lp`, 3 cho `priority.lp` |
| `tests/legal/*.lp` | Test **nội dung luật của ontology**: không khai `ends_at`, chạy cùng `ontology/build/facts.lp`; mỗi file có dòng `% clause:` | 8 (Điều 26.3, 26.6, 26.8, 26.9, B.25, B.27a, B.33, B.34, B.35) |

## Dữ liệu vào / ra

Fact đầu vào do `verdict.reasoning.facts` sinh từ IR + gói bằng chứng; fact luật (`ends_at/2`…) lấy từ `ontology/build/facts.lp`. Tọa độ s được nhân `s_scale` (mặc định 10) để thành số nguyên, vì clingo chỉ làm việc với số nguyên. Mô tả chi tiết từng predicate nằm ở đầu `zone.lp`.

## Chạy

```bash
clingo asp/zone.lp ontology/build/facts.lp my_facts.lp      # chạy tay
python -m pytest tests/test_asp_zone.py                      # chạy toàn bộ test tình huống
```

## Viết test tình huống

Mỗi file trong `tests/cases/` gồm fact đầu vào (kể cả `ends_at` cần thiết, để test không phụ thuộc bản build ontology) và các dòng kỳ vọng:

```prolog
% expect: zone(r1,1000,2500)
% expect_not: abstain(r1,earlier_valid_event_skipped)
```

`tests/test_asp_zone.py` chạy từng file cùng `zone.lp` và kiểm các dòng kỳ vọng. Mỗi cách hiểu luật mới phải có ít nhất một test.
