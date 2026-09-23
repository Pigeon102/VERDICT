# E1 — Detector Bake-off (RF-DETR-M vs RT-DETRv4-M vs D-FINE-M vs YOLO26-M)

## Dataset
- Source: `star092304/Traffic-sign-detection-VietNam` (HuggingFace), CC-BY-4.0.
- 82 classes, 8125 train / 1016 val / 1016 test images (640x640), ~15.6-18.3k box instances.
- YOLO-format original at `data/vn_bbox_star092304/dataset/`.
- Converted to COCO format at `data/vn_bbox_star092304/coco/instances_{train,val,test}.json`
  via `scripts/yolo_to_coco.py` (used by D-FINE / RT-DETRv4).
- Roboflow-style layout (symlinked images + `_annotations.coco.json`) at
  `data/vn_bbox_star092304/rfdetr_coco/{train,valid,test}/` (used by RF-DETR).

## Shared training budget
100 epochs per model, early stopping on val mAP50:95 (patience=15 for
YOLO26-M -- launched before the patience was tightened, left as-is since it
had already run for hours and never came close to triggering it anyway;
patience=7 for RF-DETR-M/D-FINE-M/RT-DETRv4-M). D-FINE/RT-DETRv4 don't
support early stopping natively (always run the full configured epoch
schedule) so it's implemented externally, see `scripts/early_stop_watcher.py`
below.

## Per-model config & environment notes

### YOLO26-M — DONE
- Config: `configs/vn_bbox_data.yaml`
- Command: `yolo detect train model=detectors/yolo26m.pt data=configs/vn_bbox_data.yaml epochs=100 patience=15 imgsz=640 batch=16 device=0`
- Ran the full 100 epochs (never triggered the 15-epoch patience — val mAP
  was still inching up at the very end, essentially plateaued not degrading).
- Final val-set numbers (epoch 100, from `results.csv`): precision=0.977,
  recall=0.971, mAP50=0.985, mAP50-95=0.862. (Test-split metrics.json to be
  computed once all 4 models are done, for a fair side-by-side.)
- Output: `results/E1_detector_bakeoff/yolo26m/` (symlink -> ultralytics'
  actual save path `runs/detect/results/E1_detector_bakeoff/yolo26m/`; a
  relative `project=` path gets resolved under ultralytics' configured
  `runs_dir` instead of the CWD, so it landed one level off from the other
  3 models' output dirs — symlinked back for consistency, not moved, so
  ultralytics' own bookkeeping/resume paths still work.)
- Log: `logs/E1_yolo26m_train.log`

### RF-DETR-M — retrying (see bugs below)
- Package: `rfdetr` (pip), class `RFDETRMedium`.
- Training script: `scripts/train_rfdetr.py` (epochs=100, batch_size=16,
  grad_accum_steps=1, early_stopping=True, patience=7; auto-falls back to
  batch_size=8/grad_accum=2 if that OOMs).
- Output: `results/E1_detector_bakeoff/rfdetr_m/`
- Log: `logs/E1_rfdetr_m_train.log`
- Runs via a dedicated `rfdetr_retry` tmux window that waits for D-FINE-M/
  RT-DETRv4-M to clear the GPU first (queued in after them, not before —
  see bug #4 below for why).

### D-FINE-M — stopped manually at epoch 4 (interim result, not converged)
- Repo: `detectors/D-FINE` (github.com/Peterande/D-FINE, ICLR 2025).
- Custom dataset config: `detectors/D-FINE/configs/dataset/vn_traffic_detection.yml`
- Custom model config: `detectors/D-FINE/configs/dfine/dfine_hgnetv2_m_vntraffic.yml`
  (epochs 132->100, policy/stop_epoch 120->90, scaled proportionally from the
  official `dfine_hgnetv2_m_coco.yml`).
- Command: `python train.py -c configs/dfine/dfine_hgnetv2_m_vntraffic.yml --use-amp --seed=0 -d cuda:0 -u train_dataloader.total_batch_size=8`
  (run through `scripts/patched_run.py`, see Environment notes below; batch
  overridden to 8, see bug #3).
- **Why stopped early**: at batch=8 (the only stable batch size on this MIG
  slice, see bug #3), one epoch is ~1015 sequential steps -- the official
  recipe's batch=32 assumed 4 GPUs in parallel (8/GPU), so a single GPU here
  does 4x the sequential steps that wall-clock timing in the paper assumed.
  ~20-24 min/epoch, vs. YOLO26-M's ~1.8 min/epoch. mAP50:95 was still
  climbing fast (not yet plateaued enough for patience=7 to trigger) when
  manually stopped after epoch 4 to prioritize RT-DETRv4-M/RF-DETR-M given
  time constraints.
- **Interim numbers (epoch 4, val, not fully converged)**: mAP50:95=0.738,
  mAP50=0.906 -- already competitive despite being cut short; best checkpoint
  saved at `best_stg1.pth`. Treat as a lower bound in the bake-off table, not
  a final number; can be resumed later (`-r .../dfine_m/last.pth`) if more
  time becomes available.
- Output: `results/E1_detector_bakeoff/dfine_m/`
- Log: `logs/E1_dfine_m_train.log`

### RT-DETRv4-M — training (started after D-FINE-M was stopped early)
- Repo: `detectors/RT-DETRv4` (github.com/RT-DETRs/RT-DETRv4, ECCV 2026).
- Custom dataset config: `detectors/RT-DETRv4/configs/dataset/vn_traffic_detection.yml`
- Custom base config: `detectors/RT-DETRv4/configs/dfine/dfine_hgnetv2_m_vntraffic.yml`
- Custom top config: `detectors/RT-DETRv4/configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml`
  (epoches 102->100, flat_epoch 49->48, policy epoch [4,49,90]->[4,48,88],
  stop_epoch 90->88, scaled proportionally from the official
  `rtv4_hgnetv2_m_coco.yml`).
- Command: `python train.py -c configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml --use-amp --seed=0 -d cuda:0 -u train_dataloader.total_batch_size=8`
- Output: `results/E1_detector_bakeoff/rtdetrv4_m/`
- Log: `logs/E1_rtdetrv4_m_train.log`

#### Teacher model substitution (important for reporting)
RT-DETRv4 distills from a DINOv3 ViT-B/16 vision foundation model. The
official recipe loads a raw `.pth` checkpoint via `torch.hub` from a local
`facebookresearch/dinov3` checkout, requiring the weights to be downloaded
manually from ai.meta.com after accepting Meta's DINOv3 license (not
scriptable). Instead, this run uses the officially-mirrored
`facebook/dinov3-vitb16-pretrain-lvd1689m` checkpoint via HuggingFace
`transformers` (same weights, same architecture, `DINOv3ViTModel` class),
through a new adapter class `DINOv3HFTeacherModel` added to
`engine/rtv4/dinov3_teacher.py`, dispatched via a patch to
`engine/core/yaml_config.py`. Functionally equivalent (same pretrained
weights/architecture, patch tokens extracted the same way after stripping
the [CLS] + 4 register tokens), but note this in the report as a
substituted-but-equivalent teacher-loading path, not the literal codepath
from the paper's reference implementation.

### Bugs found & fixed while getting all 4 models to actually train

**In the RT-DETRv4 repo itself** (pre-existing, unrelated to our dataset;
needed for *any* single-process/non-`torchrun` run):
1. `engine/backbone/hgnetv2.py` — `torch.distributed.get_rank()` /
   `.barrier()` called unconditionally even when the process group was never
   initialized (crashes outside `torchrun`). Guarded with
   `is_available() and is_initialized()` checks.
2. `engine/core/yaml_config.py` — `teacher_model` dispatch hard-coded to
   only accept `type: DINOv3TeacherModel` / `DINOv2TeacherModel`. Added a
   third branch for `DINOv3HFTeacherModel`.
3. `engine/rtv4/hybrid_encoder.py` — in eval mode, a positional-embedding
   buffer (`pos_embed{i}`) could be stale/CPU while the model runs on GPU,
   causing a device-mismatch crash during validation. Made the eval-mode
   branch recompute the (deterministic) sin/cos embedding on the correct
   device when the buffer is missing/mismatched, instead of only trusting
   the cached buffer.

**In our own setup** (found while diagnosing crashes across all 3 non-YOLO
models):
4. **Category-id off-by-one in `scripts/yolo_to_coco.py` (the important
   one).** Originally emitted 1-indexed COCO category ids (1..82), the usual
   COCO convention. But D-FINE/RT-DETRv4 run with `remap_mscoco_category:
   False`, meaning their `CocoDetection` loader uses `category_id` verbatim
   as the training label — and their classification heads are sized to
   exactly `num_classes=82` (valid labels 0..81) via `__share__`. Label=82
   (our top category) was one past the end -> CUDA "index out of bounds" on
   `matcher.py`'s `out_prob[:, tgt_ids]`, surfacing (after async CUDA
   corrupts the context) as a misleading assert somewhere else entirely a
   few lines later. Fixed by making category ids 0-indexed (identity
   mapping from the YOLO class id); regenerated all 3 COCO json files *and*
   RF-DETR's copies under `rfdetr_coco/`.
5. **D-FINE-M/RT-DETRv4-M's official `total_batch_size: 32` is a
   *distributed* total** (their own comment: "4 * 8", i.e. 4 GPUs x 8/GPU),
   not a single-GPU batch. Running the full 32 as one real batch on this
   MIG slice reliably crashed with `RuntimeError: NVML_SUCCESS == r INTERNAL
   ASSERT FAILED ... CUDACachingAllocator.cpp:838` on the very first batch —
   this MIG partition can't gracefully report OOM via NVML (matches
   `nvidia-smi` itself returning "Insufficient Permissions" for memory
   queries on this instance earlier), so real memory exhaustion surfaces as
   an internal assert instead of a clean CUDA OOM error. Tried 32/16 (both
   crashed) and 8 (stable, matches the recipe's actual intended per-GPU
   size) — settled on `-u train_dataloader.total_batch_size=8` for both.
6. **RF-DETR + torch 2.4**: `rfdetr`'s checkpoint loader uses
   `torch.serialization.safe_globals(...)` as a context manager, added in a
   later torch release than this container's `2.4.0a0` build (only has
   `add_safe_globals`). Shimmed in `scripts/patched_run.py`. Then, separately,
   torch 2.4's default `weights_only=True` rejects rfdetr's own official
   pretrain checkpoint (contains a couple of plain Python objects) — fixed
   by passing `trust_checkpoint=True` in `scripts/train_rfdetr.py` (this is
   the library's own official, MD5-verified release checkpoint, not a
   third-party file, so trusting it is appropriate here).

## Environment notes (why `scripts/patched_run.py` exists)
The container ships a PyTorch build patched by NVIDIA
(`2.4.0a0+3bcc3cddb5.nv24.07`). Because of the `a0` pre-release suffix,
`packaging.version.parse` treats it as *older* than `2.4.0`, so libraries
that gate on `torch>=2.4.0` (`transformers`, `rfdetr`) silently disable
themselves. `scripts/patched_run.py` normalizes the reported torch version
(both the live attribute and what `importlib.metadata.version('torch')`
returns) before running the target script — used for every RF-DETR /
D-FINE / RT-DETRv4 invocation. Venv created with `--system-site-packages`
to keep the NVIDIA-built torch/torchvision instead of pip installing a
generic (driver-incompatible) build; `configs/torch_constraints.txt` pins
torch/torchvision/transformers/tokenizers/numpy so later `pip install`s
don't silently upgrade them again.

## Required metrics (per roadmap, all logged per model)
mAP50, mAP50:95, Precision, Recall, F1, Latency, FPS, Recall_small-sign —
computed post-training from each model's best checkpoint on the held-out
test split (not val), stored as `results/E1_detector_bakeoff/<model>/metrics.json`.

### How they're computed (same method for all 4 models, for a fair bake-off)
- `scripts/compute_metrics.py` -- model-agnostic. Takes the GT test COCO
  json + a predictions json (`[{image_id, category_id, bbox, score}, ...]`)
  and returns:
  - mAP50/mAP50:95/Recall_small_sign via standard pycocotools COCOeval
    (`Recall_small_sign` = AR @ IoU=0.50:0.95, area=small, maxDets=100 --
    the "small object" bucket IS our small-sign case).
  - Precision/Recall/F1 via a single-pass PR curve: sort all detections by
    score, greedily match each to the best unmatched same-image/same-class
    GT box at IoU>=0.5, and report P/R/F1 at whichever confidence threshold
    maximizes F1. Chosen deliberately over each repo's own internal metric
    (e.g. D-FINE's `Validator` uses a fixed conf=0.5 threshold) so all 4
    models are scored the same way instead of each one's own convention.
- **YOLO26-M**: `scripts/export_preds_yolo.py` runs `ultralytics` inference
  over the test split image-by-image (single-image batches, first 3 calls
  excluded as GPU warm-up) for both predictions and Latency/FPS -- already
  run, see Results below.
- **D-FINE-M / RT-DETRv4-M**: `scripts/eval_dfine_family.sh <repo_dir>
  <config> <checkpoint> <output_dir> <model_name> <pkg: src|engine>` --
  patched `det_engine.py`'s `evaluate()` (env var `DUMP_PREDS_JSON`) to also
  dump raw predictions in the same format, runs `train.py --test-only`
  against the TEST split (their default val_dataloader points at val/, so
  this overrides `val_dataloader.dataset.{img_folder,ann_file}` to test),
  then `scripts/measure_latency_dfine_family.py` for single-image latency
  (loads the model the same way `train.py` does, via their own `YAMLConfig`
  + `solver.eval()`), then `compute_metrics.py`. Not run yet -- RT-DETRv4-M
  is still training and sharing this eval script's GPU could risk the same
  kind of MIG/NVML instability documented under bug #3; run once the GPU is
  free (D-FINE-M's `best_stg1.pth` interim checkpoint already exists, so its
  numbers can be produced any time after that).
- **RF-DETR-M**: not started yet; export script to be written the same way
  once it's training (rfdetr's own `.predict()`/export API, not yet
  inspected).

### Results so far

| Model | mAP50 | mAP50:95 | Precision | Recall | F1 | Recall_small_sign | Latency | FPS |
|---|---|---|---|---|---|---|---|---|
| **YOLO26-M** (final, test split) | 0.9866 | 0.8645 | 0.9757 | 0.9781 | 0.9769 | 0.8151 | 36.0 ms | 27.8 |
| RT-DETRv4-M (interim epoch 7/100, **val** split, no F1 yet) | 0.9434 | 0.7763 | -- | -- | -- | -- | -- | -- |
| D-FINE-M (interim epoch 4/100, stopped early, **val** split, no F1 yet) | 0.9058 | 0.7384 | -- | -- | -- | -- | -- | -- |
| RF-DETR-M | not started | | | | | | | |

RT-DETRv4-M/D-FINE-M rows are **not final and not test-split** -- their
mAP is mid-training (val split, best epoch so far) using each repo's own
per-epoch COCOeval, not yet run through the unified `compute_metrics.py`
pipeline above. Treat the YOLO26-M row as the only apples-to-apples,
finished number until the other 3 get their `eval_dfine_family.sh`/RF-DETR
pass.

## Public report (Artifact)
https://claude.ai/code/artifact/61e431c7-b29b-4802-8110-19f6f9544160

Comparison table, grouped bar chart (mAP50:95/F1/Recall_small-sign), and 5
box-prediction comparison images (GT vs YOLO26-M vs RT-DETRv4-M vs RF-DETR-M)
on the richest test images. D-FINE-M excluded per user request (stopped too
early at epoch 4 to be a fair comparison point). RT-DETRv4-M flagged in the
report as a lower bound (manually stopped at epoch 16/100, not converged),
vs. YOLO26-M (ran the full 100) and RF-DETR-M (its own early-stopping
triggered naturally at epoch 22).
