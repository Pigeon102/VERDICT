"""Export pre-labels for Person A (interface I3) in YOLO format.

    <out>/images/<clip>_<frame>.jpg
    <out>/labels/<clip>_<frame>.txt      class cx cy w h (normalised)
    <out>/classes.txt                    one class name per line (index = class id)
    <out>/summary.csv                    clip, frame, class, conf, box

YOLO format imports into CVAT, Label Studio and Roboflow. Class names are the
detector classes plus `supplement_candidate`; A corrects boxes and replaces
`supplement_candidate` with the real S.5xx code. Only for train/dev clips,
never for test clips.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple, Union

import numpy as np

from verdict.schemas.io import BBox, Track

PathLike = Union[str, Path]


def yolo_line(cls_id: int, b: BBox, w: int, h: int) -> str:
    return f"{cls_id} {(b.x1 + b.x2) / 2 / w:.6f} {(b.y1 + b.y2) / 2 / h:.6f} {b.width / w:.6f} {b.height / h:.6f}"


def pick_frames(tracks: List[Track], max_frames: int) -> Set[int]:
    """Frames with at least one box, thinned uniformly to at most max_frames."""
    fr = sorted({f for t in tracks for f in t.frames})
    if max_frames <= 0 or len(fr) <= max_frames:
        return set(fr)
    step = len(fr) / max_frames
    return {fr[int(i * step)] for i in range(max_frames)}


def load_classes(out_dir: PathLike, base: List[str]) -> List[str]:
    f = Path(out_dir) / "classes.txt"
    if f.exists():
        return [c for c in f.read_text(encoding="utf-8").splitlines() if c]
    return list(base)


def export(clip_id: str, tracks: List[Track], frames: Iterable[Tuple[int, np.ndarray]], out_dir: PathLike,
           classes: List[str]) -> int:
    """Append this clip to a YOLO pre-label folder (streams frames). Returns the number of boxes written.

    `classes` is extended in place with names not seen before and saved to classes.txt.
    """
    import cv2

    out = Path(out_dir)
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "labels").mkdir(parents=True, exist_ok=True)
    index = {c: i for i, c in enumerate(classes)}
    by_frame: Dict[int, List[Tuple[Track, BBox]]] = defaultdict(list)
    for t in tracks:
        if t.top_class not in index:
            index[t.top_class] = len(classes)
            classes.append(t.top_class)
        for f, b in zip(t.frames, t.boxes):
            by_frame[f].append((t, b))
    rows = []
    for f, img in frames:
        items = by_frame.get(f)
        if not items:
            continue
        h, w = img.shape[:2]
        stem = f"{clip_id}_{f:06d}"
        cv2.imwrite(str(out / "images" / f"{stem}.jpg"), img)
        lines = [yolo_line(index[t.top_class], b, w, h) for t, b in items]
        (out / "labels" / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        for t, b in items:
            conf = t.cls_topk[0][1] if t.cls_topk else 0.0
            rows.append([clip_id, f, t.top_class, f"{conf:.3f}", f"{b.x1:.0f}", f"{b.y1:.0f}", f"{b.x2:.0f}", f"{b.y2:.0f}"])
    (out / "classes.txt").write_text("\n".join(classes) + "\n", encoding="utf-8")
    summary = out / "summary.csv"
    new = not summary.exists()
    with summary.open("a", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        if new:
            wr.writerow(["clip", "frame", "class", "conf", "x1", "y1", "x2", "y2"])
        wr.writerows(rows)
    return len(rows)
