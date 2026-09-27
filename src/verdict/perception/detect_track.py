"""Detector + tracker: video -> tracks.jsonl (+ crops/).

Wraps ultralytics `model.track` (YOLO26-M from E1, ByteTrack). Needs the
`train` extra and a GPU for real clips; not run by the unit tests.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Union

from verdict.schemas.io import BBox, Track

PathLike = Union[str, Path]


def run(
    video: PathLike,
    weights: PathLike,
    supplement_classes: Set[str],
    imgsz: int = 640,
    conf: float = 0.25,
    tracker: str = "bytetrack.yaml",
    frame_stride: int = 1,
) -> List[Track]:
    from ultralytics import YOLO

    model = YOLO(str(weights))
    frames: Dict[int, List[int]] = defaultdict(list)
    boxes: Dict[int, List[BBox]] = defaultdict(list)
    cls_conf: Dict[int, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))

    for i, res in enumerate(model.track(str(video), imgsz=imgsz, conf=conf, tracker=tracker,
                                        stream=True, persist=True, vid_stride=frame_stride, verbose=False)):
        if res.boxes is None or res.boxes.id is None:
            continue
        for xyxy, c, tid, k in zip(res.boxes.xyxy.tolist(), res.boxes.conf.tolist(),
                                   res.boxes.id.int().tolist(), res.boxes.cls.int().tolist()):
            frames[tid].append(i * frame_stride)
            boxes[tid].append(BBox(*xyxy))
            cls_conf[tid][res.names[k]].append(c)

    tracks = []
    for tid in sorted(frames):
        n = len(frames[tid])
        topk = sorted(((c, sum(v) / n) for c, v in cls_conf[tid].items()), key=lambda x: -x[1])[:5]
        tracks.append(Track(tid, topk, frames[tid], boxes[tid],
                            is_supplement=bool(topk) and topk[0][0] in supplement_classes))
    return tracks
