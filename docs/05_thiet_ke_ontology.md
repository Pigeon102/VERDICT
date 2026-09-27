# Thiết kế ontology QCVN 41:2024

Ontology là **"hợp đồng" chung** giữa mọi thành phần của VERDICT: nó định nghĩa hệ thống được phép nói gì về một biển báo, biển đó có nghĩa pháp lý gì, hiệu lực bắt đầu và kết thúc ở đâu, và khi các quy định chồng lên nhau thì cái nào thắng. Người A phụ trách; lịch từng bước nằm trong [kế hoạch M1](VERDICT_ke_hoach_M1.md) (mục A2).

## 1. Vì sao cần ontology trước mọi thứ khác

| Thành phần | Không có ontology | Có ontology |
| --- | --- | --- |
| Detector | Mỗi dataset đặt tên lớp một kiểu | Mỗi lớp ánh xạ về một mã QCVN (P.127, DP.134…) |
| MLLM | Sinh văn bản tự do, khó kiểm | Chỉ chọn giá trị trong enum lấy từ ontology, luôn có `unknown` |
| Zone | Heuristic viết tay cho từng biển | Tính từ luật kết thúc của họ biển; đây là cốt lõi M1 |
| ASP | Rule rời cho từng biển | Rule chung cho mỗi họ biển, tham số lấy từ ontology |
| Gán nhãn gold | Người gán tự phán đoán | Người gán chọn lý do kết thúc từ danh sách cố định |

Ontology còn cho một kết quả nghiên cứu riêng: **bảng khả năng kiểm chứng**, cho biết quy định nào kiểm chứng được từ camera hành trình và quy định nào không. Ví dụ biển cấm xe trên 10 tấn cần biết tải trọng xe, mà camera không thấy được, nên vi phạm loại này luôn phải abstain.

## 2. Cơ sở pháp lý (đã có văn bản gốc)

Văn bản gốc: **Thông tư 51/2024/TT-BGTVT** kèm **QCVN 41:2024/BGTVT**, tải từ Cổng văn bản Chính phủ, lưu và mô tả ở [docs/refs/](refs/README.md). Các điều khoản quyết định cấu trúc ontology:

| Điều khoản | Nội dung | Tầng |
| --- | --- | --- |
| Điều 4 (tr. 7) | Thứ tự hiệu lực: người điều khiển giao thông > đèn > biển > vạch > cọc tiêu… ; biển tạm thời thắng biển cố định | 6 |
| Điều 15 (tr. 17) | Biển cấm và hiệu lệnh áp dụng trên tất cả làn hoặc một số làn theo biển | 3 |
| Điều 23 (tr. 22) | Cấm theo thời gian dùng biển phụ S.508 | 3 |
| **Điều 26 (tr. 22–23)** | Vị trí đặt và **phạm vi hiệu lực** của biển cấm: 26.1 hiệu lực từ vị trí đặt biển, S.502 cho khoảng cách; 26.3 P.101–P.120 không có phạm vi, không có biển hết cấm; 26.5 P.121, P.128 tới hết S.501 hoặc DP.135; 26.6 P.123 tại khu vực đặt biển; 26.7 P.124 tại nút giao / chỗ mở dải phân cách; **26.8 P.125–P.127, P.130, P.131 tới nút giao tiếp giáp hoặc biển hết cấm**; **26.9 giao với ngõ, hẻm, lối vào cơ quan không kết thúc lệnh cấm** | 4, 5 |
| Điều 34 (tr. 28) | Hiệu lực biển hiệu lệnh; R.420/R.421 không bị nút giao cắt | 4 |
| Điều 41, Phụ lục F (tr. 32, 151–157) | Danh mục và ý nghĩa biển phụ S.501–S.510 | 3 |
| Phụ lục B (tr. 80–97) | Ý nghĩa từng biển cấm; B.33–B.35: DP.133 hết P.125/P.126, DP.134 hết P.127, DP.135 hết P.121 và P.125–P.131 | 1, 2, 4 |
| Phụ lục D.17–D.18 (tr. 127) | R.420 / R.421 khu đông dân cư; P.127a hiệu lực tới R.421 (B.27a) | 4, 6 |

Những gì phần trước (lấy từ trang tổng hợp) nói về hiệu lực biển cấm là đúng với Điều 26.8, nhưng **chưa đủ**: không phải biển cấm nào cũng hết ở nút giao. Ontology mô tả sự khác nhau này bằng trường `extent.kind` (mục 3).

Mọi mục ontology ghi `source` gồm điều khoản, trang và câu trích. Mục chỉ đổi `verified: true` sau khi Người A đối chiếu với PDF.

## 3. Cấu trúc 6 tầng

1. **Danh mục biển**: mã QCVN, nhóm (P/R/W/I/S/DP), tham số (tốc độ, tải trọng…), ánh xạ tới lớp detector.
2. **Ngữ nghĩa quy phạm**: cấm / bắt buộc / cho phép; hành vi bị điều chỉnh; đối tượng áp dụng.
3. **Biển phụ**: mỗi loại S.5xx sửa trường nào (độ dài zone, độ lệch điểm bắt đầu, loại xe, khung giờ, làn, hướng), kiểu giá trị, đi được với biển chính nào.
4. **Phạm vi hiệu lực**: kiểu hiệu lực `extent.kind` theo Điều 26 (`segment`, `distance`, `at_junction`, `road_entry`, `area`, `marker`), luật bắt đầu, danh sách sự kiện kết thúc (`ends_at`), và với biển hết cấm thì danh sách biển bị chấm dứt (`terminates`).
5. **Từ vựng sự kiện**: nút giao, `minor_access` (ngõ, hẻm: không kết thúc, Điều 26.9), vị trí quy định dừng đỗ, biển hết cấm, R.420/R.421, video kết thúc; mỗi sự kiện có trường `observable`.
6. **Ưu tiên và ngoại lệ** (`asp/priority.lp`): thứ bậc Điều 4.1; biển tạm thời thắng biển cố định (Điều 4.2); trong phạm vi P.127a hoặc R.420, gặp P.127 thì theo P.127 (B.27a b, D.17 d). Chưa có: biển phụ đè trường của biển chính, giới hạn mặc định khi hết biển.

Mỗi mục có trường `source` ghi điều khoản trích dẫn.

Ví dụ hai mục YAML (nội dung minh hoạ, phải đối chiếu văn bản):

```yaml
P.127:
  group: prohibition
  name: "Tốc độ tối đa cho phép"
  norm: {deontic: forbidden, action: exceed_speed, param: {speed_kmh: int}}
  detector_classes: ["Speed limit 50hm/h", "Speed limit 70hm/h"]
  extent:
    start: sign_position            # + offset nếu có S.502
    ends_at: [intersection, DP.134, DP.135, same_family_sign]
  supplements_allowed: [S.501, S.502, S.505a, S.508]
  observability: {speed: estimable_with_uncertainty}
  source: "QCVN 41:2024, <điều/mục>"

S.508:
  kind: supplement
  modifies: time_window
  value: {type: time_range, grammar: "HHh-HHh"}
  read_by: ocr
  source: "QCVN 41:2024, <điều/mục>"
```

## 4. Một nguồn, nhiều sản phẩm

YAML trong git là nguồn chuẩn duy nhất. Script biên dịch sinh ra 4 sản phẩm trong `ontology/build/`, không ai sửa tay:

| File | Ai dùng |
| --- | --- |
| `class_map.csv` | Detector: lớp → mã QCVN |
| `output_schema.json` | MLLM: schema Regulatory IR, enum từ ontology |
| `evidence_packet.schema.json` | Bộ dựng gói bằng chứng |
| `facts.lp` | ASP: `family/2`, `ends_at/2`, `modifies/2`… |

Không dùng OWL/Protégé ở giai đoạn này: nặng mà không thêm gì, vì suy luận đã do ASP đảm nhận.

Nhờ tách tham số ra fact, rule ASP tính zone viết chung cho mọi họ biển:

```prolog
zone_start(R, S+Off) :- sign_at(R, S), offset(R, Off).
zone_start(R, S)     :- sign_at(R, S), not has_offset(R).
ends_by(R, E, SE) :- family(R, F), ends_at(F, T), event(E, T, SE),
                     zone_start(R, S0), SE > S0.
zone_end(R, SE) :- ends_by(R, E, SE), not earlier_end(R, SE).
open_zone(R)    :- zone_start(R, _), not ends_by(R, _, _).   % bị cắt dở
```

Trong kiến trúc M1, MLLM chọn **sự kiện kết thúc cụ thể** (`termination.event`) và ASP kiểm lựa chọn đó: loại sự kiện có nằm trong `ends_at` không, có sự kiện hợp lệ nào sớm hơn với confidence cao không.

## 5. Quy trình xây dựng

1. **Chốt phạm vi**: khoảng 30–50 mã, phủ hết 82 lớp detector, toàn bộ biển cấm P và hết cấm DP, R.420/R.421, biển phụ S.501–S.509. Không làm cả QCVN.
2. **Trích xuất**: LLM soạn nháp từng mục từ văn bản; Người A kiểm từng mục với điều khoản gốc và ghi trích dẫn; Người B kiểm chéo riêng phần luật bắt đầu/kết thúc. *Trạng thái 27/09: 37 mục nháp có trích dẫn; chờ Người A đối chiếu (danh sách câu hỏi trong [báo cáo ontology](ontology_report.md#11-câu-hỏi-mở-cho-người-a)).*
3. **Viết rule ASP theo họ biển**, không theo từng mã.
4. **Test tình huống** như unit test, tối thiểu 40 test (ví dụ: biển cấm ở s=100, nút giao ở s=250 → zone [100, 250]). Hai loại: `asp/tests/cases/` (rule, tự khai fact) và `asp/tests/legal/` (chạy cùng ontology thật, mỗi file ghi điều khoản căn cứ). Hiện có 19 + 29 = 48; kiểm thử đột biến 12/12 (`scripts/asp_mutation_check.py`).
5. **Kiểm tra tự động trong CI**: lớp detector nào cũng có ánh xạ; sự kiện nào cũng có `observable`; tổ hợp biển phụ hợp lệ.
6. **Gắn phiên bản**: v0.1 (tuần 2, class map), v0.5 (tuần 4, schema + ASP), **v1.0 (tuần 8) đóng băng** trước khi gán gold zone.

Chỗ dễ sai nhất là luật kết thúc zone của từng họ biển: không họ nào được viết theo trí nhớ.
