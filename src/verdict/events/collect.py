"""Collect candidate termination events on the s axis (X5) -> events.jsonl.

Sources:
    detector      end signs (DP.*), zone signs, and a newer sign of the same family
    intersection  verdict.events.intersection (learned / heuristic detector)
    clip          one `video_end` event at the last frame

Recall matters more than precision here: the MLLM chooses among candidates and
ASP rejects choices that skip a confident earlier valid event.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from verdict.geometry.ego_s import s_at
from verdict.schemas.io import EgoState, Event, Track


def from_tracks(tracks: List[Track], class_map: Dict[str, str], states: List[EgoState],
                family: Optional[Dict[str, str]] = None, values: Optional[Dict[int, object]] = None,
                min_gap_frames: int = 90) -> List[Event]:
    """One event per tracked sign, typed by its QCVN code.

    `family` maps a code to its family (e.g. P.127 -> "speed_limit"); a later sign of a family already seen yields a
    `same_family_sign` event only when it is a different sign: it must start at least `min_gap_frames` after the
    previous one of that family ended (overlapping or adjacent tracks are one sign split by the tracker, or signs of
    one gantry for different vehicles), and when both values are known (`values`: track id -> value read from the
    crop, e.g. the speed) they must differ (a repeated sign with the same value does not replace anything).
    """
    family = family or {}
    values = values or {}
    events: List[Event] = []
    last_of_family: Dict[str, Track] = {}
    for t in sorted(tracks, key=lambda t: max(t.frames)):
        if t.is_supplement:
            continue
        code = class_map.get(t.top_class)
        if code is None:
            continue
        frame = max(t.frames)
        conf = t.cls_topk[0][1] if t.cls_topk else 0.0
        s = s_at(states, frame).s if states else None
        events.append(Event(f"T{t.track_id}", code, frame, s, conf, "x1_detector"))
        fam = family.get(code)
        if fam:
            prev = last_of_family.get(fam)
            if prev is not None:
                separate = min(t.frames) - max(prev.frames) >= min_gap_frames
                v_new, v_old = values.get(t.track_id), values.get(prev.track_id)
                differs = v_new is None or v_old is None or v_new != v_old
                if separate and differs:
                    events.append(Event(f"T{t.track_id}F", "same_family_sign", frame, s, conf, "x1_detector",
                                        attrs={"family": fam, "code": code}))
            last_of_family[fam] = t
    return events


def video_end(states: List[EgoState]) -> Event:
    last = states[-1]
    return Event("END", "video_end", last.frame, last.s, 1.0, "clip")


def merge(*groups: List[Event]) -> List[Event]:
    """Concatenate, sort by s (then frame), and renumber ids E1, E2, ... in order."""
    allev = [e for g in groups for e in g]
    allev.sort(key=lambda e: (e.s if e.s is not None else float("inf"), e.frame))
    for i, e in enumerate(allev, 1):
        e.attrs = {**e.attrs, "source_id": e.event_id}
        e.event_id = f"E{i}"
    return allev


# Junction kinds that do not end a prohibition (QCVN 41:2024, Điều 26.9): alleys, driveways,
# entrances of agencies / plots with a single shared access.
MINOR_JUNCTION_KINDS = ("alley", "driveway", "minor_access")


def classify_junctions(events: List[Event]) -> List[Event]:
    """Re-type intersections of a minor kind as `minor_access` (never a valid zone end)."""
    for e in events:
        if e.type == "intersection" and e.attrs.get("intersection_kind") in MINOR_JUNCTION_KINDS:
            e.type = "minor_access"
    return events
