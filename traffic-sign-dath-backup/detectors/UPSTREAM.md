# Vendored detector repos

These three folders are upstream repos copied into this project (vendored) so
that our local fixes ship with the code. Their own `.git` folders were removed
when this repo was created. Each folder keeps its upstream `LICENSE`.

| Folder | Upstream | Commit |
|---|---|---|
| `D-FINE/` | https://github.com/Peterande/D-FINE | `956d1709314c2c6a4df6f34de232054578a7449f` |
| `RT-DETRv4/` | https://github.com/RT-DETRs/RT-DETRv4 | `55fefaaed7efe2a5f72d0a18fd4e05965e35c292` |
| `UFLDv2/` | https://github.com/cfzd/Ultra-Fast-Lane-Detection-v2 | `c903880678454dfd9b55a63022368db05c00bc6d` |

## Local changes

`patches/<name>.diff` holds each repo's edits against the commit above, so you
can re-apply them to a fresh clone with `git apply patches/<name>.diff`.
Files we added (not in upstream) are listed below; they aren't in the diffs.

### D-FINE (`patches/D-FINE.diff`)
- `src/misc/logger.py` — `log_every()` wraps iteration in a `tqdm` progress bar.
- `src/solver/det_engine.py` — dumps raw test predictions to JSON when
  `DUMP_PREDS_JSON` is set (used for the shared metrics in `scripts/compute_metrics.py`).
- Added: `configs/dataset/vn_traffic_detection.yml`,
  `configs/dfine/dfine_hgnetv2_m_vntraffic.yml`.

### RT-DETRv4 (`patches/RT-DETRv4.diff`)
- Three upstream bug fixes:
  - `engine/backbone/hgnetv2.py` — rank-0 / barrier calls now guard on
    `torch.distributed.is_initialized()`, so single-GPU training no longer crashes.
  - `engine/core/yaml_config.py` — teacher-model dispatch recognises
    `DINOv3HFTeacherModel` (below).
  - `engine/rtv4/hybrid_encoder.py` — recomputes `pos_embed` on the input's
    device when the cached buffer is missing or on the wrong device.
- `engine/rtv4/dinov3_teacher.py` — adds `DINOv3HFTeacherModel`, which loads
  the DINOv3 teacher from the Hugging Face mirror instead of the gated checkpoint.
- `engine/misc/logger.py` — `tqdm` progress bar, same as D-FINE.
- `engine/solver/det_engine.py` — `DUMP_PREDS_JSON` prediction dump, same as D-FINE.
- Added: `configs/dataset/vn_traffic_detection.yml`,
  `configs/rtv4/rtv4_hgnetv2_m_vntraffic.yml` (plus a D-FINE config copy),
  `pretrain/` (backbone weights, git-ignored — see the root README).

### UFLDv2 (`patches/UFLDv2.diff`)
- No code changes. The diff only records file-mode bits lost when the folder
  was copied to Windows.
- The `my_interp` CUDA extension must be rebuilt on the training server
  (`cd my_interp && python setup.py install`, with `CUDA_HOME` set); build
  outputs are git-ignored.
