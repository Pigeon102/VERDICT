# Đặc tả method: kênh bằng chứng latent giữa perception và VLM

> **Đã gộp vào [docs/final](../final/README.md) (23/11/2026).** File này là bản nháp trước đó; chỗ nào khác với docs/final thì docs/final đúng (ví dụ: OCR lai, encoder theo thực thể trong latent hub).

Nhựt, 22/11/2026. Bản để review trước khi viết code. Chưa chạy thí nghiệm nào.

Tài liệu này trả lời bốn câu hỏi, theo đúng thứ tự cần trả lời trước khi chạy:
1. Về lý thuyết, kênh latent có thể hơn kênh chữ **khi nào**, và khi nào chắc chắn không hơn (mục 1).
2. Dữ liệu đi từ đâu tới đâu, tensor kích thước bao nhiêu, MLP làm gì (mục 2–4). Các con số kiến trúc ở đây đã kiểm tra trực tiếp trên model thật (mục 2.1).
3. Làm sao chứng minh code đúng **trước khi** có kết quả thí nghiệm: mỗi bước có một phép kiểm tra cho đáp án chính xác (mục 5).
4. Làm sao kiểm tra **tiền đề** của method trước khi đầu tư vào phần VLM: nếu tiền đề sai thì dừng (mục 6).

---

## 1. Mô hình hóa và lý thuyết

### 1.1 Mô hình hóa việc trao đổi

Mỗi model chuyên biệt k (detector biển, OCR, hình học, detector xe) là hàm hợp của hai phần:

```text
vùng ảnh x  ──f_k──▶  h_k  (đặc trưng trước head, vector dày)  ──g_k──▶  y_k  (đầu ra ký hiệu của head)
```

| Kênh | VLM nhận gì |
| --- | --- |
| Chữ (hiện tại) | m_text = S(y): chuỗi ký tự sinh từ y (mã top-k, chuỗi OCR, tọa độ dạng số) |
| Latent (đề xuất) | m_lat = φ(h, y, geo): một vài vector trong không gian embedding của VLM |

VLM sinh đáp án Y (JSON) theo phân phối p_θ(Y | prompt, ảnh, m). Sau đó validator và ASP kiểm tra như cũ.

### 1.2 Khi nào latent có thể hơn chữ

**Mệnh đề 1 (xử lý dữ liệu).** Vì y = g(h) là hàm của h, sai số Bayes nhỏ nhất khi biết (h, y) **không lớn hơn** khi chỉ biết y. Hai sai số bằng nhau khi và chỉ khi y là thống kê đủ (sufficient statistic) cho Y.

Hệ quả:
- **Lợi ích tối đa** của kênh latent cho dữ kiện Y bị chặn bởi Δ(Y) = I(Y; h | y), tức thông tin về Y có trong h mà head đã bỏ đi.
- **Dữ kiện đã có head được huấn luyện đúng cho nó** (mã biển: head 82 lớp của YOLO26-M) thì y gần như đủ, nên Δ ≈ 0. **Latent không được kỳ vọng hơn chữ ở đây.** Điều này khớp với E6: detector top-1 đã nêu đúng 37/41.
- **Dữ kiện không có head nào** thì y không chứa nó, còn h có thể chứa, nên Δ có thể lớn. Ví dụ:
  - hình loại xe trên ô biển ghép P.127c;
  - biển có hướng về phía đường của mình không;
  - xe đang đỗ hay chỉ dừng.

  Đây là chỗ duy nhất kênh latent có cơ sở để hơn.

**Kiểm chứng trên kiến trúc thật.** Head phân loại của YOLO26-M là `Conv2d(256, 82, 1×1)` trên một đặc trưng 256 chiều. Logits là ảnh tuyến tính của h, nên nằm trong không gian con tối đa 82 chiều; ít nhất 174 trong 256 chiều của h bị head bỏ đi. Câu hỏi thực nghiệm là phần bị bỏ đó có chứa thông tin về các dữ kiện không có head hay không. Mục 6 kiểm tra đúng câu hỏi này trước khi làm bất cứ gì với VLM.

### 1.3 Sửa lại một giả thuyết của bản trước

Bản trước đặt giả thuyết "latent giúp gắn quan hệ ô biển ↔ làn". **Giả thuyết này yếu về lý thuyết.** Quan hệ ô ↔ làn là hàm tất định của hình học (thứ tự ô, vị trí làn). Nó tính được chính xác bằng code và đưa thẳng vào ASP như một fact. Không có lý do để VLM phải tự suy ra từ vector.

Vì vậy bản này **bỏ** giả thuyết đó và bỏ token quan hệ. Hình học vẫn được đưa vào token (mục 3.3), nhưng chỉ để VLM biết thực thể ở đâu, không để thay ASP tính quan hệ.

### 1.4 Ba điều kiện để lợi ích lý thuyết thành kết quả thật

Mệnh đề 1 chỉ nói về sai số Bayes, tức với dữ liệu vô hạn. Muốn có lợi ích thật cần cả ba điều kiện, và mỗi điều kiện đều kiểm tra được **trước** thí nghiệm chính:

| # | Điều kiện | Nếu sai thì | Kiểm tra ở |
| --- | --- | --- | --- |
| C1 | **Tiền đề:** với số mẫu có thật, một bộ phân loại nhỏ trên (h, y) đoán Y tốt hơn hẳn bộ phân loại trên y | Không có gì để kênh latent truyền; dừng ở đây | Mục 6.1 |
| C2 | **Dung lượng kênh:** VLM đọc lại được nội dung của h từ token latent, gần bằng probe đọc trực tiếp từ h | Kênh làm mất thông tin; sửa adapter trước khi đi tiếp | Mục 6.2 |
| C3 | **Có dùng:** VLM thật sự dựa vào token latent khi trả lời, không đoán theo chữ | "Lazy VLM", như E6 đã thấy với số tốc độ | Mục 6.3 |

**Phải nói rõ:** lý thuyết không bảo đảm VLM + latent sẽ thắng. Lý thuyết cho biết chỗ nào **có thể** thắng (Δ > 0), và chỗ nào **không thể** thắng (Δ = 0). C1–C3 biến "có thể" thành các phép kiểm tra rẻ, có kết luận rõ, làm trước thí nghiệm chính.

### 1.5 Vì sao counterfactual chống được lazy VLM

Gọi X_t là phần chữ, Z là phần latent. Nếu trong dữ liệu huấn luyện X_t đã dự đoán được Y, mô hình có thể bỏ qua Z mà loss vẫn thấp. Đây chính là hiện tượng E6 thấy với số tốc độ.

**Cách xây cặp:** lấy hai thực thể cùng loại, có nhãn khác nhau (ví dụ ô xe máy và ô ô tô). **Đổi chỗ Z của chúng và đổi nhãn tương ứng**, giữ nguyên X_t. Nhãn sau khi đổi đúng theo cách xây, vì đó là nhãn gốc của từng thực thể.

**Hệ quả:** trong mỗi cặp, X_t giống hệt nhau mà Y khác nhau. Mọi bộ dự đoán chỉ dùng X_t sai ít nhất một nửa số cặp. Vì vậy cực tiểu loss chỉ đạt được khi dùng Z. Đây là tính chất của phân phối huấn luyện, đúng theo cách xây chứ không cần thực nghiệm mới biết.

---

## 2. Kiến trúc thật (đã kiểm tra 22/11/2026)

### 2.1 Số liệu kiểm tra trực tiếp

| Model | Kiểm tra bằng | Kết quả |
| --- | --- | --- |
| Qwen3.5-4B | `config.json` trên Hugging Face | `hidden_size` = 2560; 32 tầng, trong đó 8 tầng full attention (mỗi 4 tầng một), còn lại linear attention (Gated DeltaNet); `tie_word_embeddings` = true; M-RoPE xen kẽ, `partial_rotary_factor` = 0,25; vision encoder ra 2560 chiều; `image_token_id` = 248056 |
| YOLO26-M (`checkpoints/e1_yolo26m_best.pt`) | Chạy thử với pre-hook trên head `Detect` | Đầu vào head: P3 (256, 80, 80), P4 (512, 40, 40), P5 (512, 20, 20) ở ảnh 640. Nhánh phân loại mỗi tầng: DWConv → Conv → DWConv → Conv → **đặc trưng 256 chiều** → `Conv2d(256, 82)`. 82 lớp |
| PP-OCRv4 rec (RapidOCR) | Đọc đầu vào / đầu ra ONNX | Vào (B, 3, 48, W); ra **xác suất softmax (B, T, 6625)**, với T ≈ W/8 |

### 2.2 Hệ quả của kiến trúc lên thiết kế

- **`tie_word_embeddings` = true:** ma trận embedding đầu vào cũng là `lm_head`. **Không thêm token mới vào từ vựng**, vì resize sẽ đổi cả phân phối đầu ra. Placeholder `<ev>` phải là một token đặc biệt **có sẵn** mà mô hình không bao giờ sinh ra (chọn ở P0, đồng thời chặn sinh token đó khi decode). Embedding của từ vựng không được huấn luyện.
- **M-RoPE:** placeholder là token chữ nên nhận vị trí chữ như mọi từ khác. Vị trí 3D của token ảnh tính từ `input_ids`, nên phải **giữ `input_ids`**. Cách chèn đúng là hook trên `embed_tokens` (mục 4.2), không truyền `inputs_embeds` thay cho `input_ids`.
- **Linear attention:** ở 24 tầng linear attention, thông tin của token latent đi vào trạng thái hồi quy như mọi token. Ở 8 tầng full attention, token đáp án nhìn trực tiếp được token latent. Không có cản trở kiến trúc, nhưng thứ tự token có ý nghĩa: ID chữ phải đứng **trước** token latent của nó.

---

## 3. Luồng dữ liệu và kích thước tensor

### 3.1 Toàn cảnh

```text
video frame (1080p)
 ├─ YOLO26-M ── neck ── nhánh cls tầng l ── F_l (256, H_l, W_l) ──[anchor của detection]──▶ h_det ∈ R^256   (biển)
 │                                        └─[RoI-align trên box ô]────────────────────▶ h_pan ∈ R^256   (ô biển ghép)
 ├─ PP-OCRv4 rec(crop) ── P ∈ R^{T×6625} ──[rút về bảng chữ số]──▶ P̃ ∈ R^{T×13}                     (số trên biển / ô)
 ├─ MoGe-2 + Mask2Former + VO (zone_map) ──▶ geo = (s, lateral, lane_idx)                              (mọi thực thể)
 └─ YOLO11m + ByteTrack ── nhánh cls (kích thước kiểm ở P0) ──▶ h_veh; quỹ đạo trong hệ đường            (xe)

        ▼ lưu cache (model chuyên biệt đóng băng, không lan truyền ngược)

Entity e = {id, type, y (ký hiệu), h (dày), geo}
        ▼
Episode = câu hỏi + danh sách thực thể ── serializer S ──▶ chữ có placeholder:  "[P2] <ev><ev> ..."
                                      └─ adapter φ_τ ─────▶ Z ∈ R^{n_ev × 2560}
        ▼
tokenizer ─▶ input_ids ─▶ embed_tokens ─[hook: thay hàng tại <ev> bằng Z]─▶ Qwen3.5-4B (+ ảnh crop) ─▶ JSON
        ▼
validator ─▶ ASP ─▶ vùng / kết luận (không đổi)
```

### 3.2 Lấy đặc trưng, từng họ model

**Biển (h_det).**
- YOLO26-M không dùng NMS: mỗi detection ứng với **một anchor** (tầng l, ô i, j).
- h_det là đặc trưng 256 chiều của nhánh phân loại tại anchor đó, tức đầu vào của `Conv2d(256, 82)` cuối cùng. Lấy bằng forward hook trên lớp áp chót của `cv3[l]`, đọc tại (i, j).
- Theo track: gộp các frame bằng trung bình có trọng số độ tin cậy, ghép với vector của frame có độ tin cậy cao nhất. Kết quả: h ∈ R^512.

**Ô biển ghép (h_pan).**
- Detector chỉ cho box cả giàn biển. Box được tách thành các ô theo cột bằng chiếu cạnh dọc (module mới).
- h_pan là RoI-align (2×2, sau đó lấy trung bình) trên **cùng bản đồ đặc trưng 256 chiều của nhánh phân loại**, ở tầng có stride hợp với kích thước ô. Ô và biển vì vậy dùng chung một không gian đặc trưng.

**Số trên biển / ô (P̃).**
- Lấy P (T × 6625) của PP-OCRv4. Nếu chuyển sang PP-OCRv6 ([03_perception_review_and_vehicles.md](03_perception_review_and_vehicles.md), mục 2), phải kiểm tra trước rằng bộ nhận dạng v6 vẫn ra softmax CTC (B, T, C), rồi đổi chỉ số cột theo từ điển mới.
- Giữ 13 cột: blank, 0–9, và hai cột gộp ("chữ khác", "ký tự khác"). Chuẩn hóa lại cho mỗi hàng có tổng bằng 1.
- **Không mất thông tin về số:** giải mã CTC greedy trên P̃ phải cho đúng chuỗi chữ số mà RapidOCR đang đọc (kiểm tra E2.2, mục 5).

**Hình học (geo).** Lấy từ `zone_map.py`, cho mọi thực thể:
- s: vị trí dọc đường, đơn vị m;
- lateral: độ lệch ngang, đơn vị m, dương là bên phải;
- lane_idx: số nguyên, −1 nếu chưa biết.

**Xe (h_veh).** Làm như biển, trên head của YOLO11m (kích thước kiểm ở P0). Thêm quỹ đạo 2 s gần nhất trong hệ đường: (Δs, Δlateral) lấy mẫu 8 điểm → 16 số; tốc độ; thời gian đứng yên.

### 3.3 Mã hóa vị trí

PE(geo) = [sin(2^k π s/100), cos(2^k π s/100), sin(2^k π lat/10), cos(2^k π lat/10)] với k = 0..5, ghép với one-hot(lane_idx + 1, 7 giá trị). Kết quả: 24 + 7 = **31 chiều**.

---

## 4. Adapter và cách chèn

### 4.1 Adapter φ_τ: một bộ cho mỗi loại thực thể

```text
x_τ = [ LayerNorm(h) ; PE(geo) ; c ]                 c: các số riêng của loại (độ tin cậy, tốc độ, ...)
u   = W2 · GELU( W1 · x_τ + b1 ) + b2                W1: D_τ → 1024,  W2: 1024 → k·2560,  k = 2
Z_e = reshape(u, k, 2560)
Z_e ← α_τ · ρ · Z_e / RMS(Z_e)                        từng hàng; ρ = trung vị RMS các hàng embedding của Qwen (đo ở P0); α_τ học được, khởi tạo 1
```

| Loại τ | D_τ | Ghi chú |
| --- | --- | --- |
| sign | 512 + 31 + 2 | |
| panel | 256 + 31 + 64 + 1 | 64 là đầu ra của bộ mã hóa OCR, nhỏ, học được: Conv1d(13→64, k = 3) × 2, rồi trung bình theo T |
| vehicle | 256 + 31 + 18 | |

**Vì sao phải chuẩn hóa RMS.** Qwen là kiến trúc pre-norm: residual stream mang **độ lớn gốc** của embedding qua mọi tầng; RMSNorm chỉ áp lên nhánh vào attention / MLP. Một vector chèn vào có độ lớn gấp nhiều lần embedding chữ sẽ lấn át residual tại vị trí đó qua cả 32 tầng. Đưa về cùng RMS loại bỏ khả năng này.

**Kích thước:** khoảng 5,5 triệu tham số cho mỗi loại, rất nhỏ so với 4 tỉ của LLM.

### 4.2 Chèn vào mô hình

```python
EV = <id token placeholder, chọn ở P0>

def hook(module, inputs, output):         # forward hook trên embed_tokens
    ids = inputs[0]                        # (B, L)
    mask = ids == EV
    if mask.any():                         # chỉ ở bước prefill; các bước decode không có EV
        output = output.clone()
        output[mask] = Z.to(output.dtype)  # Z: (số <ev> trong batch, 2560), theo đúng thứ tự xuất hiện
    return output
```

**Hợp đồng thứ tự.** Serializer S và adapter φ cùng duyệt một danh sách thực thể **theo cùng một thứ tự**. Hàng thứ j của Z là token `<ev>` thứ j trong prompt. Có test cho hợp đồng này (E5.3).

### 4.3 Gradient đi đâu

- **Loss:** cross-entropy chỉ trên token của JSON đáp án.
- **Giai đoạn A:** LLM đóng băng. Gradient đi qua LLM tới hàng embedding tại `<ev>`, rồi tới φ.
- **Giai đoạn B:** thêm LoRA (r = 16) trên các phép chiếu q/k/v/o và MLP của LLM. Vision encoder đóng băng.
- Model chuyên biệt đóng băng, đặc trưng đọc từ cache, nên không có gradient tới chúng.

---

## 5. Kiểm tra code đúng: mỗi bước có đáp án biết trước

Mỗi phép kiểm tra so với một giá trị **đã biết chính xác**, không so với "kết quả trông hợp lý". Chưa qua phép kiểm tra thì không sang bước sau.

| # | Bước | Phép kiểm tra | Ngưỡng |
| --- | --- | --- | --- |
| E1.1 | h_det | Tính lại logits từ h đã lưu: `Conv2d(256, 82)(h)` phải bằng logits detector trả ra cho đúng detection đó | Sai lệch tuyệt đối tối đa < 1e-4 (fp32). Phép này chứng minh h lấy đúng anchor |
| E1.2 | h_det | Chạy lại hai lần cùng frame | Giống hệt |
| E1.3 | h_pan | RoI-align trên đúng box của biển đơn (không tách ô) cho vector gần h_det của biển đó | Cosine cao; cũng là kiểm tra đúng tầng và đúng tọa độ |
| E1.4 | Tách ô | Số ô và thứ tự trên các giàn biển trong 3 clip | Đúng toàn bộ khi kiểm tay |
| E2.1 | P̃ | Mỗi hàng có tổng bằng 1 | Sai lệch < 1e-5 |
| E2.2 | P̃ | Giải mã CTC greedy trên P̃ bằng chuỗi chữ số RapidOCR đọc ra | Đúng 100% trên mọi crop P.127 |
| E3.1 | geo | s của biển bằng `sign_s` hiện tại; điểm tiếp đất của xe bằng giá trị trong script vẽ video | Bằng nhau trên 24 clip |
| E4.1 | Episode | Đáp án của episode tự viết tay khớp kết quả ASP | Đúng toàn bộ |
| E4.2 | Counterfactual | Trong mỗi cặp: phần chữ giống hệt; nhãn khác; nhãn mỗi bên đúng bằng nhãn gốc của thực thể nguồn | Đúng toàn bộ (kiểm tự động) |
| E4.3 | Chia fold | Không thực thể nào của clip test xuất hiện trong train | Kiểm tự động |
| E5.1 | Chèn | Chèn `Z = embedding của token w` vào `<ev>` cho logits **bằng** prompt có w ở vị trí đó | Sai lệch < 1e-3 (bf16) ở mọi vị trí đầu ra |
| E5.2 | Chèn | Prompt có ảnh và `<ev>` cùng lúc: phần ảnh cho logits như khi không có hook | Như E5.1 |
| E5.3 | Thứ tự | Hoán vị thực thể trong episode thì hàng của Z hoán vị theo, và placeholder nhận đúng hàng | Đúng toàn bộ |
| E5.4 | Gradient | Giai đoạn A: gradient của LLM bằng 0, của φ khác 0. Giai đoạn B: chỉ LoRA và φ có gradient | Đúng |
| E5.5 | Decode | Mô hình không bao giờ sinh token `<ev>` | 0 lần trên 1.000 lần sinh |
| E6.1 | Huấn luyện | Overfit 32 episode | Gần 100% ở mọi nhánh |
| E7.1 | Đánh giá | Dự đoán hoàn hảo cho 100%; dự đoán ngẫu nhiên cho đúng mức kỳ vọng; luật top-1 cho đúng số tính tay | Đúng |
| E7.2 | Song song chữ / latent | Phần ký hiệu của nhánh Tu và nhánh H sinh từ **cùng một** đối tượng Episode | Kiểm tự động |

---

## 6. Kiểm tra tiền đề trước thí nghiệm chính

Ba phép kiểm tra này quyết định **có làm tiếp hay không**. Chúng dùng probe nhỏ, chưa cần huấn luyện VLM, trừ 6.2 và 6.3.

### 6.1 C1: có thông tin để truyền không (Δ)

- Với mỗi dữ kiện F, huấn luyện hai bộ phân loại logistic, chia fold theo clip:
  - (a) trên y + geo (phần ký hiệu);
  - (b) trên h + y + geo.
- Đo khoảng cách về log-loss và độ đúng, kèm khoảng tin cậy bootstrap.
- **Đối chứng bắt buộc:** với F = mã biển, khoảng cách phải ≈ 0. Nếu khoảng cách lớn, nghĩa là có rò rỉ hoặc code sai; dừng lại tìm lỗi.

**Quyết định:**
- Chỉ đưa vào thí nghiệm chính những dữ kiện có (b) hơn (a) rõ ràng.
- Nếu **không dữ kiện nào** qua thì method không có chỗ để đóng góp với dữ liệu này. Dừng lại và báo cáo kết quả âm, không chạy phần VLM.

### 6.2 C2: kênh có giữ thông tin không

- Giai đoạn A: VLM đóng băng, chỉ huấn luyện φ, với bài "mô tả [e]": đọc lại loại, lớp top-1, chuỗi số, lane_idx, s (làm tròn 5 m).
- So độ đúng với probe tuyến tính đọc thẳng từ (h, geo).
- **Đạt:** bằng hoặc gần bằng probe. **Kiểm tra âm:** xáo trộn Z giữa các thực thể thì độ đúng rơi về mức ngẫu nhiên.
- Không đạt thì kênh đang làm mất thông tin. Sửa φ (độ lớn, số token k, chuẩn hóa) trước khi đi tiếp.

### 6.3 C3: VLM có dùng latent không

Sau giai đoạn B, áp dụng các can thiệp ở mục 1.5 lên tập test:
- **Evidence sensitivity:** tỉ lệ đáp án đổi **đúng** khi Z bị đổi chỗ.
- **Chỉ số ngược:** tỉ lệ đáp án đổi khi can thiệp không liên quan.

Mục 1.5 dự đoán: H−cf có sensitivity thấp (lazy), H có sensitivity cao.

---

## 7. Dữ kiện mục tiêu và các nhánh so sánh

### 7.1 Dữ kiện (chọn theo mục 1.2)

| Dữ kiện | Head có sẵn? | Kỳ vọng theo lý thuyết | Nhãn hiện có |
| --- | --- | --- | --- |
| F0 Mã biển | Có (82 lớp) | Δ ≈ 0: **đối chứng** | Có, trên 24 clip |
| F1 Số trên biển / ô khi mờ hoặc che | Một phần (OCR top-1) | Δ nhỏ tới vừa (P̃ giữ phân phối theo từng vị trí ký tự) | 8 biển P.127 + ô của 3 giàn biển |
| F2 Hình loại xe trên ô P.127c | Không | Δ có thể lớn | 2 clip |
| F3 Biển hướng về đường của mình | Không | Δ có thể lớn | Chưa có |
| F4 Xe đỗ hay chỉ dừng | Không (chỉ có cờ đứng yên) | Δ có thể lớn | Chưa có |

**Thiếu nhãn là điểm nghẽn thật sự.** Các dữ kiện F2–F4, nơi method có cơ sở để hơn, hầu như chưa có nhãn ở mức thực thể. Với số mẫu ở mức vài chục thì C1 không cho kết luận đáng tin. Trước 6.1 cần **gán nhãn ở mức thực thể** cho ít nhất hai trong F2–F4, khoảng vài trăm thực thể mỗi dữ kiện, chia theo clip. Nguồn: bộ 315 video, hoặc thêm clip RoadBuddy. Nếu chỉ dùng 24 clip hiện có thì chỉ kiểm được code (mục 5) và F0, F1.

### 7.2 Các nhánh

Tất cả cùng episode, cùng crop ảnh, cùng LoRA, cùng số bước.

| Nhánh | Đầu vào | Vai trò |
| --- | --- | --- |
| T0 | Gói chữ I4, không huấn luyện | Mốc |
| Tu | Chữ: top-k + xác suất (lớp, OCR), geo dạng số | **Baseline phải thắng**: cùng mọi thông tin ký hiệu với H |
| H | Tu + Z | **Nhánh chính** |
| L | Chỉ ID + Z | Latent một mình |
| H−cf | H, không có cặp counterfactual | Kiểm tra mục 1.5 |
| H−road | H, PE theo tọa độ ảnh thay cho tọa độ đường | Tác dụng của hệ tọa độ đường |
| Probe | Bộ phân loại nhỏ trên (h, y, geo), từng dữ kiện | Mốc tham chiếu ở mức Bayes với cùng dữ liệu. VLM + latent không cần vượt Probe; lợi thế của VLM là một mô hình trả lời mọi dữ kiện cùng ngữ cảnh luật, và đầu ra đi thẳng vào validator / ASP |

**Claim được phép nêu trong paper**, nếu C1–C3 qua và H > Tu ở F2–F4: kênh latent cho phép VLM quyết định những dữ kiện không có head perception nào, từ đặc trưng trước head của các model chuyên biệt đóng băng, mà vẫn giữ được kiểm chứng bằng luật. Ở F0, H phải ngang Tu.

---

## 8. Đã có và còn thiếu

| Thành phần | Đã có | Còn thiếu |
| --- | --- | --- |
| YOLO26-M | Checkpoint; kích thước neck và head đã kiểm tra; track trên 24 clip (chỉ lưu top-k lớp và box) | Hook lấy h tại anchor của detection (cần ánh xạ detection → anchor ở head không NMS); chạy lại để lưu h |
| PP-OCRv4 | `read_speed_crops.py`; đã biết đầu ra là ma trận xác suất | Lưu P̃; bộ mã hóa OCR |
| Tách ô biển ghép | Không có | Module mới |
| Hình học | `zone_map.py`, file `.npz` cho 24 clip | Tách hàm (s, lateral, lane_idx) theo từng thực thể ra khỏi script vẽ video |
| YOLO11m + ByteTrack | Có, nằm trong script vẽ video | Kích thước head; hook lấy h; tách thành module |
| Qwen3.5-4B | Đã chạy qua vLLM (E6); đã đọc config | Chạy bằng Hugging Face (kvenv chưa cài `transformers`; config ghi phiên bản 4.57.0.dev0); chọn placeholder; đo ρ; hook |
| Ontology, ASP, validator, gói chữ I0–I4 | Có | Nhánh Tu; bộ ghép episode và mẫu kịch bản |
| Nhãn | 24 clip, mức quy định (không phải mức thực thể); `lane_scope` đều là `ALL` | **Nhãn mức thực thể cho F2–F4** |
| GPU | Kaggle T4 (fp16); máy local không có GPU | Xác nhận server RTX 3090 (bf16) |

---

## 9. Thứ tự làm

Mỗi bước chỉ bắt đầu khi bước trước qua hết phép kiểm tra ở mục 5 / 6.

1. **Môi trường VLM:** Hugging Face + Qwen3.5-4B; E5.1, E5.2, E5.5; đo ρ.
2. **Đặc trưng biển:** E1.1, E1.2.
3. **OCR:** E2.1, E2.2.
4. **Hình học theo thực thể:** E3.1.
5. **Tách ô:** E1.3, E1.4.
6. **Đặc trưng xe.**
7. **Nhãn mức thực thể** cho F2–F4 (song song với bước 2–6, cần Nhân).
8. **C1 (mục 6.1).** Nếu không dữ kiện nào qua thì dừng.
9. **Bộ ghép episode, counterfactual, chia fold:** E4.1–E4.3.
10. **Adapter + chèn + huấn luyện:** E5.3, E5.4, E6.1, E7.2.
11. **C2 (mục 6.2).**
12. **Bộ đánh giá:** E7.1.
13. **Đăng ký trước:** chốt nhánh, siêu tham số, metric, luật quyết định; commit.
14. **Thí nghiệm chính, rồi C3 (mục 6.3).**
