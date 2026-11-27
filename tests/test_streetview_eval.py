"""Chain time axis and gold rows for the streetview drive (verdict.eval.streetview)."""
import json

import pytest

from verdict.eval import streetview as sv
from verdict.eval.zone_match import match, score

CFG = {"video_dirs": [], "chains": {"c1": ["MOVI1", "MOVI2", "MOVI3"]}, "chain_end": {"c1": "open_chain_end"}}
META = {"MOVI1": (25.0, 4500), "MOVI2": (20.0, 3600), "MOVI3": (25.0, 2500)}   # 180 s, 180 s, 100 s
KIND = {"P.130": "segment", "P.102": "road_entry"}


def test_chain_time_adds_earlier_clips_with_their_own_fps():
    idx, total = sv.build_index(CFG, META)
    assert total["c1"] == pytest.approx(460.0)
    assert sv.chain_time(idx, "MOVI1", 250) == pytest.approx(10.0)
    assert sv.chain_time(idx, "MOVI2", 200) == pytest.approx(180.0 + 10.0)     # 20 fps clip
    assert sv.chain_time(idx, "MOVI3", 0) == pytest.approx(360.0)


def test_missing_video_is_an_error():
    with pytest.raises(KeyError):
        sv.build_index(CFG, {"MOVI1": (25.0, 10)})


def _write(tmp_path, clip, regs):
    (tmp_path / f"{clip}.json").write_text(json.dumps({"format": "verdict-annotations/2", "regulations": regs}),
                                          encoding="utf-8")


def test_labels_cross_clip_end_censoring_and_gold_split(tmp_path):
    idx, total = sv.build_index(CFG, META)
    _write(tmp_path, "MOVI1", [
        # zone that ends in the next clip
        {"id": "r1", "sign": "P.130", "sign_frame": 4000, "frame_start": 4400, "frame_end": None,
         "end": {"clip": "MOVI2", "frame": 400, "reason": "intersection"},
         "applies_to_ego_road": {"value": "yes"}},
        # road-entry sign: never a zone
        {"id": "r2", "sign": "P.102", "sign_frame": 100, "frame_start": 150, "applies_to_ego_road": {"value": "no"}},
        # segment sign that governs another road
        {"id": "r3", "sign": "P.130", "sign_frame": 500, "frame_start": 600, "applies_to_ego_road": {"value": "no"}},
        # unsure: excluded
        {"id": "r4", "sign": "P.130", "sign_frame": 900, "frame_start": 950, "applies_to_ego_road": {"value": "unsure"}},
    ])
    _write(tmp_path, "MOVI3", [
        # still active when the chain ends -> open
        {"id": "r1", "sign": "P.130", "sign_frame": 100, "frame_start": 200, "frame_end": None,
         "end": {"clip": "MOVI3", "frame": None, "reason": "open_chain_end"}, "applies_to_ego_road": "yes"},
    ])
    labels = sv.load_labels(str(tmp_path), idx, KIND)
    zone, nozone, unsure = sv.gold_rows(labels, total)
    z = {g["key"]: g for g in zone}
    assert z["MOVI1|r1"]["zone"] == [pytest.approx(176.0), pytest.approx(200.0)]
    assert z["MOVI3|r1"]["zone"][1] is None and z["MOVI3|r1"]["clip_end"] == pytest.approx(460.0)
    assert {g["key"]: g["why"] for g in nozone} == {"MOVI1|r2": "road_entry", "MOVI1|r3": "not_ego_road"}
    assert [u["key"] for u in unsure] == ["MOVI1|r4"]


def test_review_merges_and_exclusions_are_dropped(tmp_path):
    idx, total = sv.build_index(CFG, META)
    _write(tmp_path, "MOVI1", [
        {"id": "r1", "sign": "P.130", "sign_frame": 100, "frame_start": 120, "frame_end": 400,
         "applies_to_ego_road": "yes", "review": {"decision": "keep"}},
        {"id": "r2", "sign": "P.130", "sign_frame": 100, "frame_start": 120, "frame_end": 400,
         "applies_to_ego_road": "yes", "review": {"decision": "merged", "reason": "dup", "into": "r1"}},
        {"id": "r3", "sign": "P.102", "sign_frame": 900, "frame_start": 950, "applies_to_ego_road": "no",
         "review": {"decision": "exclude", "reason": "alley"}},
    ])
    labels = sv.load_labels(str(tmp_path), idx, KIND)
    zone, nozone, unsure = sv.gold_rows(labels, total)
    assert [g["key"] for g in zone] == ["MOVI1|r1"] and nozone == [] and unsure == []
    assert {e["key"]: e["decision"] for e in sv.excluded(labels)} == {"MOVI1|r2": "merged", "MOVI1|r3": "exclude"}


def test_scoring_on_the_chain_axis_and_false_zones(tmp_path):
    idx, total = sv.build_index(CFG, META)
    _write(tmp_path, "MOVI1", [
        {"id": "r1", "sign": "P.130", "sign_frame": 4000, "frame_start": 4400,
         "end": {"clip": "MOVI2", "frame": 400, "reason": "intersection"}, "applies_to_ego_road": "yes"},
        {"id": "r2", "sign": "P.102", "sign_frame": 100, "frame_start": 150, "applies_to_ego_road": "no"},
    ])
    zone, nozone, _ = sv.gold_rows(sv.load_labels(str(tmp_path), idx, KIND), total)
    preds = [  # exact zone for r1; a heuristic also builds a zone for the P.102 sign
        {"clip_id": "c1", "sign": "P.130", "start_s": 176.0, "zone": [176.0, 200.0], "end_type": "intersection",
         "confidence": 0.9},
        {"clip_id": "c1", "sign": "P.102", "start_s": 6.5, "zone": [6.5, 40.0]},
    ]
    s = score(match(zone, preds, gate_m=5.0))
    assert s["recall"] == 1.0 and s["zone_iou_decided"] == pytest.approx(1.0) and s["end_type_acc"] == 1.0
    fz = sv.false_zones(nozone, preds)
    assert fz["false_zones"] == 1 and fz["by_reason"]["road_entry"] == {"false_zones": 1, "n": 1}
