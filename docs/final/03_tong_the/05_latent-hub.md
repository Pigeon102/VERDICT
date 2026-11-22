<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 5). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="latent-hub" class="section tab" hidden="">

## Latent hub: đưa bằng chứng của mọi model vào VLM

Mỗi model chuyên biệt đưa tensor ngay trước head của nó vào hub. Hub gồm hai phần:

- **Encoder Transformer theo thực thể:** nén tập token thô của một thực thể thành vài token trong không gian chung ℝ^512, có thể giải mã ngược lại được.
- **MLP cầu nối:** đưa token từ ℝ^512 vào không gian embedding 2560 chiều của Qwen3.5-4B.

Mọi điểm lấy tensor và đường chèn ở tab này đã được **chạy kiểm chứng ngày 22/11/2026** (mục 5.2, tab 8).

### 5.1 Vì sao cần encoder, không chỉ MLP

<div class="grid2">

<div class="card">

#### Chính Qwen3.5 cũng làm như vậy

Đường ảnh của Qwen3.5-4B (đã đọc trong `modeling_qwen3_5.py`):

1.  ViT 24 tầng, rộng 1.024;
2.  `PatchMerger` gộp 2×2 patch: LayerNorm → `Linear(4096, 4096)` → GELU → `Linear(4096, 2560)`;
3.  chèn vào chuỗi token.

MLP chỉ là bộ chiếu cuối cùng. Phần biểu diễn nằm ở encoder. Hub của VERDICT làm theo đúng khuôn này: **encoder theo thực thể + MLP cầu nối**.

</div>

<div class="card">

#### MLP trên vector đã gộp làm mất thông tin

- Tensor lấy ra của phần lớn model là một **tập hoặc chuỗi**: các ô RoI 7×7, các frame của track, T vị trí CTC, L bước của decoder.
- Gộp trung bình rồi đưa qua MLP **không đơn ánh**. Ví dụ: hai ma trận CTC của "70" và "07" có cùng trung bình theo vị trí, nên ra cùng một vector. Khi đó mọi MLP phía sau đều cho cùng đầu ra, và thông tin về thứ tự chữ số bị mất hẳn.
- Encoder self-attention có mã hóa vị trí, cộng query học được (kiểu Perceiver), giữ được thứ tự và cấu trúc không gian. Phép đo ở 5.6 chứng nhận điều này.
- Ablation A17 (tab 9) so trực tiếp MLP trên vector gộp với encoder.

</div>

</div>

### 5.2 Điểm lấy tensor của từng model (đã chạy kiểm chứng)

<div class="tbl">

| Họ | Model | Tensor lấy ra | Kích thước | Kiểm chứng đã chạy |
|----|----|----|----|----|
| sign, panel | YOLO26-M (ultralytics 8.3.183) | Đầu ra `head.cv3[l][-2]` (bản đồ 256 kênh của nhánh phân loại). Model đang chạy chế độ **có NMS** (`end2end=False`), nên dùng `cv3`, không dùng `one2one_cv3` | (256, 80, 80) · (256, 40, 40) · (256, 20, 20) ở ảnh 640 | **K1.1 qua:** trên 4 detection ở frame thật của clip 341c6494, `cv3[l][-1](h)` tái tạo đúng logits (sai lệch ≤ 1,1e-5); sigmoid ra đúng độ tin cậy (0,882 / 0,854 / 0,889 / 0,736). Anchor tìm bằng khớp box chính xác (sai lệch 0) |
| digits | PP-OCRv6 rec | Đầu ra ONNX `fetch_name_0` = softmax CTC | (T, C), T = W/8; small: C = 18.710 = blank + 18.708 ký tự + space | **Qua:** tổng mỗi hàng = 1; P̃ là phép gộp chính xác (10 cột số chép đúng 0,0); MAP ngữ pháp đọc "70" 3/3 (biên ≈ 11 nats) |
| text | VietOCR `vgg_transformer` 0.3.13 | \(a\) `transformer.forward_encoder(cnn(img))` = memory ảnh; (b) đầu vào của `transformer.fc` = trạng thái ẩn decoder | \(a\) T_enc × 256; (b) L × 256 | **K3.3 qua** trên 6 dòng thật: argmax của `fc(hidden)` = token đã giải mã; memory có dạng (T_enc, 1, 256) |
| road | Mask2Former Swin-L Mapillary (transformers) | `outputs.pixel_decoder_last_hidden_state`: đặc trưng pixel f_p; nhãn = argmax_c Σ_q p(c\|q)·σ(m_q·f_p) | (256, H/4, W/4) | Đã đọc mã nguồn: trường có sẵn trong đầu ra |
| vehicle | YOLO11m COCO | `cv3[l][-2]` (cùng cấu trúc với P1) | 256 kênh mỗi tầng | Đã kiểm kích thước; K1.1 cho xe chạy ở P0 |
| vehicle (ngoại hình) | ReID (chọn bằng thí nghiệm) | Vector embedding | OSNet 512 / FastReID 2.048 | Ở giai đoạn 3 |
| geom | MoGe-2 ViT-L | Chỉ dùng **đầu ra**: điểm 3D theo mét, pháp tuyến, mask | (H, W, 3), (H, W, 3) | Đang dùng trong `.npz`. Đặc trưng encoder DINOv2 là tùy chọn (kiểm `dim_out` ở P0) |
| lane, event | P6, P8 (code) | Điểm ranh giới theo (s, ℓ); thuộc tính chỗ mở | — | K6.1, K8.1 |

</div>

### 5.3 Tập token thô của từng thực thể

<div class="tbl">

| Họ | Token thô của một thực thể | Số token n | d_in | Vị trí nội bộ (PE_intra) | k_τ token ra |
|----|----|----|----|----|----|
| sign | 4 frame nét nhất; mỗi frame: RoIAlign 7×7 trên `cv3[l][-2]` quanh box (49 token) + 1 token anchor h (đúng vector của head) | 200 | 256 (+ độ tin cậy, diện tích box) | (frame, hàng, cột) + cờ "anchor" | 2 |
| panel | RoIAlign 4×4 trên cùng bản đồ, box của ô | 16 | 256 | (hàng, cột) | 2 |
| digits | T hàng của P̃ (13 cột: blank, 0–9, Σ chữ cái, Σ ký tự khác) của v6 rec, top-3 crop hoặc mỗi dòng R2 | 3 × T | 13 | (crop, vị trí t) | 1 |
| text | Memory encoder VietOCR + trạng thái ẩn decoder | T_enc + L | 256 | (nguồn, vị trí) | 2 |
| road | RoIAlign 7×7 trên `pixel_decoder_last_hidden_state` ở vùng liên quan (chân xe, chỗ mở, chân cột biển) + histogram 65 lớp | 49 + 1 | 256 / 65 | (hàng, cột) | 1 |
| geom | Thống kê điểm 3D và pháp tuyến trên pixel của thực thể | 1 | 16 | — | 1 |
| lane | 10 điểm dọc ranh giới, mỗi điểm (s, ℓ) + loại vạch | 10 | 4 | thứ tự dọc s | 1 |
| vehicle | 4 frame × (RoIAlign 7×7 + anchor) trên YOLO11m + 1 token ReID + 8 token quỹ đạo (Δs, Δℓ, t) + 1 token thời gian đứng yên | 210 | 256 / 512 / 3 | (frame, hàng, cột); thời gian | 3 |
| event | RoIAlign 7×7 Mask2Former trên vùng chỗ mở + 1 token thuộc tính | 50 | 256 / 12 | (hàng, cột) | 2 |

</div>

### 5.4 Encoder theo thực thể (kích thước tensor đầy đủ)

<div class="eq">

Với một thực thể e thuộc họ τ, tập token thô X ∈ R^{n × d_in}: U⁰ = W_in^(τ,kind) X + e_kind + PE_intra(pos) ∈ R^{n × 512} (chiếu riêng theo loại token) U = SelfAttnEncoder_shared(U⁰) ∈ R^{n × 512} (2 tầng pre-norm, d 512, 8 head, ff 2.048) chỉ trong thực thể e: không trộn thực thể T = CrossAttnResampler_shared(Q_τ, U) ∈ R^{k_τ × 512} (2 tầng; Q_τ ∈ R^{k_τ × 512} học được theo họ) T ← T + e_type(τ) + e_slot(1..k_τ) + W_g·Fourier(s/100, ℓ/10, h/5) + W_t·Fourier(t/T_video) Thân encoder dùng chung cho mọi họ; riêng theo họ: W_in, Q_τ, e_type. Một thực thể có nhiều họ (ví dụ ô = panel + digits + geom) thì ghép token của các họ đó.

</div>

**Ràng buộc gắn ID.** Self-attention ở đây chỉ chạy trong một thực thể, nên token của thực thể e chỉ chứa thông tin của e. Thông tin của các thực thể chỉ trộn với nhau ở mixer (5.5), và sau mixer vẫn bị buộc giải mã về đúng thực thể của nó (5.6).

### 5.5 Mixer cấp cảnh (nơi các họ trao đổi)

<div class="eq">

Z = SelfAttnEncoder(2 tầng, d 512, 8 head)( concat_e T_e , attn_bias\[a, b\] = −‖(s_a, ℓ_a) − (s_b, ℓ_b)‖ / λ ) λ học được, khởi tạo 10 m

</div>

Token ô biển chú ý tới token làn và biển cha ở gần; token xe chú ý tới làn, chỗ mở và lớp mặt đường quanh nó. Ablation A10 bỏ mixer.

### 5.6 Decoder chứng nhận thông tin (chỉ khi huấn luyện)

<div class="tbl">

| Họ | Fact giải mã từ token của chính thực thể (sau mixer) | Loss | Probe tham chiếu trên tensor gốc |
|----|----|----|----|
| sign | Lớp YOLO (82 lớp, đích = phân phối của detector) | KL | Logistic trên token anchor h |
| panel | Loại nội dung (5), thứ tự ô | CE | Logistic trên 16 × 256 |
| digits | Chuỗi số | CTC trên decoder 1 tầng | Giải mã greedy trên P̃ |
| text | Chuỗi VietOCR | CE từng ký tự (decoder 1 tầng) | Chính VietOCR |
| geom, lane | Chiều cao, ℓ, s (theo bin), kiểu đặt, loại vạch | NLL Gaussian / CE | Hồi quy tuyến tính |
| vehicle | Lớp xe, đứng yên, làn | CE | Logistic |
| mọi họ | Tái tạo token thô bị che (che ngẫu nhiên 30% token, đoán lại) | 1 − cos | — |
| đồng tham chiếu | Cùng vật thể, khác họ (sign ↔ digits; vehicle ↔ ReID ở hai thời điểm; panel ↔ geom) | InfoNCE | — |

</div>

<div class="eq">

Chứng nhận (Mệnh đề 3): Î(Y_k; z) = H(Y_k) − CE_k(hub) Tiêu chí: CE_k(hub) ≤ CE_k(probe trên tensor gốc) + δ_k với mọi fact k Gắn ID: ma trận "token của e giải mã ra fact của e'" phải gần đường chéo

</div>

### 5.7 MLP cầu nối vào Qwen3.5-4B

<div class="eq">

ẑ = Linear(2560, 2560)( GELU( Linear(512, 2560)( LayerNorm(z) ) ) ) (cùng dạng PatchMerger của Qwen) ẑ ← g_τ · ρ · ẑ / RMS(ẑ) ρ = trung vị RMS các hàng embed_tokens của Qwen3.5-4B (đo ở P0) g_τ học được, khởi tạo 1

</div>

**Vì sao phải khớp RMS:** Qwen là pre-norm (`residual + layer(RMSNorm(h))`, đã đọc trong `Qwen3_5DecoderLayer`). Vector chèn vào có độ lớn sai sẽ lấn át residual stream qua cả 32 tầng.

**Nếu C2b không qua** (cầu nối làm mất thông tin), thay MLP bằng encoder 2 tầng rộng 1.024 rồi mới chiếu ra 2560. Đây là ablation A18.

### 5.8 Chèn vào Qwen3.5 (đã chạy kiểm chứng)

<div class="tbl">

| Sự thật đã kiểm | Cách làm |
|----|----|
| `lm_head.weight` trỏ cùng bộ nhớ với `model.language_model.embed_tokens.weight` | Không thêm token, không resize, không huấn luyện embedding |
| Placeholder: `<|vision_pad|>` = 248055, token đặc biệt có sẵn, không phải `<|image_pad|>` (248056) hay `<|video_pad|>` (248057) | Dùng làm `<ev>`; chặn sinh bằng `bad_words_ids`; `mm_token_type_ids = 0` tại vị trí này (là token chữ) |
| transformers 5.24: khi có ảnh, **bắt buộc truyền `mm_token_type_ids`** (1 tại token ảnh) để tính M-RoPE | Luôn truyền; processor tự sinh tensor này |
| `Qwen3_5Model` nhận được cùng lúc `input_ids` và `inputs_embeds`; token ảnh được chèn sau bước embedding; vị trí tính từ `input_ids` | Huấn luyện: tự tính embedding, thay hàng placeholder, truyền cả hai. Sinh: forward hook trên `embed_tokens` |

</div>

<div class="ok">

**Đã chạy** trên một Qwen3.5 thu nhỏ khởi tạo ngẫu nhiên: cùng lớp `Qwen3_5ForConditionalGeneration`, 3 tầng Gated DeltaNet + 1 tầng full attention, có vision encoder và 4 token ảnh, nên đi qua đúng các dòng code của bản 4B. Kết quả:

- **K0.1:** thay Z = embedding của token w thì logits trùng prompt chứa w, sai lệch **0,0**.
- **K0.3:** position_ids giống hệt.
- **K0.2:** đường hook trùng tham chiếu (sai lệch 0,0); sinh greedy 8 token giống hệt.
- **K11.2:** gradient tới được Z, không tham số nào của model nhận gradient.

Script: `scripts/checks/k0_qwen_inject.py`.

</div>

    EV = 248055                                              # <|vision_pad|>
    def build_inputs(model, input_ids, Z):
        emb = model.model.language_model.embed_tokens(input_ids)    # (B, L, 2560)
        mask = input_ids == EV
        assert int(mask.sum()) == Z.shape[0]                         # hợp đồng số lượng
        emb = emb.clone(); emb[mask] = Z.to(emb.dtype)               # Z theo thứ tự xuất hiện
        return emb
    out = model(input_ids=ids, inputs_embeds=build_inputs(model, ids, Z),
                pixel_values=pix, image_grid_thw=thw, mm_token_type_ids=(ids == IMG).int(),
                labels=labels)

### 5.9 Ví dụ trọn luồng với kích thước thật: giàn P.127b bên đường, 3 ô, 3 làn

<div class="tbl">

| Bước | Tensor |
|----|----|
| Tap S3 (biển) | 4 × (49 + 1) = 200 token × 256 |
| Tap P1, P2, P3 (mỗi ô) | panel 16 × 256; digits 3 × 6 × 13; geom 1 × 16 |
| Tap L1–L4 (ranh giới) | 10 × 4 mỗi ranh giới |
| Encoder | S3 → 2 token; mỗi ô → 2 + 1 + 1 = 4 token; mỗi ranh giới → 1 token. Tổng 2 + 12 + 4 = 18 token × 512 |
| Mixer | 18 × 512 → 18 × 512 (bias theo khoảng cách (s, ℓ)) |
| Cầu nối | 18 × 2560, đã khớp RMS |
| Prompt | Khoảng 120 token chữ + 18 placeholder + token ảnh crop (giới hạn `max_pixels`) |
| Đầu ra Q1 | `{"mapping":[{"panel":"P1","lane":"L1"},…],"evidence":["S3","P1",…]}` → validator → `panel_lane/3` → ASP |

</div>

### 5.10 Huấn luyện ba giai đoạn

<div class="tbl">

| Giai đoạn | Huấn luyện | Đóng băng | Dữ liệu | Cổng qua |
|----|----|----|----|----|
| S0 hub | W_in, thân encoder, Q_τ, mixer, decoder | Mọi model chuyên biệt, VLM | Mọi thực thể từ mọi video; đích là đầu ra của chính các model và hình học (không cần nhãn người) | C2a: CE_k(hub) ≤ CE_k(probe) + δ_k; ma trận gắn ID gần đường chéo |
| S1 cầu nối | MLP cầu nối, g_τ | Hub, VLM | Bài "mô tả \[ID\]" | C2b: ≈ probe; xáo trộn Z thì rơi về mức ngẫu nhiên |
| S2 bài chính | LoRA r = 16 + cầu nối | Hub, vision encoder, embedding | Q1–Q7 (episode ghép từ thực thể thật + episode thật) + cặp counterfactual | C3; đối chứng F0 không giảm |

</div>

**LoRA gắn vào các module sau** (tên đã đọc trong mã nguồn):

- 8 tầng full attention: `q_proj`, `k_proj`, `v_proj`, `o_proj`;
- 24 tầng Gated DeltaNet: `in_proj_qkv`, `in_proj_z`, `out_proj`;
- cả 32 tầng: MLP `gate_proj`, `up_proj`, `down_proj`.

Không gắn vào `conv1d`, `in_proj_b`, vision encoder, embedding.

**Tham số:**

- Thân encoder dùng chung khoảng 12,6M;
- chiếu theo họ cộng query khoảng 1,5M;
- mixer khoảng 6,3M;
- cầu nối khoảng 7,9M;
- LoRA khoảng 30M.

### 5.11 Bảo đảm đầu cuối

1.  **Fact loại D và H không đi qua VLM.** Test K11.5: bật / tắt hub thì mọi fact D / H giống hệt.
2.  **Đường chèn đúng tuyệt đối** (K0.1–K0.3, đã chạy). Code tap đúng tuyệt đối (K1.1, K3.1, đã chạy; K3.3 ở P0).
3.  **Thông tin được chứng nhận hai lần:** sau hub (C2a) và sau cầu nối (C2b), đều so với probe trên tensor gốc.
4.  **VLM thật sự dùng latent:** kiểm bằng counterfactual (Mệnh đề 4) và evidence sensitivity (C3).
5.  **Đầu ra VLM vẫn là JSON có ID**, qua validator rồi ASP. Lỗi kết luận bị chặn bởi ngưỡng tính theo Mệnh đề 1.

</div>
