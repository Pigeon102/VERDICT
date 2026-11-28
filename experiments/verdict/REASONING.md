# Suy luận vùng hiệu lực: ASP, tính đúng và cận rủi ro

**Code:**
- `asp/zone.lp`: điểm kết thúc, `open`, abstain;
- `asp/relations.lp`: quan hệ, không có vùng, câu hỏi "áp cho đường mình";
- `ontology/build/facts.lp`: sinh từ ontology.

**Test:** `tests/test_asp_zone.py`. Gồm 49 tình huống cũ và 9 tình huống quan hệ, cộng một test kiểm chương trình chỉ có một answer set. **Việc:** R1 trong [PLAN.md](PLAN.md).

## 1. Vai trò của từng phần

| Phần | Được phép quyết | Không được quyết |
| --- | --- | --- |
| Perception (P1–P4) | Mã biển (P2), thời điểm đi ngang (P3), ứng viên nút giao (P4) | Biển có áp cho đường mình không; vùng |
| VLM | Dữ kiện loại I: biển có áp cho đường mình không, ứng viên nào thật là nút giao, loại biển phụ | Mã biển, vùng, quan hệ |
| ASP + ontology | Vùng, lý do kết thúc, quan hệ, abstain | Bất kỳ dữ kiện nào về ảnh |

VLM không bao giờ đưa ra kết luận pháp lý. Mọi kết luận là hàm tất định của các dữ kiện, nên kiểm lại được bằng tay.

## 2. Phép suy luận

Mỗi chuỗi clip là một chương trình ASP. Thời gian được đổi sang số nguyên (0,1 s).

**Đầu vào:**
- mỗi quy định r có: `reg_sign(r, c)`, `start_s(r, s_r)` (lúc xe đi ngang), `applies(r, a)`, và `param(r, v)` khi có tham số;
- mỗi sự kiện e có: `event(e, τ, s_e)` với loại τ (`intersection`, `minor_access`, `video_end`, mã biển hết hạn chế), kèm độ tin cậy;
- lựa chọn kết thúc: `chosen_end(r, e)`, hoặc `chosen_open(r)`, hoặc `chosen_unknown(r)`.

Trong pipeline hiện tại, `chosen_end` là nút giao đầu tiên đã được xác nhận sau điểm đi ngang. VLM không chọn trực tiếp.

**Từ ontology:** `extent_kind(c, k)`, `ends_at(c, τ)`, `terminates(c', c)`, `family(c, f)`, `norm_action(c, α)`, `action_includes(α, β)`.

**Định nghĩa** (trích các luật chính):

1. **Không có vùng:** r không có vùng nếu `extent_kind(c, road_entry)` (Điều 26.3), hoặc `applies(r, no)`. Nếu `applies(r, unsure)` thì r bị chặn: abstain với lý do `applies_unknown`.
2. **Điểm kết thúc hợp lệ:** e là điểm kết thúc hợp lệ của r khi s_e > s_r và một trong hai điều sau đúng:
   - `ends_at(c, τ_e)`;
   - e là điểm đi ngang của một biển bác bỏ r (mục 3).
3. **Quan hệ:** với r₁ đang hiệu lực khi xe đi ngang r₂ (s₁ < s₂ và chưa có điểm kết thúc tin cậy nào của r₁ trước s₂):
   - **bác bỏ:** cùng họ khác tham số, hoặc `terminates(c₂, c₁)`;
   - **chồng lấp:** cùng mã cùng tham số, hoặc `action_includes(α₁, α₂)`;
   - **bổ sung:** các trường hợp còn lại, khi r₂ cũng là biển có vùng.
4. **Vùng:** zone(r) = [s_r, s_e] khi `chosen_end(r, e)` là điểm kết thúc hợp lệ và không có điểm kết thúc hợp lệ, tin cậy nào sớm hơn s_e. Nếu có điểm như vậy, r bị **abstain** với lý do `earlier_valid_event_skipped`. Nguyên tắc "kết thúc ở điểm sớm nhất" theo Điều 26.8.
5. **Open:** zone(r) = [s_r, ∞) khi `chosen_open(r)` và không có điểm kết thúc hợp lệ, tin cậy nào. Ngược lại abstain với lý do `open_but_valid_end_observed`.

**Phân tầng:** tầng quan hệ chỉ đọc sự kiện đầu vào; một biển bác bỏ không sinh ra sự kiện mới. Vì vậy chương trình không có vòng phụ thuộc qua phủ định, và luôn có **đúng một** answer set. Test `test_relations_program_has_one_answer_set` kiểm điều này. Kết luận không phụ thuộc thứ tự tìm kiếm của bộ giải.

## 3. Tính đúng (soundness)

**Mệnh đề.** Giả sử:
- (i) mọi dữ kiện đầu vào đều đúng với thực tế: mã, thời điểm đi ngang (trong sai số δ), câu trả lời "áp cho đường mình", và loại của từng sự kiện;
- (ii) mọi nút giao thật nằm giữa điểm đi ngang và điểm kết thúc thật đều có mặt trong danh sách sự kiện;
- (iii) ontology mã hóa đúng Điều 26 cho các mã trong phạm vi.

Khi đó mọi vùng mà chương trình xuất ra đều trùng với vùng theo luật, sai lệch không quá δ ở mỗi đầu. Mọi kết luận "không có vùng" cũng đúng.

**Chứng minh (phác).**
- Theo (iii), tập điểm kết thúc hợp lệ của r đúng bằng Term(c) theo văn bản luật, cộng với các biển bác bỏ.
- Theo (ii), điểm kết thúc thật e\* (điểm hợp lệ sớm nhất sau s_r) có mặt trong đầu vào.
- Luật 4 chỉ xuất vùng [s_r, s_e] khi không có điểm hợp lệ nào sớm hơn s_e, tức e = e\*. Nếu chương trình chọn một điểm muộn hơn e\*, luật `skipped` chặn lại và chương trình abstain chứ không xuất vùng sai.
- Luật 1 chỉ dùng mã (theo (iii)) và câu trả lời "áp cho đường mình" (theo (i)).
- Quan hệ là hàm của mã, tham số và thứ tự thời gian, đều đúng theo (i).

Như vậy mọi kết luận được xuất ra là đúng. ∎

**Hệ quả quan trọng:** chương trình không bao giờ "đoán". Khi tiền đề mâu thuẫn hoặc thiếu, nó abstain. Mọi sai sót của vùng xuất ra đều truy được về một dữ kiện đầu vào sai, có id cụ thể.

## 4. Cận rủi ro

Gọi P_r là tập dữ kiện mà kết luận về r thực sự dùng: mã của r, thời điểm đi ngang của r, câu trả lời "áp cho đường mình" của r, loại của sự kiện kết thúc, các sự kiện nằm giữa (có hay không), và các biển có quan hệ với r. Theo mục 3, nếu mọi dữ kiện trong P_r đúng thì kết luận về r đúng. Theo cận hợp (union bound):

  P(kết luận về r sai) ≤ Σ_{f ∈ P_r} P(f sai)

**Cách dùng trong thực nghiệm:**
- Mỗi dữ kiện mang một độ tin cậy:
  - điểm detector hoặc classifier;
  - P(intersection) đọc từ logprob của VLM;
  - xác suất của câu trả lời "áp cho đường mình".
- Ngưỡng của từng dữ kiện được chọn trên **val**, sao cho tỉ lệ sai thực đo của dữ kiện đó dưới mức mục tiêu ε_f.
- Một kết luận chỉ được xuất ra khi mọi dữ kiện trong P_r vượt ngưỡng. Khi đó, nếu phân phối của test giống val, rủi ro của kết luận ≤ Σ ε_f.

**Giới hạn:** cận hợp khá lỏng khi P_r dài, ví dụ vùng có nhiều nút giao xen giữa. Nó cũng phụ thuộc giả định val và test cùng phân phối; tập val chỉ có 8 clip. Đường coverage–risk thực đo trên test là bằng chứng chính. Cận lý thuyết dùng để giải thích *vì sao* abstain làm giảm rủi ro, không thay cho số đo.

## 5. Điều paper được nói và không được nói

**Được nói:**
- Kết luận kiểm chứng được: mỗi vùng kèm id của mọi dữ kiện đã dùng.
- Mô hình ngôn ngữ không thể tạo ra kết luận trái luật: ASP chặn mọi lựa chọn bỏ qua một điểm kết thúc hợp lệ sớm hơn (đo bằng tỉ lệ abstain theo từng lý do).
- Rủi ro của kết luận bị chặn bởi rủi ro của các dữ kiện.

**Không được nói:**
- Hệ thống "đúng" khi perception sai. Điều kiện (ii) thường bị vi phạm: perception bỏ sót nút giao thì vùng kết thúc muộn.
- Ontology đã được kiểm đủ. Cả 60 mục đang ở `verified: false`; phải kiểm ít nhất 4 mã trong phạm vi trước khi viết claim C2.
