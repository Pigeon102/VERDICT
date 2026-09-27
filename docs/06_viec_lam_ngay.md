# Việc làm được ngay (tuần 1–2)

Cập nhật 27/09/2026, một ngày trước tuần 1. Tài liệu này trả lời câu hỏi "với dữ liệu và code hiện có, mỗi người chạy được gì, bằng lệnh nào, xong thì ra file gì". Mọi lệnh chạy từ thư mục gốc repo. Kế hoạch đầy đủ 12 tuần ở [VERDICT_ke_hoach_M1.md](VERDICT_ke_hoach_M1.md) và [VERDICT_roadmap_nguoi_B.md](VERDICT_roadmap_nguoi_B.md).

## 1. Hiện có gì, thiếu gì

| Có sẵn | Ở đâu |
| --- | --- |
| Checkpoint detector E1 (YOLO26-M, 82 lớp, mAP50:95 0,865) | Release [`checkpoints-v1`](https://github.com/Pigeon102/VERDICT/releases/tag/checkpoints-v1), file `e1_yolo26m_best.pt` |
| Code pipeline M1 chạy được từ video/frame tới gói bằng chứng, rồi validator + ASP | `src/verdict/`, lệnh `verdict-run` |
| Ontology nháp 14 entry (9 mã trong scope + 4 biển phụ + P.123a), compiler, rule zone + 6 tình huống test | `ontology/`, `asp/` |
| Script tải dữ liệu, pre-label, smoke test MLLM, tự kiểm server | `scripts/`, `experiments/x3_mllm/` |
| Kết quả lọc RoadBuddy theo scope ontology: 377/731 video có ít nhất một biển trong scope | `scripts/scope_filter_roadbuddy.py`, [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md#lọc-roadbuddy-theo-scope-ontology-27092026) |

| Còn thiếu | Ảnh hưởng |
| --- | --- |
| Dataset công khai trên server mới (mất theo server cũ) | Phải tải lại trước khi chạy gì trên GPU (mục 3, bước B2) |
| Ánh xạ lớp detector → mã QCVN: **19/82** lớp; mọi entry còn `verified: false` | Lớp chưa ánh xạ vẫn ghi tên lớp detector trong gói bằng chứng; X1a chưa chạy được |
| Detector chưa có lớp biển phụ | Tạm dùng **ứng viên biển phụ** (vùng dưới biển chính) cho tới X1b |
| D2–D9 (nhãn tự gán), D7 (video tự quay) | X1b, X2, X4, X5, X3 đầy đủ, X6 chưa chạy được (mục 5) |

## 2. Người A: dataset + ontology

### A0. Cài môi trường trên laptop (15 phút, không cần GPU)

```bash
git clone https://github.com/Pigeon102/VERDICT.git && cd VERDICT
python -m venv .venv && source .venv/Scripts/activate     # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -q                                        # phải toàn pass (hoặc skip)
```

### A1. Ontology v0.1 (hạn cuối tuần 2) — việc chặn nhiều thứ nhất

Class map chặn X1a, `output_schema.json` chặn smoke test MLLM, `ends_at` chặn ASP.

1. Xem lớp nào chưa có mã QCVN:
   ```bash
   python scripts/ontology_class_coverage.py --todo        # hoặc: make coverage
   ```
   Kết quả in ra bảng và ghi `ontology/build/class_coverage.md`. Hiện 19/82 lớp đã có mã (9 mã trong scope: P.127, DP.134, P.125, DP.133, DP.135, P.101, P.102, P.130, P.131a, cùng P.123a); P.101 và DP.133 chưa có lớp detector tương ứng.
2. Với mỗi lớp detector, tạo hoặc sửa entry `ontology/entries/<mã>.yaml` (mẫu và giải thích field: [ontology/entries/README.md](../ontology/entries/README.md), thiết kế: [05_thiet_ke_ontology.md](05_thiet_ke_ontology.md)):
   - `detector_classes`: đúng tên lớp như trong bảng (phân biệt hoa thường).
   - `extent.ends_at`: zone kết thúc ở đâu theo QCVN 41:2024 (giao lộ, biển hết cấm nào, biển cùng họ).
   - `supplements_allowed`: biển phụ nào đi kèm được.
   - Sau khi đối chiếu văn bản: `source` = điều/mục trong QCVN, `verified: true`.
   - Ưu tiên nhóm biển cấm (P) và hết cấm (DP) trước, vì đó là các biển có zone. Biển cảnh báo (W) chỉ cần `kind`, `group`, `name`, `norm: informative`.
3. Build và kiểm:
   ```bash
   python -m verdict.ontology.compiler      # hoặc: make onto-build  → ontology/build/*
   python -m pytest -q tests/test_ontology.py
   ```
   Compiler báo lỗi rõ ràng nếu entry sai schema (sai enum, thiếu field, tên file khác mã, biển phụ không tồn tại).
4. Mỗi khi thêm một cách kết thúc zone mới, thêm một tình huống vào `asp/tests/cases/` (xem [asp/README.md](../asp/README.md)). Có clingo thì `python -m pytest -q tests/test_asp_zone.py`.
5. Xong: `git tag onto-v0.1 && git push --tags`, báo Người B.

**Xong khi:** mọi entry trong scope có `source` và `verified: true` (đối chiếu QCVN 41:2024 thật), ≥ 60/82 lớp có mã (lớp đèn giao thông và lớp không thuộc QCVN ghi rõ là không ánh xạ), mọi entry nhóm P/DP có `ends_at` và `verified: true`, `pytest` pass.

### A2. Bắt đầu quay D7 (own dashcam)

Kế hoạch đặt ở tuần 3, nhưng video càng sớm thì X1 (test ~200 frame), X4, X5, D6 càng mở sớm. Hướng dẫn quay: [03_du_lieu.md mục 4](03_du_lieu.md#4-hướng-dẫn-quay-own-dashcam-d7). Mỗi chuyến đặt vào `data/01_videos/d7_<ngày>_<tuyến>/video.mp4`; pipeline tự nhận video (không cần cắt frame).

### A3. Sửa pre-label biển phụ (khi Người B giao, bước B3)

Người B giao thư mục `results/prelabel/roadbuddy_v1/` dạng YOLO: `images/`, `labels/`, `classes.txt`, `summary.csv`.

- Import vào CVAT (Upload annotations → YOLO 1.1), Label Studio hoặc Roboflow (đều đọc được YOLO).
- Lớp `supplement_candidate` là vùng ngay dưới biển chính có dạng tấm sáng có chữ: sửa box cho khít, đổi sang mã thật (S.501, S.502, S.505a, S.508…), xoá nếu không phải biển phụ, và thêm biển phụ bị sót.
- Các lớp khác là biển chính detector E1 tìm được: chỉ sửa khi sai rõ.
- Xuất lại dạng YOLO vào `data/03_detection_seed/d2_supp/` kèm `manifest.json` (theo [data/manifest.template.json](../data/manifest.template.json)).
- RoadBuddy là CC-BY-NC: chỉ dùng train/dev, không phát hành lại.

### A4. Gán zone bằng Verdict Zone Annotator, rồi import vào pipeline

Tool [Verdict Zone Annotator](https://claude.ai/artifact/7YygN2vfL7Pwb4UVQ1QjKW) (mở video, đánh dấu t_start / t_end trên player, loại quy định, làn, phương tiện, polyline làn) là công cụ gán D8/D9. Luồng dữ liệu:

```text
video RoadBuddy / D7 ─► Annotator ─► verdict_dataset.json ─► scripts/import_annotations.py ─► data/05_silver_zone/annotations/<batch>/
                                     (nút "Export dataset.json")                              zones.jsonl, facts.lp, report.md, gold.jsonl
```

```bash
python scripts/import_annotations.py ~/Downloads/verdict_dataset*.json --name d8_batch01
python scripts/import_annotations.py ~/Downloads/verdict_dataset*.json --name d8_batch01 --x6-gold   # khi clip đã có ego_s.csv
```

- Dùng **Export dataset.json**, không dùng Export facts.lp: file `.lp` của tool có 5/6 loại dòng không hợp lệ với clingo (số thực `12.5`, thời gian `00:03.2`, tập `{ALL}`, `fps=30`). Importer sinh `facts.lp` hợp lệ (`gold_regulation/2`, `gold_zone_frames/3`, `gold_zone_open/2`, `gold_lane/2`, `gold_vehicle/2`, `gold_end_reason/2`).
- Zone lấy theo **frame** (`temporal.frame_start/frame_end`, fps nhập trong tool; RoadBuddy là 30). s tính bằng mét do người gán đoán chỉ giữ làm gợi ý; `--x6-gold` quy frame ra s bằng chính `ego_s.csv` của pipeline, để gold và dự đoán dùng cùng một bộ ước lượng s.
- `video_id` trong tool phải là tên file video (ví dụ `abc123.mp4`) hoặc clip id (`rbv_train_abc123`); importer tìm clip trong `data/01_videos/` qua `meta.json`.
- Loại quy định của tool (`no_parking`, `speed_limit`…) đổi sang mã QCVN qua [configs/annotation_type_map.yaml](../configs/annotation_type_map.yaml) (A giữ). Gõ thẳng mã vào ô Value (ví dụ `P.131a`) thì mã đó được ưu tiên.
- `report.md` liệt kê từng bản ghi và lỗi (`unmapped_type`, `clip_not_found`, `no_start`, `no_end`, `frame_order`, `end_reason_not_allowed`) hoặc cảnh báo (`missing_end_reason`, `meters_are_hint`). Sửa trong tool, export lại, import lại.

**Hai chỗ tool còn thiếu so với yêu cầu của D9** (người làm tool bổ sung; importer đã đọc sẵn các field này nếu có):

1. **Lý do kết thúc zone** (`end_reason`, chọn từ `ends_at` của mã biển: `intersection`, `DP.135`, `same_family_sign`…). [03_du_lieu.md](03_du_lieu.md) quy định gold D9 gán theo frame bắt đầu/kết thúc **và lý do kết thúc**; hiện importer chỉ cảnh báo `missing_end_reason`.
2. **Mã QCVN** thay cho danh sách loại cố định: danh sách `regType` nên sinh từ ontology (`ontology/build/class_map.csv` hoặc `main_codes`), để không phải ánh xạ tay.

## 3. Người B: server RTX 3090

Các bước dưới đây theo thứ tự; mỗi bước có lệnh, output và điều kiện xong.

### B1. Dựng server và tự kiểm (tuần 1, ~1 giờ)

```bash
git clone https://github.com/Pigeon102/VERDICT.git && cd VERDICT
# TORCH_INDEX: bản CUDA của torch hợp với driver (xem nvidia-smi), ví dụ cu124
TORCH_INDEX=https://download.pytorch.org/whl/cu124 bash scripts/setup_env.sh train   # env verdict-train (torch, ultralytics, vietocr, opencv, lap, clingo…)
bash scripts/setup_env.sh mllm           # conda env verdict-mllm (vllm); tách riêng vì vLLM ghim torch
conda activate verdict-train
gh auth login                            # để tải checkpoint từ Release
bash scripts/server_selftest.sh          # hoặc: make selftest
```

`server_selftest.sh` kiểm 7 mục và in bảng PASS/FAIL (`logs/selftest_summary.txt`): GPU, torch thấy CUDA và không vướng lỗi numpy 2.x, unit test, checkpoint E1, detector suy luận được, **train bị kill giữa chừng rồi resume được**, và sync kết quả (chạy khi đặt `REMOTE=...`). Sau đó:

```bash
pip freeze > configs/env/requirements-train.lock        # làm tương tự trong verdict-mllm, rồi commit
crontab -e   # 0 * * * * cd ~/VERDICT && REMOTE=gdrive:VERDICT scripts/sync_results.sh >> logs/sync.log 2>&1
```

Job dài luôn chạy qua `scripts/run_resumable.sh <tên> <lệnh…>` (tmux + log + tự chạy lại khi lỗi).

**Xong khi:** mọi dòng selftest là PASS (dòng 7 PASS sau khi đặt `REMOTE`), đã commit lock file.

### B2. Tải dữ liệu công khai (tuần 1, ~30 phút tuỳ mạng)

```bash
python scripts/download_public_data.py       # hoặc: make data → data/00_raw/{vn_bbox_star092304, roadbuddy_train, roadbuddy_test}
```

D1 (HF 82 lớp) được giải nén và có sẵn `data/00_raw/vn_bbox_star092304/data.yaml` cho ultralytics. Dataset gated thì đặt `HF_TOKEN`. VNTS (Roboflow) cần API key, chưa tự động.

RoadBuddy có hai nguồn; pipeline nhận cả hai, nhưng **nên dùng video gốc**:

| Nguồn | Nội dung | Lệnh | Thư mục clip |
| --- | --- | --- | --- |
| Video gốc (đã có trong nhóm, tải riêng; bố cục `<root>/train/videos/*.mp4`, `<root>/public_test/videos/*.mp4`) | 731 video 5–15 s, 30 fps: tracker nối được, biển phụ thấy ở nhiều frame | `make roadbuddy RB_VIDEOS=/path/to/roadbuddy` | `data/01_videos/rbv_{train,test}_<video>/video.mp4` |
| Bản HF (`make data`) | 7 frame mỗi clip, frame cách ~1,5 s | `make roadbuddy` | `data/01_videos/rb_{train,test}_<clip>/frames/` |

Chỉ lấy các video có biển trong scope (kết quả `scope_filter_roadbuddy.py`, 377/731 video):

```bash
python scripts/prepare_roadbuddy.py --videos-root /path/to/roadbuddy \
    --scope-manifest results/scope_filter_roadbuddy/scope_video_manifest.json
```

`meta.json` mỗi clip ghi nguồn và các mã trong scope đã thấy, không chép nội dung câu hỏi (RoadBuddy là CC-BY-NC-4.0). Bản HF có một số tên frame trong JSON không có thật trên HF; script gom theo file thật nên không bị ảnh hưởng.

### B3. Pre-label biển phụ trên RoadBuddy cho Người A (tuần 1–2, vài phút GPU)

```bash
make prelabel                            # mặc định mọi clip train: CLIPS="rb*_train_*" (cả rbv_ và rb_)
# = verdict-run --clips-dir data/01_videos --glob "rb*_train_*" --preset prelabel \
#     --experiment configs/experiments/smoke_roadbuddy.yaml --prelabel-dir results/prelabel/roadbuddy_v1
make prelabel CLIPS="rbv_train_*"        # chỉ video gốc
```

Config smoke đặt `imgsz: 1920` và `frame_stride: 3` (video 30 fps → 10 fps; thư mục frame thì không bỏ frame nào). Trên 3090, ước tính khoảng 1 giờ cho toàn bộ 377 video trong scope; chạy qua `scripts/run_resumable.sh prelabel make prelabel` để không mất tiến độ.

Mỗi clip chạy: detector E1 + ByteTrack + nối track → ứng viên biển phụ → chọn crop → ghép nhóm → xuất pre-label. File trung gian ở `results/work/<clip>/` (`tracks.jsonl`, `supp_candidates.jsonl`, `crops/`, `sign_groups.jsonl`); chạy lại thì stage nào không đổi được bỏ qua nhờ cache. Clip lỗi được ghi vào `results/work/failures.json`, các clip khác vẫn chạy.

Giao `results/prelabel/roadbuddy_v1/` cho Người A (nén lại hoặc sync qua drive). Xem nhanh chất lượng: `summary.csv` có mọi box kèm lớp và conf.

**Xong khi:** Người A mở được bộ pre-label trong tool gán nhãn.

### B4. Smoke test MLLM để chọn model (tuần 2, ~3 giờ GPU)

```bash
conda activate verdict-train && make packets     # gói bằng chứng I2/I4 cho mọi clip RoadBuddy
conda activate verdict-mllm
bash scripts/mllm_smoke.sh Qwen/Qwen2.5-VL-3B-Instruct Qwen/Qwen2.5-VL-7B-Instruct OpenGVLab/InternVL3-8B
```

Script lần lượt `vllm serve` từng model, chạy `experiments/x3_mllm/smoke.py` trên tối đa 30 gói mỗi biến thể, tắt server, rồi gộp kết quả vào `results/x3_mllm/smoke_comparison.md`. Mỗi model có `results/x3_mllm/smoke_<model>/report.md`: ảnh crop cạnh câu trả lời của model, để xem bằng mắt model có đọc đúng biển và biển phụ không.

- Thử server trước khi có gói: `SYNTHETIC=1 bash scripts/mllm_smoke.sh Qwen/Qwen2.5-VL-3B-Instruct` (3 cảnh dựng sẵn, không ảnh).
- Model cần code riêng (InternVL): `EXTRA_ARGS="--trust-remote-code"`.
- Kiểm bản mới hơn lúc chạy (ví dụ họ Qwen3-VL) và thêm vào danh sách nếu vừa 24GB.
- Tiêu chí chọn (roadmap Người B): tỉ lệ JSON hợp lệ và qua validator, đọc đúng biển/biển phụ (xem `report.md`), latency, bộ nhớ weight. Chọn một model chính và một dự phòng, ghi vào `configs/pipeline.yaml → mllm.model` và [02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md).

**Xong khi:** có `smoke_comparison.md` cho ≥ 2 model và đã chọn model.

### B5. Việc nối tiếp khi có ontology v0.1 (cuối tuần 2 → tuần 3)

- Chạy lại gói với ontology mới: `verdict-run --clips-dir data/01_videos --glob "rb_*" --preset packets --experiment configs/experiments/smoke_roadbuddy.yaml --force`, để gói mang mã QCVN thay vì tên lớp detector.
- X1a: `python experiments/x1_detector/run.py --variant x1a_main` sau khi A dựng `data/03_detection_seed/d1_main/` (D1 đổi nhãn theo mã QCVN).
- Kiểm `imgsz` cho D7: nếu video 1080p trở lên, thử 1280/1920 như với RoadBuddy (mục 4).

## 4. Đã kiểm trên laptop (27/09/2026)

Toàn bộ chuỗi đã được chạy thật trên CPU với checkpoint E1: 4 clip RoadBuddy bản HF (16 frame) và một video 30 fps dựng từ các frame đó (kiểm chế độ video, `frame_stride`, lọc theo scope manifest), cộng 74 unit test pass (môi trường có OpenCV + clingo; laptop không có hai thư viện này thì 66 pass, 2 skip). Những điều rút ra, đã đưa vào code và config:

| Phát hiện | Xử lý |
| --- | --- |
| Frame RoadBuddy là 2592×1944; ở `imgsz 640` detector chỉ ra 3 box trên 16 frame, ở 1920 ra 11 box (conf 0,25) | `configs/experiments/smoke_roadbuddy.yaml` đặt `imgsz: 1920`. Cùng bài học với đèn giao thông ở E2 |
| Frame bản HF cách nhau ~1,5 s nên ByteTrack tách cùng một biển thành nhiều track | Thêm `relink` sau tracker: nối track cùng lớp ở frame kề nhau và gần nhau. Với video 30 fps, ByteTrack tự nối được (track dài 5 frame ở stride 3) |
| Ban đêm biển phụ chỉ màu xám nên ngưỡng sáng cố định bỏ sót | Ngưỡng sáng tương đối theo vùng; bắt được 2 biển phụ thật dưới "No Trucks" và "No Parking" trong một cảnh đêm |
| Biển còn thấy tới frame cuối thì `video_end` trùng vị trí biển và bị loại khỏi timeline | `video_end` luôn nằm sau biển, nên MLLM luôn có lựa chọn "zone mở" |

Giới hạn hiện tại, cần nhớ khi đọc kết quả smoke:

- Ứng viên biển phụ là heuristic (vùng dưới biển chính), không phải detector: còn sót và có thể nhầm. Dùng cho pre-label và smoke test, không dùng để báo cáo số.
- s trên RoadBuddy chỉ là giá trị giữ chỗ (hằng tốc 8 m/s); clip 5–15 giây hiếm khi chứa trọn một zone, nên timeline thường chỉ có biển kết thúc (nếu thấy) và `video_end`.
- Chưa có model giao lộ (X5), nên timeline chưa có sự kiện `intersection`.
- Lớp "Green Light" của detector cũng tạo gói; bỏ qua khi đọc report cho tới khi ontology đánh dấu lớp không ánh xạ.

## 5. Chưa chạy được và đang chờ gì

| Thí nghiệm | Chờ | Dự kiến |
| --- | --- | --- |
| X1a fine-tune detector theo mã QCVN | Ontology v0.1 + D1 đổi nhãn (A) | Tuần 3 |
| X1b thêm lớp biển phụ | D2 (A sửa từ pre-label B3) | Tuần 5 |
| X2 OCR biển phụ | D3 ~300 crop có phiên âm (A); VietOCR đã nối vào stage `ocr` (`--with ocr`) | Tuần 5 |
| X4 toạ độ s | D7 + khoảng cách mốc đo trên bản đồ; phương pháp `vo_depth` chưa viết | Tuần 4–5 |
| X5 giao lộ | D6 (A); phần trích đặc trưng frame chưa viết | Tuần 5–7 |
| X3 đầy đủ I0–I4 + oracle | D8 episode (A) | Tuần 7 |
| X6 zone trên gold | D9 đóng băng (A), gán bằng Annotator + `import_annotations.py`; `experiments/x6_zone/run.py` còn phải ghép dự đoán với gold theo clip + mã biển + frame (hiện ghép theo id) | Tuần 9–10 |

## 6. Xử lý sự cố

| Triệu chứng | Cách xử lý |
| --- | --- |
| `weights not found: checkpoints/e1_yolo26m_best.pt` | `gh release download checkpoints-v1 -R Pigeon102/VERDICT -D checkpoints -p e1_yolo26m_best.pt` |
| `Numpy is not available` khi gọi torch | numpy không khớp bản build của torch: `pip install "numpy<2"` (xem [02_nhat_ky_thi_nghiem.md, bài học hạ tầng](02_nhat_ky_thi_nghiem.md#bài-học-hạ-tầng)) |
| `missing inputs [...]` từ `verdict-run` | Chạy các stage trước (dùng `--preset`), hoặc xoá `results/work/<clip>/.stages/` rồi chạy lại với `--force` |
| `ego_s method 'vo_depth' not implemented` | Đang chạy không có config smoke: thêm `--experiment configs/experiments/smoke_roadbuddy.yaml` |
| vLLM không nhận `--limit-mm-per-prompt {"image":8}` | Bản vLLM cũ: `MM_ARG="--limit-mm-per-prompt image=8" bash scripts/mllm_smoke.sh …` |
| vLLM báo lỗi `response_format` / structured output | `SCHEMA_MODE=guided_json` (vLLM cũ) hoặc `SCHEMA_MODE=none` để thử không ràng buộc |
| vLLM hết VRAM | Giảm `MAX_LEN=4096`, `GPU_UTIL=0.85`, hoặc thử model 3B trước |
| `server ... did not start` | Xem `logs/vllm_<model>.log` (thường là tải model chậm, thiếu `--trust-remote-code`, hoặc hết VRAM) |
| `test_codegraph` fail sau khi sửa code | `python scripts/gen_codegraph.py` rồi commit `docs/codegraph.*` |
| Windows không tạo được symlink khi chuẩn bị RoadBuddy | Script tự copy; hoặc dùng `--copy` |
| `no videos in .../train/videos` | `--videos-root` phải trỏ vào thư mục chứa `train/` và `public_test/` (cùng thư mục đưa cho `scope_filter_roadbuddy.py --data-root`) |

## 7. Tóm tắt lệnh

| Việc | Lệnh | Ai |
| --- | --- | --- |
| Test + kiểm codegraph | `make check` (hoặc `python -m pytest -q`) | Cả hai |
| Lớp detector chưa có mã | `make coverage` | A |
| Build ontology | `make onto-build` | A |
| Import nhãn zone từ Annotator | `python scripts/import_annotations.py <export.json…> --name <batch>` | A |
| Tự kiểm server | `make selftest` | B |
| Tải dữ liệu | `make data && make roadbuddy RB_VIDEOS=/path/to/roadbuddy` | B |
| Pre-label cho A | `make prelabel` | B |
| Gói bằng chứng | `make packets` | B |
| Smoke test MLLM | `bash scripts/mllm_smoke.sh <model…>` | B |
| Xem trước sẽ chạy gì | `verdict-run --clip <clip> --preset full --dry-run` | B |

Máy không có `make` (Windows): mở `Makefile`, chạy lệnh ngay dưới tên target.
