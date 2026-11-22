# Tài liệu dự án VERDICT

Thư mục này chứa toàn bộ tài liệu của VERDICT (Đồ án Tổng hợp HK261, Nhóm 6): dự án làm gì, đã làm được gì, kiến trúc, dữ liệu, kế hoạch và cách dùng repo. Cập nhật lần cuối 22/11/2026. Từ ngày này, vùng hiệu lực và kết luận tuân thủ làm chung một hệ thống, không chia M1 / M2.

## Đọc theo thứ tự nào

**Đọc trước tiên: [final/README.md](final/README.md)**, bộ tài liệu tổng hợp chính thức (23/11/2026): proposal, luồng hệ thống, khung lý thuyết, perception, latent hub, kiểm chứng, ablation, dữ liệu cần, kế hoạch, outline paper.

**Người A đọc trước:** [08_ghi_chu_cho_nguoi_A.md](08_ghi_chu_cho_nguoi_A.md) — những gì đã đổi trong ontology từ commit `fcc0437` và việc cần làm tiếp.

**Muốn bắt tay vào làm ngay**: đọc [06_viec_lam_ngay.md](06_viec_lam_ngay.md) (việc làm được với dữ liệu hiện có, lệnh chạy, output). **Người mới vào dự án** đọc theo thứ tự 1 → 4. **Người A** (dataset + ontology) đọc thêm 5, 6, 8. **Người B** (pipeline + model) đọc thêm 6, 7, 9, 10.

| # | File | Nội dung |
| --- | --- | --- |
| 0 | [final/01_proposal.md](final/01_proposal.md) · [final/05_ke_hoach.md](final/05_ke_hoach.md) | Proposal hiện hành và kế hoạch chung: vùng hiệu lực + kết luận tuân thủ |
| 1 | [00_tong_quan_du_an.md](00_tong_quan_du_an.md) | Dự án làm gì, vì sao khó, hướng tiếp cận, phạm vi, thành viên, trạng thái |
| 2 | [01_thuat_ngu.md](01_thuat_ngu.md) | Thuật ngữ và mọi mã viết tắt: Regulatory Zone, IR, D1–D9, X1–X6, I0–I4, mã biển QCVN |
| 3 | [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md) | Dòng thời gian quyết định; kết quả E1, E2; checkpoint; bài học hạ tầng |
| 4 | [VERDICT_architecture_M1.md](VERDICT_architecture_M1.md) | Kiến trúc chốt 26/09 cho phần vùng hiệu lực (lịch sử; pipeline hiện tại ở final/01_proposal.md mục 6) |
| 5 | [05_thiet_ke_ontology.md](05_thiet_ke_ontology.md) | Thiết kế ontology QCVN 41:2024: 6 tầng, YAML, biên dịch, rule ASP, quy trình |
| 6 | [VERDICT_ke_hoach_M1.md](VERDICT_ke_hoach_M1.md) · [HTML](VERDICT_ke_hoach_M1.html) | Kế hoạch 12 tuần bản tháng 9 (lịch sử; thay bằng VERDICT_ke_hoach.md) |
| 7 | [VERDICT_roadmap_nguoi_B.md](VERDICT_roadmap_nguoi_B.md) · [HTML](VERDICT_roadmap_nguoi_B.html) | Roadmap Người B bản tháng 9 (lịch sử; thay bằng VERDICT_ke_hoach.md) |
| 8 | [03_du_lieu.md](03_du_lieu.md) | Nguồn dữ liệu công khai, license, dữ liệu tự tạo, quy tắc, hướng dẫn quay own dashcam |
| 9 | [04_huong_dan_repo.md](04_huong_dan_repo.md) | Cấu trúc repo, script có sẵn, tải checkpoint, môi trường, quy ước |
| 10 | [CODEGRAPH.md](CODEGRAPH.md) · [generated](codegraph.generated.md) | Bản đồ code: kiến trúc → module, các tầng, sửa việc X ở đâu, chỗ A/B chạm nhau; đồ thị import + luồng dữ liệu sinh tự động |
| 11 | [06_viec_lam_ngay.md](06_viec_lam_ngay.md) | Việc làm được ngay (tuần 1–2) cho từng người: lệnh, output, điều kiện xong, kết quả chạy thử 27/09, xử lý sự cố |
| 12 | [ontology_report.md](ontology_report.md) | Báo cáo ontology sinh tự động: điều khoản QCVN đã mã hoá, phạm vi hiệu lực, ma trận kết thúc, biển phụ, bảng khả năng kiểm chứng, phủ lớp detector, test ASP, câu hỏi mở |
| 13 | [07_quyet_dinh_ontology.md](07_quyet_dinh_ontology.md) | 5 quyết định ontology đã tự kiểm bằng văn bản QCVN và ảnh dataset (P.103b/c, P.127a, same_family_sign, No bus, R.420/R.421), kèm bằng chứng, chờ review |
| 14 | [08_ghi_chu_cho_nguoi_A.md](08_ghi_chu_cho_nguoi_A.md) | Ghi chú bàn giao cho Người A: schema v0.2, thay đổi trên từng mục ontology cũ, 23 mục mới, ảnh hưởng tới lọc RoadBuddy và tool gán nhãn, việc tiếp theo |

Mỗi thư mục code (`configs/`, `ontology/`, `asp/`, `src/verdict/*/`, `experiments/*/`, `scripts/`, `data/`, `results/`, `tests/`) có `README.md` riêng mô tả nội dung, input/output và người phụ trách.

Tài liệu ở thư mục gốc repo: [proposal.md](../proposal.md) (proposal đầy đủ), [proposal dath.md](../proposal%20dath.md) (kế hoạch dữ liệu ban đầu), [literature_review.md](../literature_review.md) (related work), [experiment_roadmap_1.md](../experiment_roadmap_1.md), [lane_and_traffic_light.md](../lane_and_traffic_light.md), `architecture` (bản nháp kiến trúc đầy đủ, gồm phần M2).

## Bản online

| Tài liệu | Link |
| --- | --- |
| Kế hoạch M1 (doc, sửa và comment được) | https://claude.ai/code/artifact/7361a241-7dff-4180-bfb4-5b7dc40a3fb5 |
| Roadmap Người B (doc) | https://claude.ai/code/artifact/80c6f9db-4f0d-49d4-b6b1-f1e22f1ca40d |
| Roadmap Người B (trang HTML) | https://claude.ai/artifact/2D3nJ1PFJ1unpG2FCyGtna |
| Báo cáo E1 | https://claude.ai/code/artifact/61e431c7-b29b-4802-8110-19f6f9544160 |
| Tool gán nhãn (RoadBuddy, contact sheet) | https://claude.ai/code/artifact/1c3f4a29-ff27-4059-8933-759eed186b7c |
| Verdict Zone Annotator (video player, zone/temporal/lane) | https://claude.ai/artifact/7YygN2vfL7Pwb4UVQ1QjKW |
| VERDICT Zone Labeler (sinh từ ontology; bản gốc: `tools/annotator/`) | https://claude.ai/artifact/8BsRvErbSG6QrnpU5tYB2B |

Các link trên đang ở chế độ private; muốn thành viên khác mở được thì chủ sở hữu phải share từ menu Share.

## Khi tài liệu mâu thuẫn nhau

Thứ tự ưu tiên: **docs/final (23/11)** > đặc tả `design/M1_dac_ta.md` > kiến trúc chốt 26/09 > kế hoạch M1 và roadmap Người B (tháng 9) > `proposal.md` và các file khác ở thư mục gốc. Các file tháng 9 còn chia M1 / M2 thành hai giai đoạn; cách chia đó không còn dùng.

## Câu hỏi còn mở

- [x] Văn bản gốc QCVN 41:2024: đã tải từ Cổng văn bản Chính phủ ([refs/](refs/README.md)).
- [ ] Hạn nộp thật của môn (kế hoạch đang giả định tuần 12 kết thúc khoảng 21/12/2026).
- [ ] Giảng viên hướng dẫn và yêu cầu định dạng báo cáo cuối kỳ.
- [ ] Xác nhận phân vai: Nhân là Người A, Nhựt là Người B (suy ra từ slide 13/09).
- [ ] Ngưỡng đồng thuận gán gold zone và mức risk mục tiêu cho abstain (đề xuất trong kế hoạch, chưa chốt).
- [ ] Có được phát hành dataset nhóm tự quay (D7, D9) công khai sau khi xong không.
