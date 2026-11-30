# VERDICT paper (IEEE conference format)

Bản nháp chính để nộp URA-Conf26 (8 trang tới hết Conclusion; tài liệu tham khảo không tính).

| File | Nội dung |
| --- | --- |
| `main.tex` | Bài báo. `\todo{}` (chữ đỏ) = chỗ nhóm cần quyết hoặc bổ sung |
| `refs.bib` | Tài liệu tham khảo. Mục ghi `% CHECK` cần kiểm lại nơi đăng trước khi nộp (trích dẫn sai = desk reject) |
| `figures/*.pdf` | Sinh bởi `python experiments/verdict/make_figures.py --lang en` (chép từ `experiments/verdict/figures/en/`) |
| `IEEEtran.cls` | Lớp IEEE từ `../IEEE_Conference_Template.zip` |

**Biên dịch:** Overleaf (tải cả thư mục lên), hoặc `pdflatex main && bibtex main && pdflatex main && pdflatex main`, hoặc `tectonic -X compile main.tex` (đã kiểm: 7 trang gồm tài liệu tham khảo, phần chính tới hết Conclusion khoảng 6 trang). `main.pdf` là bản build mới nhất.

**Nguồn số liệu:** mọi số lấy từ `experiments/verdict/RESULTS_TABLES.md`, `RESULTS.md` và các file `*.md` sinh tự động cạnh đó (bản 30/11). Khi nhãn đổi (việc của Nhân trong `NHAN_TODO.md`), chạy lại `make_tables.py` rồi cập nhật các bảng trong `main.tex`.

Các bản nháp cũ (`../verdict.tex`, `../verdict_vi.tex`, `../draft_vi.md`) giữ để tham khảo; không còn là bản chính.
