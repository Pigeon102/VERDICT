"""Shared fixtures: the real ontology and a tiny synthetic clip.

Synthetic clip (s in metres):
    sign P.130 (track 1) passed at s=100, supplement S.508 "6h-22h" below it (track 2)
    E1 intersection s=180 conf 0.9 | E2 DP.135 s=250 conf 0.95 | E3 video_end s=400
"""
from __future__ import annotations

from pathlib import Path

import pytest

from verdict.ontology.loader import load_ontology
from verdict.scene.graph import build as build_graph
from verdict.schemas.io import BBox, EgoState, Event, OcrResult, SignGroup, Track

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def onto():
    return load_ontology(ROOT / "ontology")


@pytest.fixture()
def clip():
    states = [EgoState(f, f * 1.0, 0.1 * f) for f in range(401)]          # 1 m per frame
    main = Track(1, [("No Stopping & No Parking", 0.9), ("No Parking", 0.05)], [90, 95, 100],
                 [BBox(100, 100, 140, 140)] * 3, best_crops=["crops/1_0.jpg"])
    supp = Track(2, [("Time", 0.8)], [90, 95, 100], [BBox(102, 145, 138, 160)] * 3,
                 best_crops=["crops/2_0.jpg"], is_supplement=True)
    groups = [SignGroup("G1", 1, [2])]
    ocr = [OcrResult(2, "S.508", ["6h-22h"], {"status": "ok", "from": "06:00", "to": "22:00"}, 1.0)]
    events = [
        Event("E1", "intersection", 180, 180.0, 0.9, "x5_intersection"),
        Event("E2", "DP.135", 250, 250.0, 0.95, "x1_detector"),
        Event("E3", "video_end", 400, 400.0, 1.0, "clip"),
    ]
    class_map = {"No Stopping & No Parking": "P.130", "No Parking": "P.131a", "Time": "S.508"}
    return {"tracks": [main, supp], "groups": groups, "ocr": ocr, "events": events,
            "states": states, "class_map": class_map}


@pytest.fixture()
def graph(clip):
    return build_graph(clip["tracks"], clip["groups"], clip["ocr"], clip["events"],
                       clip["states"], clip["class_map"])
