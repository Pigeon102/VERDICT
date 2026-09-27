# results/

Kết quả thí nghiệm M1 (X1–X6). Nội dung **không nằm trong git** (trừ file này); sao lưu ra ngoài bằng `scripts/sync_results.sh`. Kết quả E1, E2 trước M1 vẫn được commit ở `traffic-sign-dath-backup/results/`.

## Cấu trúc

```text
results/
├── <exp>/<run>/            # tạo bởi verdict.utils.rundir.start_run
│   ├── config.yaml         # config thực dùng (sau khi gộp override)
│   ├── commit.txt          # hash git, có hậu tố -dirty nếu code chưa commit
│   ├── metrics.json        # số liệu đưa vào báo cáo
│   └── ...                 # predictions.jsonl, plot, weights train/…
└── work/<clip_id>/         # thư mục làm việc của pipeline cho từng clip (cache theo stage, không sync)
```

`<exp>` là `x1_detector` … `x6_zone`; `<run>` là tên đặt bằng `--run-name` (ví dụ `i4_q3b`) hoặc thời điểm chạy.

## Quy tắc

- Số nào vào báo cáo cũng phải truy được về một thư mục run có `commit.txt` không `-dirty`.
- Ghi một dòng cho mỗi run quan trọng vào [docs/02_nhat_ky_thi_nghiem.md](../docs/02_nhat_ky_thi_nghiem.md).
- Không xoá run thất bại khi chưa ghi lý do vào nhật ký.
