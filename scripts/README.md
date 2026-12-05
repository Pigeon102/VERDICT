# scripts/

Utilities for data, labels, the ontology and the GPU server. Experiment logic lives in [`../src/verdict/`](../src/verdict/) and [`../experiments/verdict/`](../experiments/verdict/). Run from the repo root with `PYTHONPATH=src`.

## Ontology and ASP

| Script | What it does |
| --- | --- |
| `ontology_check.py` | Verifies the ontology: consistency, one scenario per reasoning path, ASP against an independent Python implementation, mutation testing |
| `asp_mutation_check.py` | Mutation test of `asp/zone.lp`, `priority.lp` and `relations.lp`: every mutant must make an ASP test fail |
| `ontology_report.py` | Generates [`docs/ontology_report.md`](../docs/ontology_report.md) (`--check` for CI) |
| `ontology_graph.py` | Draws the ontology graphs into `docs/assets/ontology_graph/` (`--check` for CI) |
| `build_ontology_browser.py` | Builds [`tools/ontology_browser/ontology_browser.html`](../tools/ontology_browser/) (`--check` for CI) |
| `ontology_class_coverage.py` | Detector classes not yet mapped to a QCVN code |
| `extract_refs.py` | Extracts the text of QCVN 41:2024 into `docs/refs/QCVN_41_2024_BGTVT.txt` |

## VERDICT-SV labels

| Script | What it does |
| --- | --- |
| `streetview_detect.py` | Runs the sign detector on every street-view clip |
| `streetview_tracks_vs_labels.py` | Builds sign tracks from the detections and compares them with the labels |
| `streetview_apply_inventory.py`, `streetview_apply_corrections.py`, `streetview_apply_human_review.py`, `streetview_apply_review_decisions.py`, `streetview_apply_checks.py` | Apply each labelling round to `labels/streetview_v3/annotations/`; idempotent, every change keeps the previous value and its source |
| `verdict_data_stats.py` | Dataset statistics per split (Table I of the paper) |
| `verdict_gold_relations.py` | Gold relations between in-scope regulations |
| `iaa_sample.py`, `iaa_compute.py` | Inter-annotator agreement: draw the blind sample, compute the agreement |
| `violations_review_sheet.py` | Review sheet for the vehicle-violation labels |
| `sv_bench.py`, `sv_junctions.py` | Street-view benchmark helpers: sign events from tracks, junction events from segmentation |
| `baseline_rules_only.py` | Rules-only baseline (no VLM) |

## Data and other analyses

| Script | What it does |
| --- | --- |
| `get_data.py` | Downloads the VERDICT-SV videos from Google Drive into `data/` and verifies them against `data/streetview_videos.sha256` |
| `download_public_data.py` | Downloads the public datasets into `data/00_raw/` |
| `prepare_roadbuddy.py`, `scope_filter_roadbuddy.py` | RoadBuddy clip folders and scope filter (used for training data only; RoadBuddy is CC-BY-NC-4.0 and is not redistributed) |
| `supp_find_star092304.py` | Supplementary-plate crops from the public detector dataset |
| `detector/compute_metrics.py` | Detector metrics used for the sign detector (E1) |
| `eval_subset_signs.py`, `eval_subset_zones.py`, `eval_trajectory.py` | Early checks of the detector, the zones and the visual-odometry path on a labelled subset |
| `read_speed_crops.py`, `read_telemetry.py`, `render_zone_video.py` | Read speed-limit values, read the dashcam overlay, draw zones on a video |

## Repository and server

| Script | What it does |
| --- | --- |
| `gen_codegraph.py` | Generates [`docs/codegraph.generated.md`](../docs/codegraph.generated.md) and `docs/codegraph.json` (`--check` for CI) |
| `docs_final_tabs.py` | Splits `docs/final/VERDICT_tong_the.html` into one Markdown file per tab |
| `setup_env.sh` | Creates the `dev`, `train` or `mllm` environment |
| `server_selftest.sh` | GPU server check before long jobs |
| `run_resumable.sh` | Runs a long job in tmux and restarts it after a crash |
| `sync_results.sh` | Copies `results/` and checkpoints off the GPU server |
