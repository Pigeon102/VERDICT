# Thuật ngữ và ký hiệu

Tra cứu nhanh các khái niệm và mã dùng trong toàn bộ tài liệu VERDICT.

## Khái niệm chính

| Thuật ngữ | Nghĩa trong VERDICT |
| --- | --- |
| **Regulatory Zone** | Đoạn đường mà một quy định có hiệu lực, biểu diễn là khoảng [s_start, s_end] trên trục dọc đường, kèm làn áp dụng, điều kiện (giờ, loại xe) và lý do kết thúc |
| **Trục s (longitudinal coordinate)** | Khoảng cách dọc theo đường xe đi, tính bằng mét, tương đối so với đầu clip. Không phải GPS. Ước lượng từ video nên luôn đi kèm độ bất định σ |
| **Ego road state** | Trạng thái của xe ghi hình theo thời gian. Trong M1 chỉ gồm s_t và σ_t |
| **Sự kiện kết thúc** | Sự kiện làm một zone hết hiệu lực: nút giao, biển hết cấm (DP.13x), biển cùng họ đặt tiếp theo, biển R.420/R.421, hoặc video kết thúc (zone bị cắt dở) |
| **Zone mở (open / right-censored)** | Video hết trước khi gặp sự kiện kết thúc. Zone mở không đủ căn cứ để kết luận vi phạm sau điểm cắt |
| **Lõi chắc chắn / dải bất định** | Khi vị trí sự kiện kết thúc không chắc, zone gồm phần chắc chắn và một dải [s_a, s_b] không chắc. Hành vi rơi vào dải bất định thì abstain |
| **Nhóm biển (sign group)** | Một biển chính cùng các biển phụ đặt ngay dưới nó, gom theo luật hình học và track qua nhiều frame |
| **Scene Observation Graph** | Đồ thị bằng chứng từ video: node là biển, biển phụ, sự kiện; cạnh là `has_subsign`, `located_at(s)`, `visible_at(t)`, `before/after`. Mọi node có id để truy vết |
| **Ontology (QCVN 41:2024)** | Tri thức luật tĩnh, viết bằng YAML: danh mục biển, ngữ nghĩa quy phạm, biển phụ, phạm vi hiệu lực, sự kiện, ưu tiên. Biên dịch ra fact ASP, JSON schema và bảng ánh xạ lớp detector |
| **Subgraph QCVN** | Phần ontology liên quan tới các mã biển ứng viên của một nhóm biển, đưa vào MLLM thay vì cả bộ luật |
| **Gói bằng chứng (evidence packet)** | Đầu vào của MLLM cho một quy định ứng viên: crop ảnh + khối JSON có kiểu từ Scene Observation Graph + subgraph QCVN |
| **Regulatory IR** | Đầu ra của MLLM: JSON có cấu trúc gồm `semantic`, `scope`, `condition`, `start`, `termination` (loại + id sự kiện, bắt buộc), `evidence`, `confidence`. MLLM không sinh code ASP |
| **Ontology validator** | Bước kiểm IR trước khi vào ASP: kiểu dữ liệu, biển phụ hợp lệ, loại kết thúc có trong `ends_at`, id tồn tại trong gói. Không hợp lệ thì abstain |
| **ASP (Answer Set Programming)** | Lập trình logic dùng clingo. Tính zone, kiểm lựa chọn của MLLM, xử lý ngoại lệ/ưu tiên, sinh trace và abstain |
| **Defeasible reasoning** | Suy luận có quy định mặc định và ngoại lệ có thể ghi đè |
| **Abstain** | Hệ thống từ chối kết luận vì thiếu tiền đề bắt buộc hoặc bằng chứng mâu thuẫn, luôn kèm lý do |
| **Provenance / trace** | Chuỗi chỉ ra kết luận dựa trên bằng chứng nào (frame, crop, dòng OCR) và điều khoản luật nào |
| **E0 / E1 / E2 (cách đưa bằng chứng vào MLLM)** | E0: crop + text có cấu trúc, zero/few-shot (kiến trúc M1). E1: encoder từng loại + projector. E2: typed Q-Former. E1/E2 để M2 |

## Mã biển báo QCVN 41 hay gặp

Mã theo QCVN 41:2019; cần đối chiếu lại với QCVN 41:2024 khi xây ontology.

| Nhóm | Ví dụ | Ghi chú |
| --- | --- | --- |
| P — biển cấm | P.123a cấm rẽ trái, P.127 tốc độ tối đa | Hiệu lực tới nút giao tiếp giáp hoặc biển hết cấm (tuỳ họ biển, phải đối chiếu điều khoản) |
| DP — biển hết cấm | DP.133, DP.134 hết tốc độ tối đa, DP.135 hết mọi lệnh cấm | Là sự kiện kết thúc zone |
| R — biển hiệu lệnh | R.420 bắt đầu khu đông dân cư, R.421 hết khu đông dân cư | R.421 cũng là sự kiện kết thúc cho một số biển tốc độ |
| S — biển phụ | S.501 phạm vi tác dụng, S.502 khoảng cách, S.503 hướng tác dụng, S.504 làn, S.505a loại xe, S.507 hướng rẽ, S.508 thời gian, S.509 thuyết minh | Có chữ: S.501, S.502, S.508, S.509 (đọc bằng OCR). Hình vẽ: S.503, S.504, S.505a, S.507 (phân loại) |

## Mã dataset (D)

| Mã | Tên | Mô tả ngắn |
| --- | --- | --- |
| D1 | Biển chính | Ảnh có bbox biển chính: HF 82 lớp + VNTS, ánh xạ lớp về mã QCVN |
| D2 | Biển phụ | Bbox biển phụ, tự khai thác từ RoadBuddy + own dashcam + Mapillary |
| D3 | OCR biển phụ | ~300 crop biển phụ có chữ + nội dung chữ |
| D4 | Đèn giao thông | BDD100K bản gốc có nhãn màu đèn (P2) |
| D5 | Lane | CULane + ~200 frame own dashcam (P2) |
| D6 | Sự kiện kết thúc | ~300 frame sự kiện (nút giao kèm loại, biển hết cấm, R.420/R.421) trên own dashcam |
| D7 | Own dashcam | 3–5 giờ video RGB nhóm tự quay |
| D8 | Episode quy định | ~300 quy định: gói bằng chứng + đáp án đúng; dùng làm dev, few-shot, LoRA |
| D9 | Gold zone | ~120 quy định, test đóng băng, không bao giờ auto-label |

## Mã thí nghiệm

| Mã | Nội dung |
| --- | --- |
| E1 | (Đã xong) So sánh 4 detector biển báo trên HF 82 lớp: YOLO26-M, RF-DETR-M, RT-DETRv4-M, D-FINE-M |
| E2 | (Đã xong) Gộp biển báo + đèn giao thông vào một YOLO26-M |
| X1 | Detector biển chính (theo mã QCVN) và biển phụ |
| X2 | OCR biển phụ: VietOCR + grammar |
| X3 | Bước cốt lõi: gói bằng chứng → MLLM → Regulatory IR → validator → ASP; ablation I0–I4 + oracle |
| X4 | Ước lượng tọa độ s từ video |
| X5 | Phát hiện sự kiện kết thúc (nút giao) |
| X6 | Zone end-to-end + ablation A, C, G, E |

## Biến thể đầu vào của X3

| Mã | Đầu vào MLLM |
| --- | --- |
| I0 | Chuỗi frame thô |
| I1 | + crop biển chính và biển phụ |
| I2 | + OCR đã chuẩn hoá + lớp detector (ngang mức thông tin của MapDR) |
| I3 | + timeline trục s |
| I4 | + subgraph QCVN, đầu ra ràng buộc, validator + ASP (đầy đủ VERDICT) |
| I4-oracle | Như I4, nhưng gói dựng từ nhãn đúng |

## Ablation của X6

| Mã | So sánh |
| --- | --- |
| Z0 / Z1 | Baseline: zone = các frame thấy biển; zone = từ biển tới nút giao kế tiếp |
| A | Zone theo frame vs theo tọa độ s |
| C | MLLM tự ra zone/kết luận vs Regulatory IR + ASP |
| G | IR không qua validator + ASP vs có |
| E | Luôn quyết định vs có abstain |

## Mốc (M0–M4) trong kế hoạch 12 tuần

| Mốc | Tuần | Nội dung |
| --- | --- | --- |
| M0 | 2 | Khung chạy được: pipeline rỗng end-to-end, ontology v0.1 |
| M1 | 4 | Perception nền: X1 đạt mức E1, ontology v0.5 |
| M2 | 7 | Bước MLLM trên dev: bảng I0–I4 trên D8 |
| M3 | 9 | Đóng băng ontology v1.0 và D9 |
| M4 | 10 | Kết quả trên gold |

Lưu ý: "M1/M2" từng dùng cho **Milestone 1/2 của dự án** (xây zone / suy luận vi phạm). Từ 22/11/2026 hai phần làm chung, nên tài liệu mới gọi là "vùng hiệu lực" và "kết luận tuân thủ". Mốc trong kế hoạch 12 tuần luôn đi kèm chữ "mốc" hoặc số tuần để phân biệt.
