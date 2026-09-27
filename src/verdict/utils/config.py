"""Load YAML configs and resolve project paths (never hard-code paths in code)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional, Union

import yaml

PathLike = Union[str, Path]

# Repo root = three levels above this file: src/verdict/utils/config.py
REPO_ROOT = Path(__file__).resolve().parents[3]


def load_yaml(path: PathLike) -> Dict[str, Any]:
    with Path(path).open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


# Versioned with the code: always inside the repo, whatever VERDICT_ROOT says.
IN_REPO = ("ontology", "ontology_build", "asp")


def project_paths(paths_yaml: Optional[PathLike] = None) -> Dict[str, Path]:
    """Absolute paths from configs/paths.yaml.

    VERDICT_ROOT overrides `root`, which moves data/results/checkpoints/cache (e.g. to a big disk);
    ontology/ and asp/ stay in the repo.
    """
    cfg = load_yaml(paths_yaml or REPO_ROOT / "configs" / "paths.yaml")
    root = Path(os.environ.get("VERDICT_ROOT", cfg.get("root", ".")))
    if not root.is_absolute():
        root = (REPO_ROOT / root).resolve()
    out = {"root": root}
    for k, v in cfg.items():
        if k != "root" and isinstance(v, str):
            out[k] = (REPO_ROOT if k in IN_REPO else root) / v
    return out


def pipeline_config(experiment_yaml: Optional[PathLike] = None) -> Dict[str, Any]:
    """configs/pipeline.yaml, optionally overridden by an experiment config."""
    cfg = load_yaml(REPO_ROOT / "configs" / "pipeline.yaml")
    if experiment_yaml:
        cfg = deep_merge(cfg, load_yaml(experiment_yaml))
    return cfg
