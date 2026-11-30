# Người gán nhãn thứ hai (inter-annotator agreement)

Mục đích: bài báo cần một con số cho thấy hai người độc lập gán nhãn giống nhau bao nhiêu (chỗ `[TODO: Inter-annotator agreement on a second pass]` ở cuối `docs/paper/verdict_ieee/main.tex`). Nhân là người đã duyệt phần lớn nhãn vàng, nên **Nhựt là người gán lần hai**.

**Quy tắc quan trọng nhất: đừng mở nhãn vàng của 30 mục này trước khi làm xong.** Không xem `annotations/<clip>.json` của các mục trong `sample.json`, không xem `RESULTS`, `checks_review.csv` hay `inventory_*` cho các mục đó. Nếu lỡ thấy một mục, ghi vào cột `note` là "đã thấy nhãn".

Thời gian: khoảng 45 đến 60 phút (30 mục, khoảng 1,5 đến 2 phút mỗi mục).

## Cách làm

1. Kéo bản mới: `git pull`.
2. Chạy công cụ (cần thư mục video `data/` và Python có OpenCV, giống các công cụ trước):

   ```
   py scripts/streetview_iaa_tool.py serve --annotator nhut --videos data --port 8776
   ```

3. Mở http://localhost:8776. Mỗi mục hiện ảnh phóng to quanh biển (khung của detector), ảnh toàn khung nhỏ và một khung xem thứ hai ở dưới để tìm điểm kết thúc.
4. Với mỗi mục, điền theo thứ tự:
   - **Mã biển:** bấm một nút mã. Không phải biển báo thì bấm "not a sign"; biển lạ thì "other sign". Gợi ý: P.131a nền xanh, viền đỏ, **một** vạch chéo đỏ. P.130 có **chữ X** đỏ.
   - **Áp cho đường xe mình chạy:** `yes` / `no` / `unsure`. Biển quay về đường ngang, đường song song, hoặc đường nhánh thì `no`.
   - **Frame đi ngang:** chỉ khi biển áp cho đường mình. Dùng mũi tên để tới frame xe ngang cột biển (chân cột chạm mép dưới ảnh hoặc chui xuống mui xe), rồi bấm **P**.
   - **Kết thúc vùng:** chỉ cho P.130, P.131a, P.127 khi biển áp. Dùng khung dưới (gõ tên clip kế nếu biển kết thúc ở clip sau, nút "Clip kế"), tới nút giao đầu tiên rồi bấm **E**, chọn loại kết thúc: `intersection`, `DP.135`, `designated stopping area`, `same-family sign` hoặc `still open`. Ngõ, hẻm, lối vào nhà và vạch qua đường giữa đoạn **không** kết thúc vùng (QCVN 41:2024, Điều 26.8 và 26.9). Biển cấm vào đường (P.102, P.106a, P.104 ...) không tạo vùng: chọn `no zone`.
5. **Enter** = lưu và sang mục kế; **U** = chưa chắc, sang mục kế. Kết quả lưu ngay vào `labels/streetview_v3/iaa/second_annotator_nhut.csv`. Tắt giữa chừng thì mở lại, tool nhảy tới mục chưa làm.

Phím nhanh: mũi tên trái/phải đổi 3 frame (giữ Shift: 15 frame), lên/xuống 1 frame, W/A/S/D dịch vùng phóng to, +/- phóng to, thu nhỏ. Bấm vào khung nào thì phím mũi tên chạy khung đó.

## Khi làm xong

1. Push file kết quả:

   ```
   git add labels/streetview_v3/iaa/second_annotator_nhut.csv
   git commit -m "IAA: second annotator pass (Nhut)"
   git push
   ```

2. Tính độ đồng thuận (sau khi đã push, được phép xem nhãn vàng):

   ```
   py scripts/iaa_compute.py --second labels/streetview_v3/iaa/second_annotator_nhut.csv
   ```

   Lệnh này in một bảng (mã biển, "áp cho đường mình" kèm Cohen's kappa, frame đi ngang trong 1 s, loại và thời điểm kết thúc trong 3 s, cùng khoảng tin cậy 95%) và ghi `labels/streetview_v3/iaa/iaa_results.md`. Dán các số đó vào mục Annotation của bài và xóa `[TODO]`.

## File trong thư mục này

| File | Nội dung |
| --- | --- |
| `sample.json` | 30 quy định chọn ngẫu nhiên có phân tầng (seed 2026): 12 P.131a, 6 P.130, 3 P.127, 6 P.102, 3 biển cấm khác. Chỉ có clip, frame đọc biển và box của detector, **không có nhãn**. Sinh bởi `scripts/iaa_sample.py`. |
| `second_annotator_<tên>.csv` | Kết quả của người gán thứ hai (do tool ghi). |
| `iaa_results.md` | Bảng kết quả (do `scripts/iaa_compute.py` ghi). |

Ghi chú về cách đo: thời điểm kết thúc tính trên trục liên tục `số clip * 4500 + frame` ở 25 khung hình mỗi giây (sai số tối đa 16 frame mỗi lần qua ranh giới clip, nhỏ hơn nhiều so với ngưỡng 3 s). Chỉ các mục mà cả hai người cùng nói "áp" mới được so frame đi ngang và điểm kết thúc.

## Giải quyết bất đồng (adjudication, Nhân)

Sau khi có `second_annotator_nhut.csv`, các mục hai người gán khác nhau được xem lại để sửa nhãn vàng khi người thứ hai đúng. Số IAA trong bài vẫn là số đo **trước** bước này.

```
py scripts/streetview_adjudicate_tool.py serve --annotator nhan --videos data --port 8777
```

Mở http://localhost:8777. Mỗi mục hiện ảnh biển, khung kết thúc theo nhãn vàng và theo người thứ hai, kèm bảng nhãn vàng và nhãn của người thứ hai. Bấm giá trị đúng cho từng trường (hoặc chọn giá trị khác), bấm E để lấy khung đang xem làm điểm kết thúc, Enter để lưu. Kết quả: `adjudication_nhan.csv` (cột `gold_changed` = yes là chỗ nhãn vàng phải sửa). Việc áp vào `annotations/` do người giữ file đó làm.
