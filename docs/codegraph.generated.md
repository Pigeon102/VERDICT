# Code graph (generated)

> Sinh tự động bởi `scripts/gen_codegraph.py` (`make codegraph`). **Không sửa tay.** Giải thích ngữ cảnh và quy tắc: [CODEGRAPH.md](CODEGRAPH.md).

## 1. Luồng dữ liệu giữa các stage

Nguồn: `src/verdict/pipeline/stages.py`. Hình thang = file trong thư mục làm việc của clip hoặc artefact ngoài; hình bo tròn = stage (thí nghiệm · người · trạng thái).

```mermaid
flowchart TD
  n_f_asp_priority_lp[/"asp/priority.lp"/]
  n_f_asp_zone_lp[/"asp/zone.lp"/]
  n_f_checkpoints_e1_yolo26m_best_pt[/"checkpoints/e1_yolo26m_best.pt"/]
  n_f_clip_[/"clip/"/]
  n_f_crops_jsonl[/"crops.jsonl"/]
  n_f_crops_[/"crops/"/]
  n_f_ego_s_csv[/"ego_s.csv"/]
  n_f_events_jsonl[/"events.jsonl"/]
  n_f_ir_jsonl[/"ir.jsonl"/]
  n_f_ir_raw_jsonl[/"ir_raw.jsonl"/]
  n_f_ocr_jsonl[/"ocr.jsonl"/]
  n_f_ontology_build_[/"ontology/build/"/]
  n_f_ontology_build_class_map_csv[/"ontology/build/class_map.csv"/]
  n_f_ontology_build_facts_lp[/"ontology/build/facts.lp"/]
  n_f_ontology_build_output_schema_json[/"ontology/build/output_schema.json"/]
  n_f_packets__variant__jsonl[/"packets/{variant}.jsonl"/]
  n_f_prelabel_json[/"prelabel.json"/]
  n_f_results_prelabel_[/"results/prelabel/"/]
  n_f_scene_graph_json[/"scene_graph.json"/]
  n_f_sign_groups_jsonl[/"sign_groups.jsonl"/]
  n_f_source_json[/"source.json"/]
  n_f_supp_candidates_jsonl[/"supp_candidates.jsonl"/]
  n_f_tracks_jsonl[/"tracks.jsonl"/]
  n_f_validation_jsonl[/"validation.jsonl"/]
  n_f_zones_jsonl[/"zones.jsonl"/]
  n_s_detect_track(["detect_track<br/>X1 · B · ready-gpu"])
  n_f_clip_ --> n_s_detect_track
  n_f_checkpoints_e1_yolo26m_best_pt --> n_s_detect_track
  n_s_detect_track --> n_f_tracks_jsonl
  n_s_detect_track --> n_f_source_json
  n_s_supp_candidates(["supp_candidates<br/>X2 · B · ready"])
  n_f_clip_ --> n_s_supp_candidates
  n_f_tracks_jsonl --> n_s_supp_candidates
  n_s_supp_candidates --> n_f_supp_candidates_jsonl
  n_s_crop_select(["crop_select<br/>X1 · B · ready"])
  n_f_clip_ --> n_s_crop_select
  n_f_tracks_jsonl --> n_s_crop_select
  n_f_supp_candidates_jsonl --> n_s_crop_select
  n_s_crop_select --> n_f_crops_
  n_s_crop_select --> n_f_crops_jsonl
  n_s_grouping(["grouping<br/>X2 · B · ready"])
  n_f_tracks_jsonl --> n_s_grouping
  n_f_supp_candidates_jsonl --> n_s_grouping
  n_s_grouping --> n_f_sign_groups_jsonl
  n_s_prelabel(["prelabel<br/>I3 · B · ready"])
  n_f_clip_ --> n_s_prelabel
  n_f_tracks_jsonl --> n_s_prelabel
  n_f_supp_candidates_jsonl --> n_s_prelabel
  n_s_prelabel --> n_f_prelabel_json
  n_s_prelabel --> n_f_results_prelabel_
  n_s_ocr(["ocr<br/>X2 · B · ready-gpu"])
  n_f_crops_jsonl --> n_s_ocr
  n_f_sign_groups_jsonl --> n_s_ocr
  n_s_ocr --> n_f_ocr_jsonl
  n_s_ego_s(["ego_s<br/>X4 · B · partial"])
  n_f_clip_ --> n_s_ego_s
  n_f_source_json --> n_s_ego_s
  n_s_ego_s --> n_f_ego_s_csv
  n_s_events(["events<br/>X5 · B · partial"])
  n_f_tracks_jsonl --> n_s_events
  n_f_ego_s_csv --> n_s_events
  n_f_ontology_build_class_map_csv --> n_s_events
  n_s_events --> n_f_events_jsonl
  n_s_scene_graph(["scene_graph<br/>X3 · B · ready"])
  n_f_tracks_jsonl --> n_s_scene_graph
  n_f_supp_candidates_jsonl --> n_s_scene_graph
  n_f_crops_jsonl --> n_s_scene_graph
  n_f_sign_groups_jsonl --> n_s_scene_graph
  n_f_ocr_jsonl --> n_s_scene_graph
  n_f_events_jsonl --> n_s_scene_graph
  n_f_ego_s_csv --> n_s_scene_graph
  n_s_scene_graph --> n_f_scene_graph_json
  n_s_packet(["packet<br/>X3 · B · ready"])
  n_f_scene_graph_json --> n_s_packet
  n_f_ontology_build_ --> n_s_packet
  n_s_packet --> n_f_packets__variant__jsonl
  n_s_mllm(["mllm<br/>X3 · B · ready-gpu"])
  n_f_packets__variant__jsonl --> n_s_mllm
  n_f_ontology_build_output_schema_json --> n_s_mllm
  n_s_mllm --> n_f_ir_raw_jsonl
  n_s_validate(["validate<br/>X3 · B · ready"])
  n_f_ir_raw_jsonl --> n_s_validate
  n_f_packets__variant__jsonl --> n_s_validate
  n_f_ontology_build_ --> n_s_validate
  n_s_validate --> n_f_ir_jsonl
  n_s_validate --> n_f_validation_jsonl
  n_s_reason(["reason<br/>X6 · A+B · ready"])
  n_f_ir_jsonl --> n_s_reason
  n_f_validation_jsonl --> n_s_reason
  n_f_packets__variant__jsonl --> n_s_reason
  n_f_asp_zone_lp --> n_s_reason
  n_f_asp_priority_lp --> n_s_reason
  n_f_ontology_build_facts_lp --> n_s_reason
  n_s_reason --> n_f_zones_jsonl
```

## 2. Phụ thuộc giữa các subpackage

Mũi tên A → B nghĩa là A import B. Quy tắc tầng được kiểm bởi `tests/test_layering.py`.

```mermaid
flowchart BT
  n_eval[eval]
  n_events[events]
  n_geometry[geometry]
  n_mllm[mllm]
  n_ontology[ontology]
  n_packet[packet]
  n_perception[perception]
  n_pipeline[pipeline]
  n_reasoning[reasoning]
  n_scene[scene]
  n_schemas[schemas]
  n_sv[sv]
  n_utils[utils]
  n_validator[validator]
  n_eval --> n_utils
  n_events --> n_geometry
  n_events --> n_schemas
  n_geometry --> n_schemas
  n_mllm --> n_schemas
  n_packet --> n_ontology
  n_packet --> n_schemas
  n_perception --> n_schemas
  n_pipeline --> n_events
  n_pipeline --> n_geometry
  n_pipeline --> n_mllm
  n_pipeline --> n_ontology
  n_pipeline --> n_packet
  n_pipeline --> n_perception
  n_pipeline --> n_reasoning
  n_pipeline --> n_scene
  n_pipeline --> n_schemas
  n_pipeline --> n_utils
  n_pipeline --> n_validator
  n_reasoning --> n_schemas
  n_scene --> n_geometry
  n_scene --> n_schemas
  n_sv --> n_eval
  n_utils --> n_schemas
  n_validator --> n_ontology
  n_validator --> n_schemas
```

## 3. Phụ thuộc giữa các module

```mermaid
flowchart LR
  subgraph n_pkg_eval[eval]
    n_verdict_eval_detection[detection]
    n_verdict_eval_metrics[metrics]
    n_verdict_eval_streetview[streetview]
    n_verdict_eval_verdict_metrics[verdict_metrics]
    n_verdict_eval_zone_match[zone_match]
  end
  subgraph n_pkg_events[events]
    n_verdict_events_collect[collect]
    n_verdict_events_features[features]
    n_verdict_events_intersection[intersection]
  end
  subgraph n_pkg_geometry[geometry]
    n_verdict_geometry_ego_s[ego_s]
    n_verdict_geometry_sign_position[sign_position]
    n_verdict_geometry_zone_map[zone_map]
  end
  subgraph n_pkg_mllm[mllm]
    n_verdict_mllm_client[client]
    n_verdict_mllm_confidence[confidence]
    n_verdict_mllm_parse[parse]
    n_verdict_mllm_prompts[prompts]
  end
  subgraph n_pkg_ontology[ontology]
    n_verdict_ontology_compiler[compiler]
    n_verdict_ontology_loader[loader]
    n_verdict_ontology_query[query]
  end
  subgraph n_pkg_packet[packet]
    n_verdict_packet_builder[builder]
  end
  subgraph n_pkg_perception[perception]
    n_verdict_perception_crop_select[crop_select]
    n_verdict_perception_detect_track[detect_track]
    n_verdict_perception_frames[frames]
    n_verdict_perception_grouping[grouping]
    n_verdict_perception_ocr[ocr]
    n_verdict_perception_ocr_det[ocr_det]
    n_verdict_perception_ocr_grammar[ocr_grammar]
    n_verdict_perception_prelabel[prelabel]
    n_verdict_perception_supp_candidates[supp_candidates]
  end
  subgraph n_pkg_pipeline[pipeline]
    n_verdict_pipeline_execute[execute]
    n_verdict_pipeline_run[run]
    n_verdict_pipeline_stages[stages]
  end
  subgraph n_pkg_reasoning[reasoning]
    n_verdict_reasoning_asp_runner[asp_runner]
    n_verdict_reasoning_facts[facts]
  end
  subgraph n_pkg_scene[scene]
    n_verdict_scene_graph[graph]
  end
  subgraph n_pkg_schemas[schemas]
    n_verdict_schemas_io[io]
    n_verdict_schemas_ir[ir]
    n_verdict_schemas_packet[packet]
  end
  subgraph n_pkg_sv[sv]
    n_verdict_sv_data[data]
    n_verdict_sv_evidence[evidence]
    n_verdict_sv_forms[forms]
    n_verdict_sv_hub[hub]
    n_verdict_sv_vlm_window[vlm_window]
  end
  subgraph n_pkg_utils[utils]
    n_verdict_utils_cache[cache]
    n_verdict_utils_config[config]
    n_verdict_utils_jsonl[jsonl]
    n_verdict_utils_rundir[rundir]
  end
  subgraph n_pkg_validator[validator]
    n_verdict_validator_validate[validate]
  end
  n_verdict_eval_detection --> n_verdict_utils_config
  n_verdict_eval_verdict_metrics --> n_verdict_eval_zone_match
  n_verdict_eval_zone_match --> n_verdict_eval_metrics
  n_verdict_events_collect --> n_verdict_geometry_ego_s
  n_verdict_events_collect --> n_verdict_schemas_io
  n_verdict_events_intersection --> n_verdict_geometry_ego_s
  n_verdict_events_intersection --> n_verdict_schemas_io
  n_verdict_geometry_ego_s --> n_verdict_schemas_io
  n_verdict_geometry_sign_position --> n_verdict_geometry_ego_s
  n_verdict_geometry_sign_position --> n_verdict_schemas_io
  n_verdict_mllm_confidence --> n_verdict_schemas_ir
  n_verdict_mllm_parse --> n_verdict_schemas_ir
  n_verdict_mllm_prompts --> n_verdict_schemas_packet
  n_verdict_ontology_compiler --> n_verdict_ontology_loader
  n_verdict_ontology_query --> n_verdict_ontology_loader
  n_verdict_packet_builder --> n_verdict_ontology_loader
  n_verdict_packet_builder --> n_verdict_ontology_query
  n_verdict_packet_builder --> n_verdict_schemas_packet
  n_verdict_perception_crop_select --> n_verdict_perception_frames
  n_verdict_perception_detect_track --> n_verdict_perception_frames
  n_verdict_perception_detect_track --> n_verdict_schemas_io
  n_verdict_perception_grouping --> n_verdict_schemas_io
  n_verdict_perception_ocr --> n_verdict_perception_crop_select
  n_verdict_perception_ocr --> n_verdict_perception_ocr_grammar
  n_verdict_perception_ocr --> n_verdict_schemas_io
  n_verdict_perception_prelabel --> n_verdict_schemas_io
  n_verdict_perception_supp_candidates --> n_verdict_schemas_io
  n_verdict_pipeline_execute --> n_verdict_events_collect
  n_verdict_pipeline_execute --> n_verdict_events_intersection
  n_verdict_pipeline_execute --> n_verdict_geometry_ego_s
  n_verdict_pipeline_execute --> n_verdict_mllm_client
  n_verdict_pipeline_execute --> n_verdict_mllm_confidence
  n_verdict_pipeline_execute --> n_verdict_mllm_parse
  n_verdict_pipeline_execute --> n_verdict_mllm_prompts
  n_verdict_pipeline_execute --> n_verdict_ontology_compiler
  n_verdict_pipeline_execute --> n_verdict_ontology_loader
  n_verdict_pipeline_execute --> n_verdict_packet_builder
  n_verdict_pipeline_execute --> n_verdict_perception_crop_select
  n_verdict_pipeline_execute --> n_verdict_perception_frames
  n_verdict_pipeline_execute --> n_verdict_perception_grouping
  n_verdict_pipeline_execute --> n_verdict_perception_ocr
  n_verdict_pipeline_execute --> n_verdict_perception_prelabel
  n_verdict_pipeline_execute --> n_verdict_perception_supp_candidates
  n_verdict_pipeline_execute --> n_verdict_reasoning_asp_runner
  n_verdict_pipeline_execute --> n_verdict_reasoning_facts
  n_verdict_pipeline_execute --> n_verdict_scene_graph
  n_verdict_pipeline_execute --> n_verdict_schemas_io
  n_verdict_pipeline_execute --> n_verdict_schemas_ir
  n_verdict_pipeline_execute --> n_verdict_schemas_packet
  n_verdict_pipeline_execute --> n_verdict_utils_config
  n_verdict_pipeline_execute --> n_verdict_utils_jsonl
  n_verdict_pipeline_execute --> n_verdict_validator_validate
  n_verdict_pipeline_run --> n_verdict_pipeline_execute
  n_verdict_pipeline_run --> n_verdict_pipeline_stages
  n_verdict_pipeline_run --> n_verdict_utils_cache
  n_verdict_pipeline_run --> n_verdict_utils_config
  n_verdict_reasoning_facts --> n_verdict_schemas_ir
  n_verdict_reasoning_facts --> n_verdict_schemas_packet
  n_verdict_scene_graph --> n_verdict_geometry_sign_position
  n_verdict_scene_graph --> n_verdict_schemas_io
  n_verdict_scene_graph --> n_verdict_schemas_packet
  n_verdict_sv_forms --> n_verdict_eval_verdict_metrics
  n_verdict_utils_jsonl --> n_verdict_schemas_io
  n_verdict_utils_rundir --> n_verdict_utils_config
  n_verdict_validator_validate --> n_verdict_ontology_loader
  n_verdict_validator_validate --> n_verdict_schemas_ir
  n_verdict_validator_validate --> n_verdict_schemas_packet
```

## 4. Bảng module

| Module | File | Mô tả | Định nghĩa | Import | Được dùng bởi |
| --- | --- | --- | --- | --- | --- |
| `verdict.eval.detection` | [detection.py](../src/verdict/eval/detection.py) | Detection metrics (X1) via the shared E1 script. | `compute` | `utils.config` | — |
| `verdict.eval.metrics` | [metrics.py](../src/verdict/eval/metrics.py) | Metrics for X2-X6 (detection metrics for X1 live in verdict.eval.detection). | `edit_distance`, `cer`, `event_recall`, `rule_key`, `rule_prf`, `zone_iou`, `risk_coverage`, `aurc` | — | `experiments.x2_ocr`, `experiments.x3_mllm`, `experiments.x5_events`, `eval.zone_match` |
| `verdict.eval.streetview` | [streetview.py](../src/verdict/eval/streetview.py) | Streetview drive: chain time axis, labels -> gold rows for zone scoring (configs/datasets/streetview.yaml). | `ClipPos`, `load_config`, `probe_videos`, `build_index`, `chain_time`, `load_labels`, `gold_rows`, `excluded`, `false_zones` | — | — |
| `verdict.eval.verdict_metrics` | [verdict_metrics.py](../src/verdict/eval/verdict_metrics.py) | Metrics of the VERDICT main experiments (experiments/verdict/METRICS.md, task M1). | `family`, `match_family`, `zone_scores`, `false_zone_rate`, `binary_scores`, `accuracy`, `hallucination_rate`, `clip_of`, `bootstrap_ci`, `paired_bootstrap` | `eval.zone_match` | `sv.forms` |
| `verdict.eval.zone_match` | [zone_match.py](../src/verdict/eval/zone_match.py) | Match predicted regulations to gold regulations (X6) and score the zones. | `Match`, `MatchResult`, `match`, `score`, `per_gold_rows` | `eval.metrics` | `experiments.x6_zone`, `eval.verdict_metrics` |
| `verdict.events.collect` | [collect.py](../src/verdict/events/collect.py) | Collect candidate termination events on the s axis (X5) -> events.jsonl. | `from_tracks`, `video_end`, `merge`, `classify_junctions` | `geometry.ego_s`, `schemas.io` | `pipeline.execute` |
| `verdict.events.features` | [features.py](../src/verdict/events/features.py) | Per-frame features for the intersection detector. | `extract` | — | — |
| `verdict.events.intersection` | [intersection.py](../src/verdict/events/intersection.py) | Intersection event detector (X5). | `peaks`, `from_scores` | `geometry.ego_s`, `schemas.io` | `experiments.x5_events`, `pipeline.execute` |
| `verdict.geometry.ego_s` | [ego_s.py](../src/verdict/geometry/ego_s.py) | Ego longitudinal position s(t) with uncertainty sigma(t), from RGB only (X4). | `constant_speed`, `estimate`, `s_at` | `schemas.io` | `experiments.x4_ego_s`, `events.collect`, `events.intersection`, `geometry.sign_position`, `pipeline.execute` |
| `verdict.geometry.sign_position` | [sign_position.py](../src/verdict/geometry/sign_position.py) | s coordinate of a sign: where the ego vehicle passes it. | `sign_s` | `geometry.ego_s`, `schemas.io` | `scene.graph` |
| `verdict.geometry.zone_map` | [zone_map.py](../src/verdict/geometry/zone_map.py) | Place regulatory zones on the road surface and test whether vehicles are inside them (zone mapping, M2 groundwork). | `ids`, `Trajectory`, `visual_odometry`, `smooth_trajectory`, `pixels_to_world`, `ground_plane_depth`, `fit_lane_lines`, `project_ground_point`, `along_track`, `carriageway`, `yellow_marking_lat`, `oncoming_boundary`, `direction_boundary`, `lane_lines`, `lanes_from_lines`, `lane_index`, `vehicle_ground` | — | — |
| `verdict.mllm.client` | [client.py](../src/verdict/mllm/client.py) | Call an OpenAI-compatible MLLM server (vLLM) with optional guided JSON. | `to_openai`, `schema_fields`, `chat` | — | `experiments.x3_mllm`, `pipeline.execute` |
| `verdict.mllm.confidence` | [confidence.py](../src/verdict/mllm/confidence.py) | Confidence of an IR from agreement across sampled outputs. | `key`, `field_agreement`, `per_field` | `schemas.ir` | `pipeline.execute` |
| `verdict.mllm.parse` | [parse.py](../src/verdict/mllm/parse.py) | MLLM text -> RegulatoryIR. Tolerates code fences and text around the JSON. | `extract_json`, `parse_ir` | `schemas.ir` | `experiments.x3_mllm`, `pipeline.execute` |
| `verdict.mllm.prompts` | [prompts.py](../src/verdict/mllm/prompts.py) | Prompt templates: evidence packet -> chat messages. | `system_prompt`, `image_paths`, `messages` | `schemas.packet` | `experiments.x3_mllm`, `pipeline.execute` |
| `verdict.ontology.compiler` | [compiler.py](../src/verdict/ontology/compiler.py) | Compile the ontology into the 4 build artefacts used by the pipeline. | `asp_facts`, `output_schema`, `packet_schema`, `build`, `main` | `ontology.loader` | `pipeline.execute` |
| `verdict.ontology.loader` | [loader.py](../src/verdict/ontology/loader.py) | Load and check the QCVN 41:2024 ontology (ontology/schema.yaml + entries/*.yaml). | `OntologyError`, `Ontology`, `load_ontology` | — | `experiments.x3_mllm`, `ontology.compiler`, `ontology.query`, `packet.builder`, `pipeline.execute`, `validator.validate` |
| `verdict.ontology.query` | [query.py](../src/verdict/ontology/query.py) | Relevant QCVN subgraph for an evidence packet (variant I4). | `sign_view`, `subgraph`, `event_glossary` | `ontology.loader` | `packet.builder` |
| `verdict.packet.builder` | [builder.py](../src/verdict/packet/builder.py) | Build the evidence packet for one regulation candidate (X3 ablation I0-I4). | `build` | `ontology.loader`, `ontology.query`, `schemas.packet` | `experiments.x3_mllm`, `pipeline.execute` |
| `verdict.perception.crop_select` | [crop_select.py](../src/verdict/perception/crop_select.py) | Pick the best crops of a track for OCR and for the evidence packet. | `to_gray`, `laplacian_var`, `crop_score`, `select_top_k`, `collect_crops` | `perception.frames` | `perception.ocr`, `pipeline.execute` |
| `verdict.perception.detect_track` | [detect_track.py](../src/verdict/perception/detect_track.py) | Detector + tracker: clip frames -> tracks.jsonl. | `aggregate`, `relink`, `run` | `perception.frames`, `schemas.io` | — |
| `verdict.perception.frames` | [frames.py](../src/verdict/perception/frames.py) | Read the frames of a clip, whatever its source. | `resolve_source`, `frame_files`, `fps_of`, `iter_frames`, `num_frames`, `crop` | — | `perception.crop_select`, `perception.detect_track`, `pipeline.execute` |
| `verdict.perception.grouping` | [grouping.py](../src/verdict/perception/grouping.py) | Pair each supplementary sign track with the main sign mounted above it. | `horizontal_overlap`, `is_below`, `pair_ratio`, `group_signs` | `schemas.io` | `pipeline.execute` |
| `verdict.perception.ocr` | [ocr.py](../src/verdict/perception/ocr.py) | OCR on supplementary sign crops. | `otsu_threshold`, `split_lines`, `VietOcrRecognizer`, `recognize`, `read_supplement` | `perception.crop_select`, `perception.ocr_grammar`, `schemas.io` | `experiments.x2_ocr`, `pipeline.execute` |
| `verdict.perception.ocr_det` | [ocr_det.py](../src/verdict/perception/ocr_det.py) | Text-line detection with PP-OCRv6 small det (ONNX), for supplementary plates. | `TextDetector`, `merge_lines` | — | — |
| `verdict.perception.ocr_grammar` | [ocr_grammar.py](../src/verdict/perception/ocr_grammar.py) | Parse OCR text of a supplementary sign into a typed value. | `fold`, `parse_time_ranges`, `parse_weekdays`, `parse_day_parity`, `parse_min_duration`, `parse_s508`, `parse_distance`, `parse` | — | `experiments.x2_ocr`, `perception.ocr` |
| `verdict.perception.prelabel` | [prelabel.py](../src/verdict/perception/prelabel.py) | Export pre-labels for Person A (interface I3) in YOLO format. | `yolo_line`, `pick_frames`, `load_classes`, `export` | `schemas.io` | `pipeline.execute` |
| `verdict.perception.supp_candidates` | [supp_candidates.py](../src/verdict/perception/supp_candidates.py) | Supplementary sign candidates for a detector that has no supplement class yet. | `region_below`, `panel_score`, `clip_box`, `propose`, `frames_needed` | `schemas.io` | `pipeline.execute` |
| `verdict.pipeline.execute` | [execute.py](../src/verdict/pipeline/execute.py) | Execute pipeline stages on one clip. One function per stage in verdict.pipeline.stages. | `StageError`, `Context`, `detect_track`, `supp_candidates`, `crop_select`, `grouping`, `prelabel`, `ocr`, `ego_s`, `events`, `scene_graph`, `load_graph`, `packet`, `read_packets`, `mllm`, `validate`, `reason`, `dump_tracks_summary` | `events.collect`, `events.intersection`, `geometry.ego_s`, `mllm.client`, `mllm.confidence`, `mllm.parse`, `mllm.prompts`, `ontology.compiler`, `ontology.loader`, `packet.builder`, `perception.crop_select`, `perception.frames`, `perception.grouping`, `perception.ocr`, `perception.prelabel`, `perception.supp_candidates`, `reasoning.asp_runner`, `reasoning.facts`, `scene.graph`, `schemas.io`, `schemas.ir`, `schemas.packet`, `utils.config`, `utils.jsonl`, `validator.validate` | `pipeline.run` |
| `verdict.pipeline.run` | [run.py](../src/verdict/pipeline/run.py) | Run pipeline stages on one clip or on every clip of a folder. | `plan`, `resolve_input`, `stage_config`, `run_clip`, `list_clips`, `main` | `pipeline.execute`, `pipeline.stages`, `utils.cache`, `utils.config` | — |
| `verdict.pipeline.stages` | [stages.py](../src/verdict/pipeline/stages.py) | Registry of M1 pipeline stages: the single source of truth for the data flow. | `Stage`, `producers` | — | `pipeline.run` |
| `verdict.reasoning.asp_runner` | [asp_runner.py](../src/verdict/reasoning/asp_runner.py) | Run clingo on asp/zone.lp + ontology facts + regulation facts. | `ZoneResult`, `solve`, `interpret`, `run` | — | `pipeline.execute` |
| `verdict.reasoning.facts` | [facts.py](../src/verdict/reasoning/facts.py) | Regulatory IR + evidence packet -> ASP facts for asp/zone.lp. | `atom`, `q`, `to_facts` | `schemas.ir`, `schemas.packet` | `pipeline.execute` |
| `verdict.scene.graph` | [graph.py](../src/verdict/scene/graph.py) | Build the Scene Observation Graph of one clip. | `merge_codes`, `build` | `geometry.sign_position`, `schemas.io`, `schemas.packet` | `pipeline.execute` |
| `verdict.schemas.io` | [io.py](../src/verdict/schemas/io.py) | Data contracts for perception-stage outputs. | `to_dict`, `from_dict`, `BBox`, `Detection`, `Track`, `SignGroup`, `OcrResult`, `EgoState`, `Event` | — | `events.collect`, `events.intersection`, `geometry.ego_s`, `geometry.sign_position`, `perception.detect_track`, `perception.grouping`, `perception.ocr`, `perception.prelabel`, `perception.supp_candidates`, `pipeline.execute`, `scene.graph`, `utils.jsonl` |
| `verdict.schemas.ir` | [ir.py](../src/verdict/schemas/ir.py) | Regulatory IR: the structured output of the MLLM parser. | `IRFormatError`, `RegulatoryIR` | — | `experiments.x3_mllm`, `mllm.confidence`, `mllm.parse`, `pipeline.execute`, `reasoning.facts`, `validator.validate` |
| `verdict.schemas.packet` | [packet.py](../src/verdict/schemas/packet.py) | Scene Observation Graph and the evidence packet given to the MLLM. | `SceneObservationGraph`, `EvidencePacket` | — | `experiments.x3_mllm`, `mllm.prompts`, `packet.builder`, `pipeline.execute`, `reasoning.facts`, `scene.graph`, `validator.validate` |
| `verdict.sv.data` | [data.py](../src/verdict/sv/data.py) | Dataset access shared by the streetview experiments: chain index for any dataset config. | `index_for` | — | — |
| `verdict.sv.evidence` | [evidence.py](../src/verdict/sv/evidence.py) | Perception evidence for the streetview experiments (experiments/verdict/PLAN.md §4-§5). | `sign_events`, `junction_candidates`, `candidates_after`, `best_frames` | — | — |
| `verdict.sv.forms` | [forms.py](../src/verdict/sv/forms.py) | Target forms from the gold labels, for training the VLM channels (LoRA text control and latent hub, PLAN.md §6 #3). | `match_event`, `gold_form` | `eval.verdict_metrics` | — |
| `verdict.sv.hub` | [hub.py](../src/verdict/sv/hub.py) | Latent hub v2 (experiments/verdict/LATENT_HUB_RESEARCH.md): perception experts -> soft tokens for the VLM. | `n_tokens`, `ExpertEncoder`, `Hub`, `Injector`, `serialise`, `JunctionAdapterV3`, `LayerInjector` | — | — |
| `verdict.sv.vlm_window` | [vlm_window.py](../src/verdict/sv/vlm_window.py) | Experiment "VLM alone" (experiments/verdict/PLAN.md §6, #1): a VLM watches the drive window by window. | `ontology_rules`, `system_prompt`, `State`, `parse_json`, `update`, `preds_no_ontology`, `asp_facts`, `preds_from_asp`, `window_plan` | — | — |
| `verdict.utils.cache` | [cache.py](../src/verdict/utils/cache.py) | Per-stage cache keys. | `fingerprint`, `stage_key`, `is_cached`, `mark_done` | — | `pipeline.run` |
| `verdict.utils.config` | [config.py](../src/verdict/utils/config.py) | Load YAML configs and resolve project paths (never hard-code paths in code). | `load_yaml`, `deep_merge`, `project_paths`, `pipeline_config` | — | `experiments.x1_detector`, `experiments.x2_ocr`, `experiments.x3_mllm`, `experiments.x4_ego_s`, `experiments.x5_events`, `experiments.x6_zone`, `eval.detection`, `pipeline.execute`, `pipeline.run`, `utils.rundir` |
| `verdict.utils.jsonl` | [jsonl.py](../src/verdict/utils/jsonl.py) | Read/write JSON Lines and the small CSV used for ego_s. | `write_jsonl`, `iter_jsonl`, `read_jsonl`, `write_ego_csv`, `read_ego_csv` | `schemas.io` | `experiments.x2_ocr`, `experiments.x3_mllm`, `experiments.x6_zone`, `pipeline.execute` |
| `verdict.utils.rundir` | [rundir.py](../src/verdict/utils/rundir.py) | Create results/<exp>/<run>/ with the exact config and git commit of a run. | `git_commit`, `start_run` | `utils.config` | `experiments.x1_detector`, `experiments.x2_ocr`, `experiments.x3_mllm`, `experiments.x4_ego_s`, `experiments.x5_events`, `experiments.x6_zone` |
| `verdict.validator.validate` | [validate.py](../src/verdict/validator/validate.py) | Check a Regulatory IR against the ontology and its evidence packet. | `Issue`, `ValidationResult`, `validate` | `ontology.loader`, `schemas.ir`, `schemas.packet` | `experiments.x3_mllm`, `pipeline.execute` |

## 5. Thí nghiệm → module

| Thí nghiệm | Script | Dùng module |
| --- | --- | --- |
| x1_detector | [run.py](../experiments/x1_detector/run.py) | `utils.config`, `utils.rundir` |
| x2_ocr | [run.py](../experiments/x2_ocr/run.py) | `eval.metrics`, `perception.ocr`, `perception.ocr_grammar`, `utils.config`, `utils.jsonl`, `utils.rundir` |
| x3_mllm | [run.py](../experiments/x3_mllm/run.py) | `eval.metrics`, `mllm.client`, `mllm.parse`, `mllm.prompts`, `ontology.loader`, `packet.builder`, `schemas.ir`, `schemas.packet`, `utils.config`, `utils.jsonl`, `utils.rundir`, `validator.validate` |
| x4_ego_s | [run.py](../experiments/x4_ego_s/run.py) | `geometry.ego_s`, `utils.config`, `utils.rundir` |
| x5_events | [run.py](../experiments/x5_events/run.py) | `eval.metrics`, `events.intersection`, `utils.config`, `utils.rundir` |
| x6_zone | [run.py](../experiments/x6_zone/run.py) | `eval.zone_match`, `utils.config`, `utils.jsonl`, `utils.rundir` |

## 6. Stage

| Stage | Module | Input | Output | Config | Người | Thí nghiệm | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `detect_track` v0.3 | `verdict.perception.detect_track` | `clip/`, `checkpoints/e1_yolo26m_best.pt` | `tracks.jsonl`, `source.json` | `detect_track` | B | X1 | ready-gpu |
| `supp_candidates` v0.2 | `verdict.perception.supp_candidates` | `clip/`, `tracks.jsonl` | `supp_candidates.jsonl` | `supp_candidates` | B | X2 | ready |
| `crop_select` v0.2 | `verdict.perception.crop_select` | `clip/`, `tracks.jsonl`, `supp_candidates.jsonl` | `crops/`, `crops.jsonl` | `crop_select` | B | X1 | ready |
| `grouping` v0.1 | `verdict.perception.grouping` | `tracks.jsonl`, `supp_candidates.jsonl` | `sign_groups.jsonl` | `grouping` | B | X2 | ready |
| `prelabel` v0.1 | `verdict.perception.prelabel` | `clip/`, `tracks.jsonl`, `supp_candidates.jsonl` | `prelabel.json`, `results/prelabel/` | `prelabel` | B | I3 | ready |
| `ocr` v0.1 | `verdict.perception.ocr` | `crops.jsonl`, `sign_groups.jsonl` | `ocr.jsonl` | `ocr` | B | X2 | ready-gpu |
| `ego_s` v0.1 | `verdict.geometry.ego_s` | `clip/`, `source.json` | `ego_s.csv` | `ego_s` | B | X4 | partial |
| `events` v0.2 | `verdict.events.collect` | `tracks.jsonl`, `ego_s.csv`, `ontology/build/class_map.csv` | `events.jsonl` | `events` | B | X5 | partial |
| `scene_graph` v0.2 | `verdict.scene.graph` | `tracks.jsonl`, `supp_candidates.jsonl`, `crops.jsonl`, `sign_groups.jsonl`, `ocr.jsonl`, `events.jsonl`, `ego_s.csv` | `scene_graph.json` | `packet` | B | X3 | ready |
| `packet` v0.2 | `verdict.packet.builder` | `scene_graph.json`, `ontology/build/` | `packets/<variant>.jsonl` | `packet` | B | X3 | ready |
| `mllm` v0.1 | `verdict.mllm.client` | `packets/<variant>.jsonl`, `ontology/build/output_schema.json` | `ir_raw.jsonl` | `mllm` | B | X3 | ready-gpu |
| `validate` v0.1 | `verdict.validator.validate` | `ir_raw.jsonl`, `packets/<variant>.jsonl`, `ontology/build/` | `ir.jsonl`, `validation.jsonl` | `reasoning` | B | X3 | ready |
| `reason` v0.2 | `verdict.reasoning.asp_runner` | `ir.jsonl`, `validation.jsonl`, `packets/<variant>.jsonl`, `asp/zone.lp`, `asp/priority.lp`, `ontology/build/facts.lp` | `zones.jsonl` | `reasoning` | A+B | X6 | ready |
