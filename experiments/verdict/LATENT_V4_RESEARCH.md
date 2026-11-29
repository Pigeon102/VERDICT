# Latent v4: adapter riêng cho từng perception → bước quan hệ chung (không gian + thời gian) → VLM

29/11/2026, theo chỉ đạo của người dùng:

> các thông tin từ các perception không đi vào độc lập mà sau khi qua từng adapter riêng nó sẽ có 1 bước chung liên hệ tất cả lại để tạo relationship rồi mới đưa cho VLM

Ghi chú này nối tiếp `LATENT_HUB_RESEARCH.md` (v2) và `LATENT_V3_RESEARCH.md`. **[S]** là ý từ nguồn đã có tên; **[I]** là suy luận của mình.

## 0. Vì sao v2 / v3 có thể thua vì thiết kế, không phải vì latent

1. **Mỗi câu hỏi chỉ thấy đúng một mục perception.** [I, từ `latent_hub.py: messages`]
   - Form nút giao chỉ nhận bảng segmentation của chính ứng viên đó.
   - Form biển chỉ nhận chính biển đó.

   Hai form này không nhận:
   - biển nào đang có hiệu lực, và đã đi ngang nó bao nhiêu giây trước;
   - ứng viên này là ứng viên thứ mấy sau biển;
   - trước và sau nó còn những ứng viên nào, có vạch qua đường hay không;
   - biển nằm bên nào, và có biển lặp hay biển phụ trên cùng cột không.

   Những quan hệ này chính là thứ quyết định "vùng kết thúc ở nút giao **đầu tiên**". Thiếu chúng, mọi kênh, văn bản lẫn latent, đều phải đoán từ một lát cắt.
2. **Không có bước liên kết giữa các bộ.** v2 có một encoder cho mỗi bộ, v3 chỉ có bộ nút giao, và token của từng bộ đi thẳng vào VLM. Mọi quan hệ (biển ↔ nút giao, nút giao ↔ nút giao) VLM phải tự dựng, trong khi chỉ có khoảng 200 mẫu train.
3. **Không có mã hoá thời gian / không gian chung.** Thời gian chỉ có dưới dạng "frame −4…+4" bên trong một ứng viên, và không có trục thời gian chung giữa các mục.

## 1. Thiết kế

```
  biển (P2 xác suất 5, hình học 15, P5 loại 6) ── adapter biển ──┐
  ứng viên nút giao (bảng 9×18 + 2 cờ)       ── adapter nút giao ┤  + mã hoá loại
  (giao thông P7: chưa dùng, tự nó còn yếu)                     │  + mã hoá thời gian Δt = t_mục − t_câu hỏi
                                                                 │  + mã hoá không gian (x, y, w, h, bên)
                                                                 │  + vai trò: câu hỏi / biển chủ vùng / khác
                                                                 ▼
                                bước quan hệ: Transformer 2 tầng trên tập mục (≤ 24 mục)
                                                                 ▼
                                bộ lấy mẫu K = 8 query (kiểu Perceiver Resampler / Q-Former)
                                                                 ▼
                                chiếu sang hidden 2560, LayerNorm theo norm embedding, cổng
                                                                 ▼
                                token placeholder trong prompt (+ chèn giữa tầng như v3, tuỳ chọn)
```

Các thành phần:

- **Tập bối cảnh của một câu hỏi.** Mọi mục cùng chuỗi trong cửa sổ [t − 40 s; t + 20 s]:
  - các biển (với form nút giao, biển gần nhất phía trước được đánh dấu "chủ vùng");
  - các ứng viên nút giao.
- **Adapter riêng:** MLP 2 tầng cho mỗi loại mục → d = 256.
- **Mã hoá:**
  - loại mục (embedding);
  - Δt: sinusoid nhiều tần số chia theo giây, rồi qua MLP;
  - không gian: biển dùng 4 số của box gần nhất cộng cờ bên trái / phải; nút giao dùng độ mở trái / phải sẵn có trong bảng;
  - vai trò (embedding).
- **Bước quan hệ:**
  - Transformer encoder 2 tầng, 4 head, dropout 0,1, đủ nhỏ cho khoảng 200 mẫu;
  - sau đó K = 8 query học được cross-attend vào tập. Ý tưởng lấy từ Perceiver Resampler (Flamingo) và Q-Former (BLIP-2) **[S]**: nén một tập có độ dài thay đổi thành số token cố định cho LLM.
  - Hướng "token theo đối tượng cho LLM lái xe" cũng có trong TOKEN (Tian et al., 2024) **[S]**. Ở đây áp dụng cho biển và nút giao **[I]**.

## 2. Huấn luyện (tránh lỗi "cổng ≈ 0" của v3)

- **Giai đoạn A (không có LLM): dạy bước quan hệ bằng nhãn có sẵn.**
  - Đầu phụ trên token câu hỏi: nút giao hay không, áp cho đường mình, mã.
  - Train trên train (+ RoadBuddy), dừng sớm theo loss val.

  Mục đích là để token mang sẵn thông tin hữu ích trước khi cắm vào VLM **[I]**.
- **Giai đoạn B:** LoRA (r16, lr 1e-4) + bước quan hệ (lr 1e-4), cổng lr 1e-2.
  - Giữ loss phụ λ = 0,3 để token không bị "bỏ rơi".
  - Bỏ ngẫu nhiên bối cảnh 0,3.

## 3. Đối chứng công bằng (quan trọng nhất)

| Run | VLM thấy gì |
| --- | --- |
| `serial2` (đã có) | chỉ mục của câu hỏi, dạng văn bản |
| **`text_ctx`** (mới) | mục câu hỏi đầy đủ + **toàn bộ tập bối cảnh dạng văn bản**: mỗi mục một dòng với Δt, loại, bên, các trường chính, và mục chủ vùng được đánh dấu |
| **`latent4`** (mới) | `serial2` + K token của bước quan hệ |
| `latent4` rỗng / xáo thời gian / xáo bối cảnh | cùng model, thay token lúc suy luận |

- **Thông tin không khớp hoàn toàn:** bảng 9×18 của các ứng viên lân cận quá dài để ghi đủ trong văn bản, nên `text_ctx` chỉ ghi tóm tắt (cờ, đỉnh mặt đường trái / phải, vạch qua đường lớn nhất). Đây chính là chỗ latent có thể hơn văn bản: số liệu dày. Paper phải ghi rõ điều này.
- **So sánh:** `latent4` với `text_ctx` cho câu hỏi "kênh nào truyền quan hệ tốt hơn"; `text_ctx` với `serial2` cho câu hỏi "bối cảnh có giúp không".

## 4. Cổng kiểm tra trước khi tốn GPU

| Cổng | Kiểm gì | Tiêu chí qua |
| --- | --- | --- |
| **R1** | Chỉ đặc trưng (không VLM): (a) chỉ mục câu hỏi; (b) mục + đặc trưng quan hệ viết tay; (c) bước quan hệ v4 + đầu phụ (đúng giai đoạn A) | (b) hoặc (c) hơn (a) về AUROC nút giao trên val, paired bootstrap theo clip, CI không chứa 0. Không qua → bối cảnh không chứa thông tin dự đoán, dừng v4 |
| R2 | `text_ctx` so với `serial2`, 3 seed | AUROC nút giao, CI |
| R3 | `latent4` so với `text_ctx`, 3 seed; đối chứng rỗng / xáo | `latent4` hơn rỗng và hơn `text_ctx` |

Dữ liệu có nhãn cho nút giao: train 109, val 35, test 129. Val nhỏ, nên R1 dùng paired bootstrap và báo test chỉ để tham khảo.

## 4b. Không chỉ nút giao: mọi câu hỏi có thể phụ thuộc bối cảnh (người dùng nhắc 29/11)

| Câu hỏi | Mục đang hỏi | Bối cảnh liên quan | Nhãn |
| --- | --- | --- | --- |
| Nút giao hay không | ứng viên J | biển chủ vùng (Δt, bên, mã), thứ tự sau biển, ứng viên trước / sau, biển kế tiếp | nhãn ứng viên (`forms.py`) |
| Áp cho đường mình | biển S | biển khác trên cùng cột / cùng lúc (bên nào), nút giao ngay trước / sau, biển lặp | form biển |
| Mã biển (5 lớp) | biển S | biển cùng loại lặp trên lộ trình, biển phụ đi kèm | form biển |
| Cùng một biển hay hai biển | cặp mốc liên tiếp cùng họ, cách nhau ≤ 15 s | Δt, vị trí box cuối của mốc trước so với box đầu của mốc sau, tỉ lệ kích thước, bối cảnh xung quanh | hai mốc khớp cùng một biển vàng (1) hay hai biển vàng khác (0) |
| Quan hệ hai biển (chồng lấp / bổ sung / bác bỏ) | — | — | **không học**: ASP suy ra tất định từ mã + tham số khi hai mốc là hai biển khác nhau. Phần cần học chính là câu "cùng một biển hay không" ở trên |
| Giao thông (xe che, loại xe) | — | track P7 | chưa làm: P7 tự nó còn yếu (xe máy recall 0,55) và chưa có trong đặc trưng hub |

R1 chạy cùng một quy trình cho cả bốn câu hỏi có nhãn (`latent_v4.py r1_all` → `latent_v4_r1_all.json`):
- cross-validation 5 fold theo clip trên train + val, siêu tham số cố định;
- AUROC cho câu nhị phân, accuracy cho mã;
- test chỉ để tham khảo.

Câu nào qua R1 mới được làm token của bước quan hệ và hỏi VLM theo cách đó.

## 5. Trạng thái

- [ ] R1 nút giao (`latent_v4.py r1`), R1 mọi câu hỏi (`r1_all`)
- [ ] `text_ctx`
- [ ] `latent4`
- [ ] bảng
