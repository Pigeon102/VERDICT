# X2 — OCR biển phụ

**Câu hỏi.** Chuỗi bbox biển phụ → chọn crop tốt nhất → tách dòng → VietOCR → ngữ pháp có đọc đúng giá trị (giờ, khoảng cách, tải trọng) không?

| Mục | Nội dung |
| --- | --- |
| Code | `verdict.perception.crop_select`, `ocr`, `ocr_grammar` |
| Dữ liệu | D3: ~300 crop biển phụ có phiên âm đúng (`data/06_gold_zone/d3_ocr/labels.jsonl`, mỗi dòng `{"crop", "supp_code", "text"}`) |
| Metric | CER trên chuỗi; độ đúng giá trị sau parse (`parsed` khớp nhãn); tỉ lệ `unknown` |
| Xong khi | CER ≤ 0.10; nếu cao hơn thì fine-tune VietOCR trên crop D3 train (`finetune_if_cer_above`) |
| Người | B chạy; A gán D3 |

```bash
python experiments/x2_ocr/run.py
```
