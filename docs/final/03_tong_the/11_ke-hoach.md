<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 11). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="ke-hoach" class="section tab" hidden="">

## Kế hoạch và checklist

Làm tuần tự theo giai đoạn. Một giai đoạn chỉ xong khi mọi mục đã tích và mọi kiểm tra liên quan ở tab 8 đã qua. Ô tích chỉ lưu trên trình duyệt của bạn.

<div class="phase">

#### Giai đoạn 0: hợp đồng

- [ ] D1–D6 ghi thành tài liệu (đã có: `docs/final/02_luong_he_thong.md`, trang này)
- [ ] Schema kho thực thể + test đọc / ghi
- [ ] Nhân chốt ngoại lệ P.130 / P.131a, định nghĩa dừng / đỗ, ngưỡng thời gian
- [ ] `asp/verdict.lp` + kịch bản test 6.3 + kiểm tra đột biến (K10.1)

Xong khi: ASP chạy đúng trên fact viết tay cho cả 4 vi phạm.

</div>

<div class="phase">

#### Giai đoạn 1: nền hình học

- [ ] P5 thành stage (MoGe-2, Mask2Former, VO); K5.1, K5.2
- [ ] Thang đo từ depth; C5 so với GPS trên 14 clip; nối vào `ego_s` (bỏ tốc độ hằng số)
- [ ] P6 bản đồ làn theo s, khớp cong, loại vạch; K6.1
- [ ] P7 vị trí, hướng, s_r⁰; K7.1

Xong khi: mọi kiểm tra qua; E3 / E4 chạy lại với trục s mới, có số theo mét.

</div>

<div class="phase">

#### Giai đoạn 2: biển, chữ, biển ghép

- [ ] P1 tap anchor (K1.1, K1.2); tracker hệ thế giới cho biển
- [ ] P3: so OCR trên nhãn E; chốt engine; P̃ (K3.1, K3.2)
- [ ] P2: bộ sinh ô tổng hợp, nắn phẳng, tách ô, ResNet-18 nội dung; K2.1
- [ ] P4: detector 1 lớp biển phụ; ghép trong W

Xong khi: biển ghép trong 3 clip được tách và đọc đúng; Mệnh đề 6 cho π trên giàn biển thấy đủ làn.

</div>

<div class="phase">

#### Giai đoạn 3: xe

- [ ] Bộ mô phỏng; tracker hệ thế giới; K9.1, K9.2, K9.3
- [ ] Có nhãn B: đo YOLO11m COCO; quyết định fine-tune
- [ ] Có nhãn C: chọn ReID; C4; quyết định biển số
- [ ] P10 ngữ cảnh

Xong khi: X-T có bảng so với ByteTrack / BoT-SORT / Deep OC-SORT.

</div>

<div class="phase">

#### Giai đoạn 4: chỗ mở

- [ ] P8 trên lưới (s, ℓ); K8.1; recall trên nhãn A

</div>

<div class="phase">

#### Giai đoạn 5: hệ thống chạy đủ bằng chữ

- [ ] Kho thực thể → fact D, H → ASP
- [ ] Q1–Q7: schema, serializer chữ (Tu), validator
- [ ] Chạy B0, I0, VERDICT-text trên các đoạn A; golden test K12.2

Xong khi: có bảng X-Z và X-V bản đầu, không có latent.

</div>

<div class="phase">

#### Giai đoạn 6: latent hub

- [ ] P0 Qwen: K0.1–K0.4; đo ρ; chọn placeholder
- [ ] C1 với nhãn F (nếu không qua: dừng nhánh latent)
- [ ] Tap đủ 9 họ; S0; C2a
- [ ] Bộ ghép episode, counterfactual (K11.4); S1; C2b
- [ ] S2; K11.1–K11.3, K11.5; C3

</div>

<div class="phase">

#### Giai đoạn 7: thí nghiệm

- [ ] Đăng ký trước (tab 9.5), commit
- [ ] X-Z, X-V, A0–A16, Probe, X-P, X-T
- [ ] Bảng và hình sinh tự động từ `run.json`

</div>

<div class="phase">

#### Giai đoạn 8: paper

- [ ] Viết theo outline (tab 12); mọi con số trích từ bảng sinh tự động

</div>

### Song song, phía Nhân

- [ ] Đưa 315 video vào chỗ lưu chung; chọn 20–30 đoạn dài
- [ ] Xác nhận nhãn 24 clip
- [ ] Nhãn A, C, H trong một lượt xem; rồi B, G, E, F
- [ ] Kiểm chứng entry biển theo làn (`verified`)

</div>
