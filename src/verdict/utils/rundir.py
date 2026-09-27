"""Create results/<exp>/<run>/ with the exact config and git commit of a run.

Every experiment script starts with `start_run(...)`, so any number in the
report can be traced back to its config and code version.
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Any, Dict, Optional, Union

import yaml

from verdict.utils.config import REPO_ROOT, project_paths

PathLike = Union[str, Path]


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT, capture_output=True, text=True).stdout
        return out.stdout.strip() + ("-dirty" if dirty.strip() else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def start_run(experiment: str, config: Dict[str, Any], run_name: Optional[str] = None,
              results_root: Optional[PathLike] = None) -> Path:
    root = Path(results_root) if results_root else project_paths()["results"]
    run = root / experiment / (run_name or time.strftime("%Y%m%d-%H%M%S"))
    run.mkdir(parents=True, exist_ok=True)
    (run / "config.yaml").write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    (run / "commit.txt").write_text(git_commit() + "\n", encoding="utf-8")
    return run
