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

## 2. Cơ sở pháp lý cần mã hoá (phải đối chiếu văn bản gốc)

Theo các trang tổng hợp QCVN 41:2024 mà nhóm đã tra ([luatvietnam](https://luatvietnam.vn/giao-thong/quy-chuan-qcvn-412024-bgtvt-bao-hieu-duong-bo-376856-d3.html), [thuvienphapluat](https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/ho-tro-phap-luat/tu-van-phap-luat/79671/quy-chuan-bao-hieu-duong-bo-moi-nhat-qcvn-41-2024-bgtvt)):

- Biển cấm có hiệu lực từ vị trí đặt biển đến nơi đường giao nhau tiếp giáp, hoặc đến biển hết cấm (DP.133, DP.134, DP.135, DP.127d).
- Nếu biển đặt xa điểm bắt đầu cấm thì phải có biển phụ S.502 ghi khoảng cách.
- Một số biển tốc độ (P.127a) có hiệu lực tới biển R.421 "Hết khu đông dân cư".
- Hết biển thì quay về giới hạn mặc định theo loại đường. Đây là cấu trúc "mặc định + ngoại lệ" mà ASP xử lý tốt.

Các điểm trên lấy từ trang tổng hợp, không phải văn bản gốc. **Mọi mục ontology phải trích đúng điều khoản trong văn bản QCVN 41:2024** trước khi merge.

## 3. Cấu trúc 6 tầng

1. **Danh mục biển**: mã QCVN, nhóm (P/R/W/I/S/DP), tham số (tốc độ, tải trọng…), ánh xạ tới lớp detector.
2. **Ngữ nghĩa quy phạm**: cấm / bắt buộc / cho phép; hành vi bị điều chỉnh; đối tượng áp dụng.
3. **Biển phụ**: mỗi loại S.5xx sửa trường nào (độ dài zone, độ lệch điểm bắt đầu, loại xe, khung giờ, làn, hướng), kiểu giá trị, đi được với biển chính nào.
4. **Phạm vi hiệu lực**: luật bắt đầu, danh sách sự kiện kết thúc (`ends_at`) của từng họ biển, biển nào ghi đè biển nào.
5. **Từ vựng sự kiện**: nút giao, biển hết cấm, R.420/R.421, video kết thúc; mỗi sự kiện có trường `observable` (camera có quan sát được không).
6. **Ưu tiên và ngoại lệ**: biển phụ đè biển chính; quy định cụ thể đè quy định chung; biển mới đè biển cũ; thứ bậc người điều khiển giao thông > đèn > biển > vạch; giới hạn mặc định khi không có biển.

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
2. **Trích xuất**: LLM soạn nháp từng mục từ văn bản; Người A kiểm từng mục với điều khoản gốc và ghi trích dẫn; Người B kiểm chéo riêng phần luật bắt đầu/kết thúc.
3. **Viết rule ASP theo họ biển**, không theo từng mã.
4. **Test tình huống** như unit test, tối thiểu 40 test (ví dụ: biển cấm ở s=100, nút giao ở s=250 → zone [100, 250]).
5. **Kiểm tra tự động trong CI**: lớp detector nào cũng có ánh xạ; sự kiện nào cũng có `observable`; tổ hợp biển phụ hợp lệ.
6. **Gắn phiên bản**: v0.1 (tuần 2, class map), v0.5 (tuần 4, schema + ASP), **v1.0 (tuần 8) đóng băng** trước khi gán gold zone.

Chỗ dễ sai nhất là luật kết thúc zone của từng họ biển: không họ nào được viết theo trí nhớ.
