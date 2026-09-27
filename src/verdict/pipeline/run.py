"""Run pipeline stages on one clip or on every clip of a folder.

    # one clip, stages up to the evidence packets
    verdict-run --clip data/01_videos/rb_0001 --preset packets --experiment configs/experiments/smoke_roadbuddy.yaml

    # every RoadBuddy clip -> YOLO pre-labels for Person A
    verdict-run --clips-dir data/01_videos --glob "rb_*" --preset prelabel --prelabel-dir results/prelabel/roadbuddy_v1

    # only show what would run
    verdict-run --clip data/01_videos/rb_0001 --preset full --dry-run

Work files go to results/work/<clip_id>/. A stage whose cache key is unchanged
is skipped (use --force to re-run). In batch mode a failing clip is logged and
the run moves on; the summary at the end lists failures.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path
from typing import Dict, List, Optional

from verdict.pipeline.stages import BY_NAME, PRESETS, STAGES, Stage
from verdict.utils.cache import is_cached, mark_done, stage_key
from verdict.utils.config import REPO_ROOT, pipeline_config, project_paths


def plan(until: Optional[str] = None, only: Optional[List[str]] = None, preset: Optional[str] = None,
         with_: Optional[List[str]] = None) -> List[Stage]:
    if only:
        return [BY_NAME[n] for n in only]
    names = PRESETS[preset] if preset else [s.name for s in STAGES if not s.optional]
    names = set(names) | set(with_ or [])
    stages = [s for s in STAGES if s.name in names]
    if until:
        order = [s.name for s in STAGES]
        stages = [s for s in stages if order.index(s.name) <= order.index(until)]
    return stages


def resolve_input(name: str, clip: Path, work: Path, paths: Dict[str, Path], variant: str) -> Path:
    if name == "clip/":
        return clip
    if name.startswith(("checkpoints/", "ontology/", "asp/")):
        return paths["root"] / name if not name.startswith("asp/") else REPO_ROOT / name
    return work / name.replace("<variant>", variant)


def stage_config(st: Stage, cfg: Dict) -> Dict:
    block = dict(cfg.get(st.config, {}))
    if st.name in ("packet", "mllm", "validate", "reason"):
        block["_variant"] = cfg["packet"]["variant"]     # variant changes their files
    return block


def run_clip(clip: Path, cfg: Dict, paths: Dict[str, Path], stages: List[Stage], force: bool = False,
             dry_run: bool = False, prelabel_dir: Optional[Path] = None, work_root: Optional[Path] = None) -> Dict:
    from verdict.pipeline.execute import EXECUTORS, Context

    work = (work_root or paths["results"] / "work") / (clip.stem if clip.is_file() else clip.name)
    work.mkdir(parents=True, exist_ok=True)
    ctx = Context(clip=clip, work=work, cfg=cfg, paths=paths, prelabel_dir=prelabel_dir)
    variant = cfg["packet"]["variant"]
    report = {"clip": ctx.clip_id, "stages": {}}
    for st in stages:
        inputs = [resolve_input(i, clip, work, paths, variant) for i in st.inputs]
        key = stage_key(st.name, st.version, stage_config(st, cfg), inputs)
        marker = work / ".stages" / st.name
        if not force and is_cached(marker, key):
            report["stages"][st.name] = "cached"
            continue
        if dry_run:
            report["stages"][st.name] = f"would run ({st.status})"
            continue
        t0 = time.time()
        EXECUTORS[st.name](ctx)
        mark_done(marker, key)
        report["stages"][st.name] = f"ok {time.time() - t0:.1f}s"
    return report


def list_clips(clips_dir: Path, glob: str) -> List[Path]:
    return sorted(p for p in clips_dir.glob(glob) if p.is_dir() or p.suffix.lower() in (".mp4", ".avi", ".mov", ".mkv"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--clip", help="clip dir (video.mp4 or frames/), a video file, or a frame dir")
    src.add_argument("--clips-dir", help="run every clip found in this folder")
    ap.add_argument("--glob", default="*", help="clip name pattern inside --clips-dir")
    ap.add_argument("--limit", type=int, default=None, help="at most N clips")
    ap.add_argument("--experiment", default=None, help="experiment yaml overriding configs/pipeline.yaml")
    ap.add_argument("--preset", choices=sorted(PRESETS), default=None)
    ap.add_argument("--until", default=None, choices=[s.name for s in STAGES])
    ap.add_argument("--only", nargs="*", default=None, choices=[s.name for s in STAGES])
    ap.add_argument("--with", dest="with_", nargs="*", default=None, choices=[s.name for s in STAGES],
                    help="add optional stages (ocr, prelabel)")
    ap.add_argument("--variant", default=None, help="override packet.variant (I0..I4, I4-oracle)")
    ap.add_argument("--model", default=None, help="override mllm.model")
    ap.add_argument("--endpoint", default=None, help="override mllm.endpoint")
    ap.add_argument("--prelabel-dir", default=None)
    ap.add_argument("--work-root", default=None, help="default: results/work")
    ap.add_argument("--force", action="store_true", help="ignore the cache")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = pipeline_config(args.experiment)
    if args.variant:
        cfg["packet"]["variant"] = args.variant
    if args.model:
        cfg["mllm"]["model"] = args.model
    if args.endpoint:
        cfg["mllm"]["endpoint"] = args.endpoint
    paths = project_paths()
    stages = plan(args.until, args.only, args.preset, args.with_)
    clips = [Path(args.clip)] if args.clip else list_clips(Path(args.clips_dir), args.glob)[: args.limit]
    if not clips:
        raise SystemExit(f"no clips found in {args.clips_dir} matching {args.glob!r}")
    prelabel_dir = Path(args.prelabel_dir) if args.prelabel_dir else None
    work_root = Path(args.work_root) if args.work_root else None

    print(f"{len(clips)} clip(s); stages: {', '.join(s.name for s in stages)}")
    failures = []
    for i, clip in enumerate(clips, 1):
        try:
            rep = run_clip(clip, cfg, paths, stages, args.force, args.dry_run, prelabel_dir, work_root)
            print(f"[{i}/{len(clips)}] {rep['clip']}: " + ", ".join(f"{k}={v}" for k, v in rep["stages"].items()))
        except Exception as e:  # noqa: BLE001 - batch mode keeps going
            failures.append({"clip": str(clip), "error": f"{type(e).__name__}: {e}"})
            print(f"[{i}/{len(clips)}] {clip.name}: FAILED {type(e).__name__}: {e}")
            if len(clips) == 1:
                traceback.print_exc()
    if failures:
        out = (work_root or paths["results"] / "work") / "failures.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(failures, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{len(failures)} clip(s) failed -> {out}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
