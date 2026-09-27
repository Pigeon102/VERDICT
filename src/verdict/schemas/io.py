"""Data contracts for perception-stage outputs.

Every stage reads and writes these records as JSON Lines (one record per line)
in the clip's working directory. Keeping them here, in one place, is what lets
stages be developed and cached independently.

File <-> record:
    tracks.jsonl       -> Track
    sign_groups.jsonl  -> SignGroup
    ocr.jsonl          -> OcrResult
    ego_s.csv          -> EgoState (CSV: frame,s,sigma)
    events.jsonl       -> Event
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields, is_dataclass
from typing import Any, Dict, List, Optional, Tuple, Type, TypeVar

T = TypeVar("T")


def to_dict(obj: Any) -> Dict[str, Any]:
    """Dataclass -> plain dict (JSON-serialisable)."""
    return asdict(obj)


def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
    """Plain dict -> dataclass, recursing into nested dataclass fields.

    Unknown keys are ignored so older files keep loading after a field is added.
    """
    kwargs = {}
    for f in fields(cls):  # type: ignore[arg-type]
        if f.name not in data:
            continue
        value = data[f.name]
        ftype = f.type if not isinstance(f.type, str) else _NESTED.get(f.type)
        if ftype is not None and is_dataclass(ftype) and isinstance(value, dict):
            value = from_dict(ftype, value)
        elif f.name == "boxes" and isinstance(value, list):
            value = [from_dict(BBox, b) if isinstance(b, dict) else b for b in value]
        kwargs[f.name] = value
    return cls(**kwargs)  # type: ignore[call-arg]


@dataclass
class BBox:
    """Pixel box, (x1, y1) top-left, (x2, y2) bottom-right."""
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def area(self) -> float:
        return self.width * self.height


@dataclass
class Detection:
    """One detector output in one frame (before tracking is aggregated)."""
    frame: int
    cls: str
    conf: float
    bbox: BBox
    track_id: Optional[int] = None


@dataclass
class Track:
    """A sign followed across frames."""
    track_id: int
    cls_topk: List[Tuple[str, float]]          # detector classes, averaged over the track
    frames: List[int]
    boxes: List[BBox]
    best_crops: List[str] = field(default_factory=list)   # paths, best first
    is_supplement: bool = False

    @property
    def top_class(self) -> str:
        return self.cls_topk[0][0] if self.cls_topk else "unknown"


@dataclass
class SignGroup:
    """A main sign and the supplementary signs mounted directly below it."""
    group_id: str
    main_track: int
    supp_tracks: List[int] = field(default_factory=list)


@dataclass
class OcrResult:
    """Text read from one supplementary sign track."""
    track_id: int
    supp_code: str                  # e.g. "S.508"
    lines: List[str]
    parsed: Dict[str, Any]          # normalised value, e.g. {"from": "06:00", "to": "22:00"}
    conf: float


@dataclass
class EgoState:
    """Longitudinal position of the recording vehicle at a frame (RGB only, no GPS)."""
    frame: int
    s: float        # metres from the clip start
    sigma: float    # uncertainty of s, metres


@dataclass
class Event:
    """Candidate event on the s axis that may end a zone."""
    event_id: str
    type: str                       # "intersection", "same_family_sign", "video_end", or a sign code
    frame: int
    s: Optional[float]
    conf: float
    source: str                     # "x5_intersection", "x1_detector", "clip"
    crop: Optional[str] = None
    attrs: Dict[str, Any] = field(default_factory=dict)   # e.g. {"intersection_kind": "alley"}


_NESTED = {"BBox": BBox}
