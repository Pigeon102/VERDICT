"""Run the M1 pipeline stage by stage on one clip.

    python -m verdict.pipeline.run --clip data/01_videos/<clip_id>/video.mp4 \
        --experiment configs/experiments/x3_mllm.yaml --until packet

M1 skeleton: the runner resolves config, work dir and cache keys and prints
the plan; each stage's `execute` hook is filled in as the stage becomes ready
(see `status` in verdict.pipeline.stages).
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional

from verdict.pipeline.stages import BY_NAME, STAGES, Stage
from verdict.utils.cache import is_cached, stage_key
from verdict.utils.config import pipeline_config, project_paths


def plan(until: Optional[str] = None, only: Optional[List[str]] = None) -> List[Stage]:
    stages = list(STAGES)
    if until:
        idx = [s.name for s in stages].index(until)
        stages = stages[: idx + 1]
    if only:
        stages = [BY_NAME[n] for n in only]
    return stages


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clip", required=True, help="path to the clip video")
    ap.add_argument("--experiment", default=None, help="experiment yaml overriding configs/pipeline.yaml")
    ap.add_argument("--work", default=None, help="work dir (default: results/work/<clip id>)")
    ap.add_argument("--until", default=None, choices=[s.name for s in STAGES])
    ap.add_argument("--only", nargs="*", default=None, choices=[s.name for s in STAGES])
    args = ap.parse_args()

    cfg = pipeline_config(args.experiment)
    paths = project_paths()
    clip = Path(args.clip)
    work = Path(args.work) if args.work else paths["results"] / "work" / clip.parent.name
    for st in plan(args.until, args.only):
        inputs = [work / i for i in st.inputs if not i.endswith("/")]
        key = stage_key(st.name, st.version, cfg.get(st.config, {}), inputs)
        state = "cached" if is_cached(work / f".{st.name}", key) else st.status
        print(f"{st.name:13s} [{st.owner:3s} {st.experiment}] key={key} -> {state}")


if __name__ == "__main__":
    main()
