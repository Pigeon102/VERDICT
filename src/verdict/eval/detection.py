"""Detection metrics (X1) via the shared E1 script.

E1 and E2 numbers were computed with traffic-sign-dath-backup/scripts/compute_metrics.py
(mAP50, mAP50:95, P/R/F1 at best-F1 threshold, small-object recall, latency).
Every new detector run must use the same script so results stay comparable,
so this module calls it instead of re-implementing COCO evaluation.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Optional, Union

from verdict.utils.config import REPO_ROOT

PathLike = Union[str, Path]
LEGACY = REPO_ROOT / "traffic-sign-dath-backup" / "scripts" / "compute_metrics.py"


def compute(gt: PathLike, pred: PathLike, out: PathLike, model_name: str,
            times_json: Optional[PathLike] = None) -> Path:
    cmd = [sys.executable, str(LEGACY), "--gt", str(gt), "--pred", str(pred),
           "--out", str(out), "--model-name", model_name]
    if times_json:
        cmd += ["--times-json", str(times_json)]
    subprocess.run(cmd, check=True)
    return Path(out)
