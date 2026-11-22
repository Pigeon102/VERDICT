<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 2). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="ly-thuyet" class="section tab" hidden="">

## Bài toán và khung lý thuyết

Tab này định nghĩa mọi đối tượng, cách tính vùng hiệu lực, cách kết luận vi phạm, và các mệnh đề mà phần thiết kế dựa vào. Mỗi mệnh đề có cách kiểm chứng (tab 8).

### 2.1 Đối tượng

<div class="eq">

Video V = (I_t), t = 0..T−1, tần số f (fps) Pose camera (R_t, C_t) ∈ SO(3) × R³ trong hệ thế giới W (gốc tại camera ở t = 0) Mặt đất Π_t: y = a_t·x + b_t·z + c_t (khớp RANSAC trên điểm 3D của pixel mặt đường) Quỹ đạo γ(t) = hình chiếu của C_t lên Π, làm trơn Trục s s(t) = độ dài cung của γ từ 0 tới t; σ_s(t) = độ bất định (s, ℓ) với điểm X trên mặt đất: s(X) = vị trí chiếu lên γ, ℓ(X) = khoảng cách có dấu (+ là bên phải) Thực thể S (biển), P (ô biển ghép), U (biển phụ), E (sự kiện), L (làn), V (xe), ego (xe mình)

</div>

### 2.2 Quy định và vùng hiệu lực

<div class="eq">

Quy định r = (code, θ, a_r) θ: tham số (số, khung giờ, loại xe), a_r: biển neo Điểm qua biển s_r⁰ = s(t\*) với t\* = thời điểm đầu tiên xe mình tới mặt phẳng ngang qua biển (từ vị trí 3D của biển, P7); cộng offset nếu có S.502 Tập kết thúc Term(code) ⊆ {junction, end_sign(code), same_family_new, length(S.501), ...} (từ ontology) ngõ hẻm KHÔNG thuộc Term (Điều 26.9) Điểm kết thúc s_r^end = min{ s_e : e ∈ E, type(e) ∈ Term(code), s_e \> s_r⁰, e hợp lệ } Vùng Z_r = \[s_r⁰, s_r^end) nếu có e; Z_r = \[s_r⁰, s_end_video) gắn cờ "open" (bị kiểm duyệt phải) nếu không có Biển đi vào code ∈ {P.101, P.102}: không có vùng; ràng buộc tại điểm đi vào (Điều 26.3) Diện tích A_r(t) = { pixel p : p ∈ mặt đường ∩ phần đường cùng chiều, s(p) ∈ Z_r }

</div>

### 2.3 Quy định theo làn (biển ghép)

<div class="eq">

Biển ghép r có n ô, đếm từ trái: r_i = (θ_i, VehTypes_i), i = 1..n Ánh xạ π: {1..n} → L_ours ∪ {⊥} L_ours = các làn cùng chiều, đếm từ trái Quy định con r_i áp cho xe v tại t ⇔ lane(v, t) = π(i) ∧ s(v, t) ∈ Z_r P.127c xe v thuộc loại c phải ở làn π(i) với c ∈ VehTypes_i (QCVN B.27c: "đi đúng làn đường") R.412x làn dưới biển chỉ cho loại reserved_for(x); xe loại khác trong làn đó là vi phạm

</div>

**Mệnh đề 6 (gán ô ↔ làn tất định).** Nếu một trong hai điều kiện sau thỏa:

- biển treo trên làn, và hình chiếu tâm ô xuống mặt đường rơi vào đúng một làn;
- biển đặt bên đường, và n = \|L_ours\| thấy được (theo quy ước bố trí của QCVN B.27b, B.27c);

thì π(i) xác định duy nhất: π(i) = làn chứa hình chiếu, hoặc π(i) = i. Ngoài hai trường hợp đó, π là fact loại I (VLM, câu hỏi Q1); không đủ bằng chứng thì π = ⊥ và mọi kết luận theo làn bị từ chối.

### 2.4 Kết luận ba giá trị và từ chối

<div class="eq">

Mỗi fact f có xác suất p_f (từ model, đã hiệu chỉnh) và ngưỡng τ_f ∈ (0,5; 1\]: val(f) = T nếu p_f ≥ τ_f val(f) = F nếu p_f ≤ 1 − τ_f val(f) = U ngược lại (không xác định) Vi phạm loại k có tập tiền đề quyết định Prem_k. Đánh giá theo logic Kleene K3: violation(v, r) = ∧\_{f ∈ Prem_k} val(f) T → Violation F → Compliant U → Abstain(v, r, {f : val(f) = U})

</div>

**Mệnh đề 1 (từ chối an toàn).** Nếu mọi fact được khẳng định (T hoặc F) đều đúng và luật đúng, thì mọi kết luận Violation / Compliant đều đúng. Tổng quát:

<div class="eq">

P(kết luận sai \| đã kết luận) ≤ Σ\_{f ∈ Prem_k} P(f sai \| f được khẳng định)

</div>

*Chứng minh:* một kết luận sai đòi hỏi ít nhất một tiền đề được khẳng định mà sai; áp dụng union bound.

*Hệ quả thiết kế:* chọn τ_f trên tập hiệu chỉnh sao cho tỉ lệ sai của từng fact khi được khẳng định ≤ ε / \|Prem_k\|. Khi đó tỉ lệ kết luận sai ≤ ε. Ngưỡng được chọn bằng tính toán, không chọn tay.

### 2.5 Phân loại fact

<div class="tbl">

| Loại | Định nghĩa | Ai quyết định | Hệ quả |
|----|----|----|----|
| D | Là hàm tất định của đầu ra các module khác | Code | Không cần VLM; kiểm thử bằng đáp án chính xác |
| H | Có head được huấn luyện cho đúng dữ kiện đó | Model chuyên biệt | Theo E6, VLM không thêm giá trị |
| I | Không có head; cần ngoại hình + ngữ cảnh + luật | VLM | Chỉ chỗ này có latent và benchmark VLM |

</div>

### 2.6 Lý thuyết của kênh latent

Mỗi model chuyên biệt k gồm hai phần: x → h_k (đặc trưng trước head) → y_k = g_k(h_k) (đầu ra ký hiệu). Kênh chữ truyền S(y); kênh latent truyền z = E(h, y, geo).

**Mệnh đề 2 (giới hạn trên của lợi ích).** Vì y là hàm của h, ta có I(Y; h, y) = I(Y; y) + I(Y; h \| y). Sai số Bayes khi biết (h, y) không lớn hơn khi biết y, và bằng nhau khi I(Y; h \| y) = 0. Hệ quả:

- Với fact loại H (mã biển; head 82 lớp của YOLO26-M được huấn luyện cho đúng việc đó), I(Y; h \| y) ≈ 0, nên latent không có lợi. Đây là bài **đối chứng**.
- Với fact loại I, y không chứa Y, nên lợi ích có thể lớn.
- Kiến trúc thật cho thấy chỗ thông tin bị bỏ: head là `Conv2d(256 → 82)`, ảnh của nó có hạng ≤ 82, nên ít nhất 174 chiều của h bị bỏ đi.

**Mệnh đề 3 (chứng nhận bảo toàn thông tin, cận biến phân Barber–Agakov).** Với mọi bộ giải mã q:

<div class="eq">

I(Y_k; z) ≥ H(Y_k) − E\[ −log q(Y_k \| z) \]

</div>

Vì vậy cross-entropy của decoder đọc lại fact Y_k từ token z cho một **cận dưới có thể đo** của lượng thông tin z giữ về Y_k. So với probe đọc thẳng từ h: nếu hai cross-entropy gần nhau, hub không làm mất thông tin về Y_k.

**Mệnh đề 4 (counterfactual buộc mô hình dùng latent).** Xây cặp (X_t, Z, Y) và (X_t, Z', Y') với cùng phần chữ X_t, latent khác, nhãn khác (Y ≠ Y'), bằng cách đổi chỗ latent của hai thực thể và đổi nhãn theo. Khi đó mọi bộ dự đoán chỉ dùng X_t sai ít nhất một nửa số cặp, nên cực tiểu loss đòi hỏi dùng Z. Điều này đúng theo cách xây dữ liệu, không cần thực nghiệm.

**Mệnh đề 5 (theo dõi trong hệ thế giới).** Giả sử:

- detection và hình học không nhiễu;
- mọi xe chuyển động với vận tốc hằng số trong W;
- không có hai xe trong cùng cổng ghép.

Khi đó tracker không đổi ID qua mọi đoạn che khuất ≤ T_lost: dự đoán trùng vị trí thật, và chỉ detection thật nằm trong cổng. Xe đứng yên (vận tốc = 0) là trường hợp đặc biệt: cổng không nở theo thời gian.

### 2.7 Metric

<div class="tbl">

| Tầng | Metric | Định nghĩa |
|----|----|----|
| Vùng | Đúng quy định | Quy định có nhãn được hệ thống tạo vùng với đúng mã (và đúng θ) |
| Vùng | Trạng thái kết thúc | open / kết thúc khớp nhãn |
| Vùng | Sai số điểm bắt đầu / kết thúc | \|s_pred − s_gt\| (m), chỉ trên quy định có cả hai |
| Vùng | Zone IoU | \|Z_pred ∩ Z_gt\| / \|Z_pred ∪ Z_gt\| trên trục s |
| Vùng | Kết thúc nhầm | Hệ thống kết thúc vùng trong khi nhãn nói còn hiệu lực |
| Làn | Đúng π | π(i) khớp nhãn với mọi i; tách treo / bên đường |
| Vi phạm | P / R / F1 | Theo loại vi phạm và loại xe (xe máy / ô tô) |
| Tin cậy | Coverage–risk | Tỉ lệ đã kết luận và tỉ lệ sai trong số đã kết luận, quét τ |
| Theo dõi | HOTA, IDF1, IDSW, ghép lại sau che khuất | Trên nhãn MOT; thêm sai số thời gian đứng yên |
| Latent | Cận thông tin, evidence sensitivity | Mệnh đề 3; tỉ lệ đáp án đổi đúng khi latent bị can thiệp |

</div>

</div>
