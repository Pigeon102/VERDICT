# VERDICT: Where Does a Traffic Sign Apply?

Code, data labels and results for the paper **"Where Does a Traffic Sign Apply? A Dashcam Benchmark and a Verifiable Baseline for Regulatory Zone Scope"** (Thien-Nhan Nguyen, Vo-Minh-Nhut Dang, Tho Quan; Faculty of Computer Science and Engineering, HCMUT, VNU-HCM). The paper source and PDF are in [`docs/paper/verdict_ieee/`](docs/paper/verdict_ieee/).

A traffic sign governs a stretch of road, not the frame in which a camera sees it: its rule starts where the vehicle passes the sign, stays in force after the sign has left the view and ends where the law says. **Regulatory zone scope** is the task of deciding, from dashcam video alone, where each regulation starts, where and why it ends, whether it governs the road being driven and how it relates to the other regulations in force.

This repository contains:

- **VERDICT-SV**, three hours of continuous Vietnamese dashcam video (61 clips, 181 minutes, Ho Chi Minh City) annotated with regulation zones, ends, applicability and relations. The labels are in [`labels/streetview_v3/`](labels/streetview_v3/); the videos are not in git (see [Data](#data)).
- **An ontology of QCVN 41:2024**, the Vietnamese road-sign regulation, one YAML entry per sign, compiled into a verified answer set program ([`ontology/`](ontology/), [`asp/`](asp/)).
- **VERDICT**, the baseline: small perception models gather identified evidence, a small vision-language model (VLM) answers only visual questions, and the answer set program draws every legal conclusion ([`src/verdict/`](src/verdict/), [`experiments/verdict/`](experiments/verdict/)).

## Main results (test split)

| Method | Zone IoU |
| --- | --- |
| Best VLM used alone (Qwen3.8-27B, ontology in the prompt) | 0.097 |
| VERDICT, Qwen3.5-4B, text evidence, no training | 0.524 |
| VERDICT, Qwen3.5-4B, latent evidence (MLP projectors, LoRA) | 0.580 |

Every number in the paper is generated from stored runs; the full tables are in [`experiments/verdict/RESULTS_TABLES.md`](experiments/verdict/RESULTS_TABLES.md) and the summary in [`experiments/verdict/RESULTS.md`](experiments/verdict/RESULTS.md).

## Repository layout

| Path | Content |
| --- | --- |
| [`src/verdict/`](src/verdict/) | Python package: perception, evidence packets, VLM client and forms, latent hub (`sv/`), ontology loader and compiler, ASP runner, metrics |
| [`ontology/`](ontology/) | QCVN 41:2024 ontology: `entries/*.yaml` (one per sign), `schema.yaml`, compiled facts in `build/` |
| [`asp/`](asp/) | clingo programs for zones (`zone.lp`), relations (`relations.lp`) and priority (`priority.lp`), with scenario tests |
| [`experiments/verdict/`](experiments/verdict/) | Every experiment of the paper: runners, scoring, table generation, stored runs (`runs/`), results and logs |
| [`labels/`](labels/) | Gold labels of VERDICT-SV (`streetview_v3/`), inter-annotator agreement (`streetview_v3/iaa/`), vehicle-violation review (`violations/`) |
| [`configs/`](configs/) | Dataset splits, pipeline parameters, experiment configs, server environments, detector class list |
| [`scripts/`](scripts/) | Data preparation, label processing, ontology checks and reports, utilities (see [`scripts/README.md`](scripts/README.md)) |
| [`tools/ontology_browser/`](tools/ontology_browser/) | Static HTML browser for the ontology |
| [`tests/`](tests/) | Unit, ASP and ontology tests |
| [`docs/`](docs/) | Paper, project documentation (mostly in Vietnamese), QCVN 41:2024 text, ontology report |

## Quick start

```bash
pip install -e ".[dev]"          # core package + pytest + clingo
make check                       # tests and code-graph freshness
make onto-build                  # compile ontology/entries/*.yaml into ontology/build/
```

On Windows without `make`, run the commands of each target in the [`Makefile`](Makefile) by hand, with `PYTHONPATH=src`.

## Reproducing the paper tables

The stored runs in `experiments/verdict/runs/` contain the predictions, metrics, configs and raw VLM answers of every run, so all tables can be rescored without a GPU:

```bash
export PYTHONPATH=src
python experiments/verdict/make_tables.py      # experiments/verdict/RESULTS_TABLES.md
python experiments/verdict/verify_results.py   # checks the tables against the stored runs
python scripts/ontology_check.py --n 5000 --mutation   # ontology verification (needs clingo)
```

[`experiments/verdict/README.md`](experiments/verdict/README.md) maps every table and figure of the paper to the script and run that produce it, and [`experiments/verdict/EXPERIMENTS.md`](experiments/verdict/EXPERIMENTS.md) lists how to rerun each experiment on a GPU.

## Data

- **VERDICT-SV videos.** Recorded by the authors on 9 September 2026 on public roads in Ho Chi Minh City (1280×720, about 25 fps). The videos are not in git; the labels refer to them by clip name (`MOVI1536` to `MOVI1598`). Download and verify them with `python scripts/get_data.py`, as described in [`data/README.md`](data/README.md). They are not anonymised, because vehicles at the kerb are part of what the task observes; faces and plate numbers are not legible at this resolution, and any clip is removed on request.
- **Sign detector training data.** The public [Traffic-sign-detection-VietNam](https://huggingface.co/datasets/star092304/Traffic-sign-detection-VietNam) dataset (CC-BY-4.0); class list in [`configs/detector/vn_bbox_data.yaml`](configs/detector/vn_bbox_data.yaml).
- **Checkpoints.** Weights are not in git. The sign detector (`e1_yolo26m_best.pt`, YOLO26-M, mAP50:95 0.865 on the detector test set) and the other detector checkpoints are attached to the release [`checkpoints-v1`](https://github.com/Pigeon102/VERDICT/releases/tag/checkpoints-v1): `gh release download checkpoints-v1 -R Pigeon102/VERDICT`.

## Citation

```bibtex
@inproceedings{nguyen2026verdict,
  title     = {Where Does a Traffic Sign Apply? A Dashcam Benchmark and a Verifiable Baseline for Regulatory Zone Scope},
  author    = {Nguyen, Thien-Nhan and Dang, Vo-Minh-Nhut and Quan, Tho},
  year      = {2026}
}
```
