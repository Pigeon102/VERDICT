"""Registry of M1 pipeline stages: the single source of truth for the data flow.

Each stage reads files from the clip work dir and writes new ones. A stage is
re-run only if its cache key changes (verdict.utils.cache): stage name +
version + its config block + fingerprints of its inputs.

scripts/gen_codegraph.py reads STAGES to draw the data-flow graph in
docs/codegraph.generated.md, so keep inputs/outputs accurate.
Bump `version` whenever the stage's code changes its output.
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
    experiment: str             # X1..X6
    status: str = "todo"        # todo | stub | ready


STAGES: List[Stage] = [
    Stage("detect_track", "0.1", "verdict.perception.detect_track",
          ("video.mp4", "checkpoints/e1_yolo26m_best.pt"), ("tracks.jsonl",), "detect_track", "B", "X1", "stub"),
    Stage("crop_select", "0.1", "verdict.perception.crop_select",
          ("video.mp4", "tracks.jsonl"), ("crops/", "tracks.jsonl"), "crop_select", "B", "X1", "ready"),
    Stage("grouping", "0.1", "verdict.perception.grouping",
          ("tracks.jsonl",), ("sign_groups.jsonl",), "grouping", "B", "X2", "ready"),
    Stage("ocr", "0.1", "verdict.perception.ocr",
          ("crops/", "sign_groups.jsonl"), ("ocr.jsonl",), "ocr", "B", "X2", "stub"),
    Stage("ego_s", "0.1", "verdict.geometry.ego_s",
          ("video.mp4",), ("ego_s.csv",), "ego_s", "B", "X4", "stub"),
    Stage("events", "0.1", "verdict.events.collect",
          ("video.mp4", "tracks.jsonl", "ego_s.csv", "ontology/build/class_map.csv"), ("events.jsonl",),
          "events", "B", "X5", "stub"),
    Stage("scene_graph", "0.1", "verdict.scene.graph",
          ("tracks.jsonl", "sign_groups.jsonl", "ocr.jsonl", "events.jsonl", "ego_s.csv"), ("scene_graph.json",),
          "packet", "B", "X3", "ready"),
    Stage("packet", "0.1", "verdict.packet.builder",
          ("scene_graph.json", "ontology/build/"), ("packets/<variant>.jsonl",), "packet", "B", "X3", "ready"),
    Stage("mllm", "0.1", "verdict.mllm.client",
          ("packets/<variant>.jsonl", "ontology/build/output_schema.json"), ("ir_raw.jsonl",), "mllm", "B", "X3", "stub"),
    Stage("validate", "0.1", "verdict.validator.validate",
          ("ir_raw.jsonl", "packets/<variant>.jsonl", "ontology/build/"), ("ir.jsonl", "validation.jsonl"),
          "reasoning", "B", "X3", "ready"),
    Stage("reason", "0.1", "verdict.reasoning.asp_runner",
          ("ir.jsonl", "packets/<variant>.jsonl", "asp/zone.lp", "ontology/build/facts.lp"), ("zones.jsonl",),
          "reasoning", "A+B", "X6", "ready"),
]

BY_NAME: Dict[str, Stage] = {s.name: s for s in STAGES}


def producers() -> Dict[str, str]:
    """Output file -> the stage that writes it (first writer wins)."""
    out: Dict[str, str] = {}
    for s in STAGES:
        for o in s.outputs:
            out.setdefault(o, s.name)
    return out
