"""Registry of M1 pipeline stages: the single source of truth for the data flow.

Each stage reads files from the clip work dir (results/work/<clip_id>/) and
writes new ones; `clip/` is the clip itself (video.mp4 or frames/). A stage is
re-run only if its cache key changes (verdict.utils.cache): stage name +
version + its config block + fingerprints of its inputs. The implementation of
each stage is verdict.pipeline.execute.EXECUTORS[name].

scripts/gen_codegraph.py reads STAGES to draw the data-flow graph in
docs/codegraph.generated.md, so keep inputs/outputs accurate.
Bump `version` whenever the stage's code changes its output.

status:
    ready      runs and is unit tested
    ready-gpu  runs, needs a GPU / model / server; checked by real runs, not unit tests
    partial    runs with a baseline only (the real method is still TODO)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Stage:
    name: str
    version: str
    module: str                 # implementing module in verdict.*
    inputs: Tuple[str, ...]     # file names in the clip work dir (or external artefacts)
    outputs: Tuple[str, ...]
    config: str                 # block in configs/pipeline.yaml
    owner: str                  # A | B
    experiment: str             # X1..X6, or I3 for the A<-B pre-label interface
    status: str = "ready"
    optional: bool = False      # skipped unless asked for (--only / --with)


STAGES: List[Stage] = [
    Stage("detect_track", "0.3", "verdict.perception.detect_track",
          ("clip/", "checkpoints/e1_yolo26m_best.pt"), ("tracks.jsonl", "source.json"), "detect_track", "B", "X1",
          "ready-gpu"),
    Stage("supp_candidates", "0.2", "verdict.perception.supp_candidates",
          ("clip/", "tracks.jsonl"), ("supp_candidates.jsonl",), "supp_candidates", "B", "X2"),
    Stage("crop_select", "0.2", "verdict.perception.crop_select",
          ("clip/", "tracks.jsonl", "supp_candidates.jsonl"), ("crops/", "crops.jsonl"), "crop_select", "B", "X1"),
    Stage("grouping", "0.1", "verdict.perception.grouping",
          ("tracks.jsonl", "supp_candidates.jsonl"), ("sign_groups.jsonl",), "grouping", "B", "X2"),
    Stage("prelabel", "0.1", "verdict.perception.prelabel",
          ("clip/", "tracks.jsonl", "supp_candidates.jsonl"), ("prelabel.json", "results/prelabel/"),
          "prelabel", "B", "I3", optional=True),
    Stage("ocr", "0.1", "verdict.perception.ocr",
          ("crops.jsonl", "sign_groups.jsonl"), ("ocr.jsonl",), "ocr", "B", "X2", "ready-gpu", optional=True),
    Stage("ego_s", "0.1", "verdict.geometry.ego_s",
          ("clip/", "source.json"), ("ego_s.csv",), "ego_s", "B", "X4", "partial"),
    Stage("events", "0.2", "verdict.events.collect",
          ("tracks.jsonl", "ego_s.csv", "ontology/build/class_map.csv"), ("events.jsonl",),
          "events", "B", "X5", "partial"),
    Stage("scene_graph", "0.2", "verdict.scene.graph",
          ("tracks.jsonl", "supp_candidates.jsonl", "crops.jsonl", "sign_groups.jsonl", "ocr.jsonl",
           "events.jsonl", "ego_s.csv"), ("scene_graph.json",), "packet", "B", "X3"),
    Stage("packet", "0.2", "verdict.packet.builder",
          ("scene_graph.json", "ontology/build/"), ("packets/<variant>.jsonl",), "packet", "B", "X3"),
    Stage("mllm", "0.1", "verdict.mllm.client",
          ("packets/<variant>.jsonl", "ontology/build/output_schema.json"), ("ir_raw.jsonl",), "mllm", "B", "X3",
          "ready-gpu"),
    Stage("validate", "0.1", "verdict.validator.validate",
          ("ir_raw.jsonl", "packets/<variant>.jsonl", "ontology/build/"), ("ir.jsonl", "validation.jsonl"),
          "reasoning", "B", "X3"),
    Stage("reason", "0.2", "verdict.reasoning.asp_runner",
          ("ir.jsonl", "validation.jsonl", "packets/<variant>.jsonl", "asp/zone.lp", "asp/priority.lp",
           "ontology/build/facts.lp"), ("zones.jsonl",),
          "reasoning", "A+B", "X6"),
]

BY_NAME: Dict[str, Stage] = {s.name: s for s in STAGES}

# Named groups of stages for common jobs (verdict-run --preset).
PRESETS: Dict[str, List[str]] = {
    "perception": ["detect_track", "supp_candidates", "crop_select", "grouping"],
    "prelabel": ["detect_track", "supp_candidates", "crop_select", "grouping", "prelabel"],
    "packets": ["detect_track", "supp_candidates", "crop_select", "grouping", "ego_s", "events",
                "scene_graph", "packet"],
    "full": [s.name for s in STAGES if not s.optional],
}


def producers() -> Dict[str, str]:
    """Output file -> the stage that writes it (first writer wins)."""
    out: Dict[str, str] = {}
    for s in STAGES:
        for o in s.outputs:
            out.setdefault(o, s.name)
    return out
