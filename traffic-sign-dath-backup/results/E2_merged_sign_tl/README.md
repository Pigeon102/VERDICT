# E2 — Merged Sign + Traffic-Light Detector Experiment (YOLO26-M)

## Purpose
Test whether a single detector can handle both VN traffic-sign detection (82
classes, from E1) and traffic-light detection well enough to skip a separate
traffic-light module, per the user's request:

> "nếu có thể đưa luôn cả... vào cùng 1 model và kết quả vẫn đủ tốt thì có thể
> làm luôn, còn không thì cứ làm dạng modular"

**Conclusion: modular.** See "Final decision" below.

## Dataset — `data/merged_sign_tl/`
Built by `scripts/build_merged_sign_tl_dataset.py`:
- VN sign classes 0-81 (unchanged, from `data/vn_bbox_star092304/dataset/`).
- Class 82 = `Traffic Light`, sourced from BDD100K (Kaggle mirror
  `a7madmostafa/bdd100k-yolo`, its class id 7 remapped to 82). Every other
  BDD100K class (person/car/rider/bus/truck/bike/motor/traffic sign/train)
  dropped, not kept as background noise.
- BDD100K subsampled (not used in full — ~110x larger than the VN train set):
  6,000 train / 800 val images, ~85% positive (contains ≥1 traffic light) /
  15% negative for realistic negative-mining.
- Images symlinked (not copied) to save disk; labels rewritten per-image.
- Final sizes: **Train 14,125** (8,125 VN + 6,000 BDD, 24,190 TL boxes),
  **Val 1,816** (1,016 VN + 800 BDD, 3,199 TL boxes). 83-class `data.yaml`.

## Run 1 — `yolo26m_full` (imgsz=640) — COMPLETE
- Command: `yolo detect train model=yolo26m.pt data=data/merged_sign_tl/data.yaml epochs=100 patience=7 imgsz=640 batch=16 device=0 amp=False`
  (`amp=False` is a stability workaround for a protobuf/torchvision import
  crash on this environment during smoke-testing, not a deliberate ablation
  — flagged so it isn't mistaken for a fair apples-to-apples speed/VRAM
  comparison against E1's `amp=true` YOLO26-M run.)
- Early-stopped at **epoch 73** (best epoch 66), **5.23 hours**, GPU mem 17.2GB/20GB.
- Final val (epoch 73, all classes): P=0.956, R=0.967, mAP50=0.982, mAP50-95=0.857.
- **Traffic Light class specifically: P=0.910, R=0.309, mAP50=0.652, mAP50-95=0.243**
  — far below the VN sign classes (most ≥0.95 mAP50) and below E1's own
  YOLO26-M sign-only baseline. This triggered the root-cause investigation
  below rather than accepting the merge at face value.
- Checkpoint: `weights/best.pt` / `last.pt` (43MB).

## Root-cause analysis — why traffic-light recall collapsed
Diagnosed via `scripts/diag_traffic_light.py` (bbox size stats) before any
retraining:

| | Traffic Light (BDD) | VN Sign (avg) |
|---|---|---|
| Median box area (native image scale) | 264 px² | 1,144 px² |
| Mean side length (√area) | 19.5 px | 61.2 px |
| Mean normalized area | 0.00054 | 0.0248 (**~46x larger**) |

Two compounding effects:
1. VN dataset images are pre-resized to exactly 640×640 upstream, so
   training at `imgsz=640` doesn't shrink VN sign objects further.
2. BDD100K images are native 1280×720. Training at the same `imgsz=640`
   downsizes them ~2x linearly, shrinking already-tiny traffic lights
   (19.5px native side) to roughly **8-10px** in the space the network
   actually sees — well below what a single-scale 640 detector reliably
   resolves.

Net effect: traffic lights are effectively ~8-9x smaller than VN signs in
the model's actual input space, not the ~3x the raw box-size numbers alone
suggest. High precision (0.91) + low recall (0.31) is exactly the signature
of this: when the model does fire on a traffic light it's usually right,
it just structurally can't see most of them at this resolution.

Confirmed empirically by re-running **validation only** (no retrain) on the
same `yolo26m_full` checkpoint at higher `imgsz`:

| imgsz (eval-time only) | Overall mAP50-95 | TL Recall | TL mAP50 | TL mAP50-95 |
|---|---|---|---|---|
| 640 (as trained) | 0.855 | 0.309 | 0.652 | 0.243 |
| **960** | 0.843 | **0.418** (+35% rel.) | 0.675 | 0.257 |
| 1280 | 0.782 | 0.360 | 0.634 | 0.237 |

960 recovers real recall without retraining; 1280 overshoots (VN signs,
native 640×640, get blurred by the upscale, hurting overall mAP more than
it helps traffic light). This confirmed the resolution-mismatch hypothesis
and motivated Run 2.

## Run 2 — `yolo26m_imgsz960` — INCOMPLETE, server lost before finishing
- Command: same as Run 1 but `imgsz=960 batch=6` (batch reduced ~2.25x to
  fit VRAM: at imgsz=640/batch=16 the model used 17.2GB/20GB; area scales
  ~(960/640)²≈2.25x, so batch was cut proportionally).
- **Infrastructure problems dominated this run.** The remote pod's container
  filesystem turned out to be ephemeral outside `/home/jovyan` (the PVC
  mount) — `tmux`, `/root/.config` (kaggle credentials), and Ultralytics'
  `settings.json` all got wiped on every reset, relocating the save path
  from `results/...` to `runs/detect/results/...` after the first reset.
  The pod reset **11 times** over the course of this run (roughly every
  10-90 min, no discernible pattern), each time requiring manual
  `scripts/bootstrap_pod.sh` + `yolo detect train resume model=.../last.pt`
  to recover with minimal lost progress (checkpointed every epoch).
  Eventually the server became fully unreachable (SSH + ICMP both timing
  out, not just the container) for over 6 hours before the user confirmed
  **the server's lease had expired** — no further recovery possible.
- **Best data recovered**: checkpoint pulled to local backup corresponds to
  **epoch 29** (mAP50-95=0.809, still improving). The training log (not a
  saved checkpoint — observed live via tmux during monitoring, not backed
  up as weights) showed it had reached **epoch 37** (mAP50-95≈0.823) before
  the connection was lost for good; that checkpoint was never pulled.
- Checkpoint in backup: `weights/best.pt` / `last.pt` (126MB, epoch 29 state).
- **This run never reached convergence and cannot be used to make a final
  quantitative call** on whether imgsz=960 fully closes the traffic-light
  recall gap — only the eval-time diagnostic above (which used the
  already-converged imgsz=640 checkpoint) is trustworthy for that question.

## Final decision: modular
Given:
1. The one experiment that *did* reach convergence (`yolo26m_full`,
   imgsz=640) shows traffic-light recall (0.309) is not good enough to ship.
2. The follow-up imgsz=960 run that could have settled the question
   definitively did not reach convergence due to infrastructure failure
   (11 pod resets + eventual total server loss), and there is no remaining
   compute to finish it.
3. The eval-time-only diagnostic suggests imgsz=960 helps (R: 0.309→0.418)
   but the best achievable number observed (0.418) is still well short of
   the VN sign classes' recall (~0.94-0.97) — even if a full retrain closed
   more of the gap, merging would very likely still trail a dedicated
   traffic-light detector working at native resolution / with tiling.

**→ Go modular**: keep the E1 YOLO26-M sign detector as the sign module
(no changes needed — it's already the best-performing option per the E1
bake-off), and build traffic-light detection as a **separate model** trained
at a resolution/crop strategy suited to small objects (e.g. native 1280x720
or tiled BDD100K crops), per the original architecture recommendation in
`lane_and_traffic_light.md`. This also keeps traffic-light **state**
(red/yellow/green) as a natural second stage on top of that dedicated
detector's crops, as the doc recommends, rather than forcing state
classification onto a shared multi-task head.

## Environment / infra notes for whoever resumes this
- `scripts/bootstrap_pod.sh` restores tmux + kaggle credentials after a pod
  reset (the specific server this ran on, 103.73.232.207, has since expired
  — a new server will need its own equivalent setup, this script is a
  template).
- `scripts/diag_traffic_light.py` — reusable bbox-size diagnostic, useful
  again if a new merged dataset (e.g. VN sign + a different traffic-light
  source) is tried in the future.
- The `numpy<2` / `opencv-python-headless<5` pin combination
  (`configs/torch_constraints.txt`) is required for the NGC-patched torch
  build (`2.4.0a0+...`) on that environment — installing any package that
  silently bumps numpy to 2.x breaks `torch.from_numpy()` (symptom:
  `RuntimeError: Numpy is not available` deep in the dataloader). Always
  pass `-c configs/torch_constraints.txt` to `pip install`.
