"""Detector + tracker: clip frames -> tracks.jsonl.

Wraps ultralytics (YOLO26-M from E1, ByteTrack), called frame by frame with
persist=True so the same code handles a video and a folder of frames
(RoadBuddy: 7 sparse frames per clip, where most tracks will be 1-2 frames).
Needs the `train` extra and a GPU for real clips; not run by the unit tests.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Union

from verdict.perception.frames import iter_frames
from verdict.schemas.io import BBox, Track

PathLike = Union[str, Path]


def aggregate(frames: Dict[int, List[int]], boxes: Dict[int, List[BBox]],
              cls_conf: Dict[int, Dict[str, List[float]]], supplement_classes: Set[str],
              top_k: int = 5) -> List[Track]:
    """Per-track detections -> Track records (class scores averaged over the track's frames)."""
    tracks = []
    for tid in sorted(frames):
        n = len(frames[tid])
        topk = sorted(((c, sum(v) / n) for c, v in cls_conf[tid].items()), key=lambda x: -x[1])[:top_k]
        tracks.append(Track(tid, [(c, round(p, 4)) for c, p in topk], frames[tid], boxes[tid],
                            is_supplement=bool(topk) and topk[0][0] in supplement_classes))
    return tracks


def _center(b: BBox):
    return (b.x1 + b.x2) / 2, (b.y1 + b.y2) / 2


def _merge(a: Track, b: Track) -> Track:
    na, nb = len(a.frames), len(b.frames)
    scores: Dict[str, float] = defaultdict(float)
    for c, p in a.cls_topk:
        scores[c] += p * na
    for c, p in b.cls_topk:
        scores[c] += p * nb
    topk = sorted(((c, round(v / (na + nb), 4)) for c, v in scores.items()), key=lambda x: -x[1])[:5]
    return Track(a.track_id, topk, a.frames + b.frames, a.boxes + b.boxes, is_supplement=a.is_supplement)


def relink(tracks: List[Track], frame_width: float, max_gap: int = 2, max_dist: float = 0.25) -> List[Track]:
    """Join tracks the tracker split: same top class, next one starts <= max_gap frames after the
    previous ends, and its first box centre lies within max_dist x frame width of the last box.

    Needed for sparse frames (RoadBuddy: ~1.5 s between frames, ByteTrack cannot associate);
    on dense video it only repairs short tracker drop-outs.
    """
    if max_gap <= 0:
        return tracks
    pool = sorted(tracks, key=lambda t: min(t.frames))
    changed = True
    while changed:
        changed = False
        for a in pool:
            end = max(a.frames)
            best, best_d = None, None
            for b in pool:
                if b is a or b.top_class != a.top_class or not 1 <= min(b.frames) - end <= max_gap:
                    continue
                (ax, ay), (bx, by) = _center(a.boxes[-1]), _center(b.boxes[0])
                d = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
                if d <= max_dist * frame_width and (best_d is None or d < best_d):
                    best, best_d = b, d
            if best is not None:
                pool[pool.index(a)] = _merge(a, best)
                pool.remove(best)
                changed = True
                break
    return pool


def run(source: PathLike, weights: PathLike, supplement_classes: Set[str] = frozenset(), imgsz: int = 640,
        conf: float = 0.25, tracker: str = "bytetrack.yaml", frame_stride: int = 1, device=None,
        relink_max_gap: int = 2, relink_max_dist: float = 0.25) -> List[Track]:
    from ultralytics import YOLO

    model = YOLO(str(weights))
    frames: Dict[int, List[int]] = defaultdict(list)
    boxes: Dict[int, List[BBox]] = defaultdict(list)
    cls_conf: Dict[int, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    next_free = 1_000_000   # ids for detections the tracker did not confirm
    width = 0.0

    for i, img in iter_frames(source, stride=frame_stride):
        width = float(img.shape[1])
        res = model.track(img, imgsz=imgsz, conf=conf, tracker=tracker, persist=True, verbose=False,
                          device=device)[0]
        if res.boxes is None or len(res.boxes) == 0:
            continue
        ids = res.boxes.id.int().tolist() if res.boxes.id is not None else [None] * len(res.boxes)
        for xyxy, c, tid, k in zip(res.boxes.xyxy.tolist(), res.boxes.conf.tolist(), ids,
                                   res.boxes.cls.int().tolist()):
            if tid is None:
                tid, next_free = next_free, next_free + 1
            frames[tid].append(i)
            boxes[tid].append(BBox(*xyxy))
            cls_conf[tid][res.names[k]].append(float(c))
    tracks = aggregate(frames, boxes, cls_conf, set(supplement_classes))
    return relink(tracks, width, relink_max_gap * frame_stride, relink_max_dist)
