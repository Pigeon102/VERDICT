"""Turn a RoadBuddy download into pipeline clip folders.

Two sources are supported:

  1. Original videos (30 fps, 5-15 s; preferred: tracking works, supplementary signs stay visible)
         python scripts/prepare_roadbuddy.py --videos-root /path/to/roadbuddy
         python scripts/prepare_roadbuddy.py --videos-root /path/to/roadbuddy \\
             --scope-manifest results/scope_filter_roadbuddy/scope_video_manifest.json   # in-scope only
     expects <root>/train/videos/*.mp4 and <root>/public_test/videos/*.mp4 (the layout used by
     scripts/scope_filter_roadbuddy.py) and writes
         data/01_videos/rbv_<split>_<stem>/video.mp4    symlink (or copy with --copy)
         data/01_videos/rbv_<split>_<stem>/meta.json    source path, matched scope codes

  2. HF frames (OpenHay/zalo-ai-2025-training-data-v2: 7 sampled frames per clip, downloaded by
     scripts/download_public_data.py)
         python scripts/prepare_roadbuddy.py --split train --limit 50
     frames named {video_id}_{clip_info}_frame_{n}.jpg become
         data/01_videos/rb_<split>_<clip_key>/frames/000.jpg ...
         data/01_videos/rb_<split>_<clip_key>/meta.json  frame names + ids of the QA samples using the clip

Plus one index per source and split: data/01_videos/roadbuddy_{videos,frames}_<split>_index.csv.
Question/answer text is never copied (RoadBuddy is CC-BY-NC-4.0: research use only, no
redistribution, never a VERDICT test set); meta.json keeps sample ids to look them up.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.utils.config import project_paths  # noqa: E402

FRAME_RE = re.compile(r"^(?P<key>.+)_frame_(?P<n>\d+)\.(jpg|jpeg|png)$", re.IGNORECASE)


def safe(name: str) -> str:
    return re.sub(r"[^0-9A-Za-z_.-]", "_", name)


def samples_by_clip(split_dir: Path) -> dict:
    """clip_key -> ids of the QA samples that use the clip (no question text is copied)."""
    out = defaultdict(list)
    for jf in split_dir.glob("*.json"):
        if jf.name == "manifest.json":
            continue
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        for item in data if isinstance(data, list) else []:
            imgs = item.get("image") or item.get("images") or item.get("frames") or []
            keys = {m.group("key") for m in (FRAME_RE.match(Path(i).name) for i in imgs) if m}
            for k in keys:
                out[k].append(item.get("id"))
    return out


def link(src: Path, dst: Path, copy: bool) -> None:
    if dst.exists() or dst.is_symlink():
        return
    if not copy:
        try:
            os.symlink(src.resolve(), dst)
            return
        except OSError:
            pass            # Windows without symlink rights -> copy
    shutil.copy2(src, dst)


def prepare(split: str, raw: Path, out_root: Path, limit, copy: bool) -> int:
    split_dir = raw / f"roadbuddy_{split}"
    frames = list(split_dir.rglob("*_frame_*.*"))
    if not frames:
        print(f"  no frames under {split_dir} (run scripts/download_public_data.py first)")
        return 0
    clips = defaultdict(list)
    for f in frames:
        m = FRAME_RE.match(f.name)
        if m:
            clips[m.group("key")].append((int(m.group("n")), f))
    qs = samples_by_clip(split_dir)
    rows = []
    for key in sorted(clips)[:limit]:
        cid = f"rb_{split}_{safe(key)}"
        fdir = out_root / cid / "frames"
        fdir.mkdir(parents=True, exist_ok=True)
        for rank, (n, f) in enumerate(sorted(clips[key])):
            link(f, fdir / f"{rank:03d}{f.suffix.lower()}", copy)
        meta = {"clip_id": cid, "source": "RoadBuddy", "split": split, "key": key,
                "frames": [f.name for _, f in sorted(clips[key])], "license": "CC-BY-NC-4.0",
                "sample_ids": qs.get(key, [])}
        (out_root / cid / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        rows.append([cid, key, len(clips[key]), len(meta["sample_ids"])])
    with (out_root / f"roadbuddy_frames_{split}_index.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["clip_id", "key", "num_frames", "num_samples"])
        w.writerows(rows)
    return len(rows)


VIDEO_SPLITS = {"train": "train/videos", "test": "public_test/videos"}


def prepare_videos(split: str, videos_root: Path, out_root: Path, limit, copy: bool, scope: dict) -> int:
    folder = videos_root / VIDEO_SPLITS[split]
    videos = sorted(folder.glob("*.mp4"))
    if not videos:
        print(f"  no videos in {folder}")
        return 0
    if scope:
        videos = [v for v in videos if f"{VIDEO_SPLITS[split]}/{v.name}" in scope]
    rows = []
    for v in videos[:limit]:
        cid = f"rbv_{split}_{safe(v.stem)}"
        d = out_root / cid
        d.mkdir(parents=True, exist_ok=True)
        link(v, d / "video.mp4", copy)
        rel = f"{VIDEO_SPLITS[split]}/{v.name}"
        info = scope.get(rel, {})
        meta = {"clip_id": cid, "source": "RoadBuddy (original video)", "split": split, "video_path": rel,
                "license": "CC-BY-NC-4.0", "matched_codes": info.get("matched_codes", []),
                "scope_best_conf": info.get("best_conf")}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        rows.append([cid, rel, " ".join(meta["matched_codes"])])
    with (out_root / f"roadbuddy_videos_{split}_index.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["clip_id", "video_path", "matched_codes"])
        w.writerows(rows)
    return len(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", nargs="*", default=["train", "test"], choices=["train", "test"])
    ap.add_argument("--limit", type=int, default=None, help="at most N clips per split")
    ap.add_argument("--copy", action="store_true", help="copy files instead of symlinking")
    ap.add_argument("--videos-root", default=None,
                    help="folder with train/videos and public_test/videos (original videos)")
    ap.add_argument("--scope-manifest", default=None, help="scope_video_manifest.json: keep in-scope videos only")
    args = ap.parse_args()
    data = project_paths()["data"]
    out_root = data / "01_videos"
    out_root.mkdir(parents=True, exist_ok=True)
    scope = {}
    if args.scope_manifest:
        scope = {r["video_path"]: r for r in json.loads(Path(args.scope_manifest).read_text(encoding="utf-8"))}
    for split in args.split:
        if args.videos_root:
            n = prepare_videos(split, Path(args.videos_root), out_root, args.limit, args.copy, scope)
            print(f"{split}: {n} videos -> {out_root}/rbv_{split}_*")
        else:
            n = prepare(split, data / "00_raw", out_root, args.limit, args.copy)
            print(f"{split}: {n} clips -> {out_root}/rb_{split}_*")


if __name__ == "__main__":
    main()
