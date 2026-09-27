# X1 — detector biển chính và biển phụ

**Câu hỏi.** YOLO26-M (thắng E1: mAP50:95 0.865, 36 ms) sau khi fine-tune có nhận đúng mã QCVN của biển chính và phát hiện được biển phụ S.5xx trên frame dashcam VN không?

| Mục | Nội dung |
| --- | --- |
| Biến thể | `x1a_main`: chỉ biển chính (D1). `x1b_supp`: biển chính + biển phụ (D1 + D2), imgsz 960 vì biển phụ nhỏ |
| Khởi tạo | `checkpoints/e1_yolo26m_best.pt` (Release `checkpoints-v1`), không train lại từ COCO |
| Dữ liệu | `data/03_detection_seed/` (YOLO format); test thêm ~200 frame dashcam do A sửa nhãn (`data/07_test/x1_dashcam_200/`) |
| Metric | `verdict.eval.detection` → script `compute_metrics.py` của E1 (mAP50, mAP50:95, P/R/F1, recall biển nhỏ, latency) |
| Xong khi | mAP50:95 ≥ 0.85 trên split public test; recall biển phụ được báo cáo riêng |
| Người | B chạy; A cung cấp D2 và nhãn test |

```bash
python experiments/x1_detector/run.py --variant x1a_main
```

Bài học từ E2: box nhỏ (đèn ~8–10 px ở 640) làm recall tụt; biển phụ có cùng rủi ro, nên `x1b_supp` dùng 960.
