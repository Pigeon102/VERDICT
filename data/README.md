# data/

Data is **not in git**: only this file, `manifest.template.json` and `streetview_videos.sha256` are committed. Each machine keeps its data here, or points `VERDICT_ROOT` elsewhere (see [`configs/paths.yaml`](../configs/paths.yaml)).

## VERDICT-SV videos

The 61 dashcam clips of VERDICT-SV (recorded 9 September 2026 in Ho Chi Minh City, 1280×720) are shared as one zip of about 3 GB on Google Drive:

**Download:** [VERDICT-SV_videos.zip](https://drive.google.com/file/d/1-1Sk1WxJRUDF76F7WyKS9q_2bxMMA8pc/view?usp=sharing) (Google Drive)

```bash
pip install -e ".[data]"                                  # gdown + OpenCV
python scripts/get_data.py                                # download, extract into data/, verify
python scripts/get_data.py --zip ~/Downloads/VERDICT-SV_videos.zip   # if you downloaded the zip by hand
python scripts/get_data.py --verify-only                  # re-check what is already in data/
```

The script extracts the clips to the paths that [`configs/datasets/streetview.yaml`](../configs/datasets/streetview.yaml) expects:

```text
data/
├── streetview_subset/videos/MOVI*.mp4         # 45 clips with in-scope signs
└── streetview_nosign/nosign_clips/MOVI*.mp4   # 16 clips without, kept so the chains stay continuous
```

It then checks every file against `streetview_videos.sha256`, reads the frame rate and frame count of each clip and builds the three chains (24, 3 and 34 clips). The clips are an H.264 re-encode of the original AVI with the same resolution and frame count and no audio, so frame indices in the labels refer to these files. MOVI1561 to MOVI1563 run at about 20.4 fps, the others at about 24.9 fps.

The videos are not anonymised, because vehicles at the kerb are part of what the task observes. Faces and plate numbers are not legible at this resolution, and any clip is removed on request.

## Labels

The labels are in git, not in the zip: [`labels/streetview_v3/annotations/`](../labels/streetview_v3/annotations/) holds one JSON file per clip with every in-scope sign, its zone and its relations. [`labels/streetview_v3/README.md`](../labels/streetview_v3/README.md) describes how they were made and reviewed, and `verdict.eval.streetview` (`load_labels`, `gold_rows`) reads them.

## Rebuilding the perception outputs

The paper tables do not need the videos: they are rescored from the stored runs in [`experiments/verdict/runs/`](../experiments/verdict/runs/) (see the main [README](../README.md)). The videos are needed to rerun perception or a VLM. The perception stages run in this order, with the commands in [`experiments/verdict/EXPERIMENTS.md`](../experiments/verdict/EXPERIMENTS.md) (rows P0 to P4):

| Step | Script | Output |
| --- | --- | --- |
| Frames for the VLM | `experiments/verdict/extract_frames.py` | 2 fps, 640 px |
| P0 segmentation | `experiments/verdict/perception_seg.py` | road-surface maps every tenth frame |
| P1 sign detection and tracks | `scripts/streetview_detect.py` | detector checkpoint from release `checkpoints-v1` |
| P2 sign code | `perception_cls_data.py`, `perception_cls_train.py`, `classify_events.py` | `results/verdict/perception/event_codes.json` |
| P3 pass time | `experiments/verdict/perception_pass.py` | pass frame per sign |
| P4 junction candidates | `experiments/verdict/perception_junction.py` | candidate zone ends |

## Other sources

- **Sign detector training data:** [Traffic-sign-detection-VietNam](https://huggingface.co/datasets/star092304/Traffic-sign-detection-VietNam) (CC-BY-4.0), downloaded into `00_raw/` by `scripts/download_public_data.py --only d1`.
- **RoadBuddy** (CC-BY-NC-4.0): used for training data only and never redistributed; `scripts/download_public_data.py --only roadbuddy_train`.
