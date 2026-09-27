"""Read the frames of a clip, whatever its source.

A clip directory (data/01_videos/<clip_id>/) holds either
    video.mp4 (or any *.mp4/*.avi/*.mov)   own dashcam D7
    frames/*.jpg|png                       RoadBuddy (7 sampled frames per clip)
Frame index = position in the video, or in the sorted frame list.
OpenCV is imported lazily (train env); tests use frame folders.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Iterator, Optional, Set, Tuple, Union

import numpy as np

PathLike = Union[str, Path]
VIDEO_EXT = (".mp4", ".avi", ".mov", ".mkv")
IMAGE_EXT = (".jpg", ".jpeg", ".png")


def _natural_key(p: Path):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name)]


def resolve_source(clip: PathLike) -> Path:
    """Clip dir, video file or frame dir -> the video file or the frame dir."""
    p = Path(clip)
    if p.is_file():
        return p
    if (p / "frames").is_dir():
        return p / "frames"
    videos = sorted(f for f in p.glob("*") if f.suffix.lower() in VIDEO_EXT)
    if videos:
        return videos[0]
    if any(f.suffix.lower() in IMAGE_EXT for f in p.glob("*")):
        return p
    raise FileNotFoundError(f"no video or frames/ in {p}")


def frame_files(frame_dir: PathLike) -> list:
    return sorted((f for f in Path(frame_dir).iterdir() if f.suffix.lower() in IMAGE_EXT), key=_natural_key)


def fps_of(source: PathLike, default: float = 30.0) -> float:
    src = Path(source)
    if src.is_dir():
        return default
    import cv2

    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or default
    cap.release()
    return float(fps)


def iter_frames(source: PathLike, stride: int = 1, wanted: Optional[Set[int]] = None) -> Iterator[Tuple[int, np.ndarray]]:
    """Yield (frame_index, BGR image). `wanted` restricts to those indices (and stops after the last)."""
    import cv2

    src = Path(source)
    last = max(wanted) if wanted else None
    if src.is_dir():
        for i, f in enumerate(frame_files(src)):
            if last is not None and i > last:
                return
            if i % stride or (wanted is not None and i not in wanted):
                continue
            img = cv2.imread(str(f))
            if img is not None:
                yield i, img
        return
    cap = cv2.VideoCapture(str(src))
    i = 0
    try:
        while True:
            if last is not None and i > last:
                return
            ok = cap.grab()
            if not ok:
                return
            if i % stride == 0 and (wanted is None or i in wanted):
                ok, img = cap.retrieve()
                if ok:
                    yield i, img
            i += 1
    finally:
        cap.release()


def num_frames(source: PathLike) -> int:
    src = Path(source)
    if src.is_dir():
        return len(frame_files(src))
    import cv2

    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return n


def crop(img: np.ndarray, box: Iterable[float], pad: float = 0.1) -> np.ndarray:
    """Crop with relative padding, clipped to the image."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    H, W = img.shape[:2]
    xa, ya = max(0, int(x1 - pad * w)), max(0, int(y1 - pad * h))
    xb, yb = min(W, int(x2 + pad * w)), min(H, int(y2 + pad * h))
    return img[ya:yb, xa:xb]
