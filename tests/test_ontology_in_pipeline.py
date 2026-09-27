"""Task 1: the ontology (extent kinds, params, event glossary) reaches the packet, the prompt and the validator."""
import pytest

from verdict.mllm.prompts import ONTOLOGY_RULES, messages, system_prompt
from verdict.packet.builder import build
from verdict.scene.graph import build as build_graph, merge_codes
from verdict.schemas.io import BBox, EgoState, Event, SignGroup, Track
from verdict.schemas.ir import RegulatoryIR
from verdict.validator.validate import validate


def test_merge_codes_sums_classes_of_one_code():
    cmap = {"Speed limit 50hm/h": "P.127", "Speed limit 60hm/h": "P.127", "No Parking": "P.131a"}
    out = merge_codes([("Speed limit 50hm/h", 0.5), ("No Parking", 0.3), ("Speed limit 60hm/h", 0.2)], cmap)
    assert out == [("P.127", 0.7), ("P.131a", 0.3)]


def _speed_graph(onto, extra_events=()):
    st = [EgoState(f, float(f), 0.0) for f in range(301)]
    t = Track(1, [("Speed limit 50hm/h", 0.9)], [100], [BBox(0, 0, 10, 10)])
    evs = [Event("E1", "intersection", 150, 150.0, 0.9, "x"), Event("E2", "video_end", 300, 300.0, 1.0, "clip")]
    evs += list(extra_events)
    cmap = onto.class_map()
    params = {c: onto.params_for_class(c) for c in cmap if onto.params_for_class(c)}
    return build_graph([t], [SignGroup("G1", 1, [])], [], evs, st, cmap, params)


def test_params_reach_packet_from_i2_only(onto):
    g = _speed_graph(onto)
    assert g.nodes["S1"]["params"] == {"speed_kmh": 50} and g.nodes["S1"]["detector_class"] == "Speed limit 50hm/h"
    assert "params" not in build(g, "S1", onto, "I1").sign_group["main"]
    assert build(g, "S1", onto, "I2").sign_group["main"]["params"] == {"speed_kmh": 50}


def test_i4_ontology_has_extent_rule_and_event_glossary(onto, graph):
    p = build(graph, "S1", onto, "I4")
    sign = p.ontology["signs"]["P.130"]
    assert sign["extent"]["kind"] == "segment" and "26.8" in sign["extent"]["rule"]
    assert set(p.ontology["event_types"]) == set(sign["extent"]["ends_at"]) | {"video_end"}
    assert "S.508" in sign["supplements_allowed"] and sign["supplements_allowed"]["S.508"]["value_type"] == "time_range"


def test_ontology_rules_only_in_i4_prompt(onto, graph):
    for v in ("I1", "I2", "I3"):
        assert ONTOLOGY_RULES not in system_prompt(build(graph, "S1", onto, v))
    msgs = messages(build(graph, "S1", onto, "I4"))
    assert ONTOLOGY_RULES in msgs[0]["content"] and '"qcvn"' in msgs[1]["content"]


def _ir(sign="P.130", event="E1", ttype="intersection", **extra):
    d = {"regulation_id": "S1", "semantic": {"sign": sign}, "termination": {"type": ttype, "event": event},
         "evidence": ["S1"]}
    d.update(extra)
    return RegulatoryIR.from_dict(d)


def test_marker_sign_is_not_a_regulation(onto, graph):
    p = build(graph, "S1", onto, "I3")
    assert "sign_has_no_zone" in validate(_ir(sign="DP.135", event="open", ttype="open"), p, onto).codes()


def test_road_entry_and_minor_access_messages(onto, graph):
    p = build(graph, "S1", onto, "I3")
    res = validate(_ir(sign="P.102"), p, onto)                       # P.102 has no end (Điều 26.3)
    assert "end_type_not_allowed" in res.codes() and "26.3" in res.issues[-1].message or \
        any("26.3" in i.message for i in res.issues)
    p.timeline.append({"id": "E8", "type": "minor_access", "s": 120.0, "conf": 0.9, "crop": None})
    res = validate(_ir(event="E8", ttype="minor_access"), p, onto)
    assert any(i.code == "end_type_not_allowed" and "26.9" in i.message for i in res.issues)


def test_supplement_candidate_is_not_rejected(onto, graph):
    """Bug fixed: a plate with an unread code ('supplement_candidate') cited as evidence used to be an error."""
    p = build(graph, "S1", onto, "I4")
    p.sign_group["supplements"][0]["code"] = "supplement_candidate"
    res = validate(_ir(evidence=["S1", "SUB2"]), p, onto)
    assert res.ok and "supplement_not_allowed" not in res.codes()
    # ... and the S.508 warning is not raised either: the unread plate may be the S.508
    res = validate(_ir(condition={"time": {"from": "06:00", "to": "22:00"}}), p, onto)
    assert "condition_without_s508" not in res.codes()


def test_hallucination_warnings(onto, graph):
    p = build(graph, "S1", onto, "I4")
    p.sign_group["supplements"] = []                                  # no plate at all
    res = validate(_ir(condition={"time": {"from": "06:00", "to": "22:00"}}, start={"offset_m": 50}), p, onto)
    assert res.ok and {"condition_without_s508", "offset_without_s502"} <= set(res.codes())
    res = validate(_ir(sign="P.127", event="E1"), p, onto)
    assert "sign_not_in_candidates" in res.codes()


def test_param_mismatch_and_length(onto):
    g = _speed_graph(onto)
    p = build(g, "S1", onto, "I4")
    res = validate(_ir(sign="P.127", semantic={"sign": "P.127", "param": {"speed_kmh": 60}}), p, onto)
    assert "param_mismatch" in res.codes() and res.ok
    assert "length_not_allowed" in validate(_ir(sign="P.102", event="length", ttype="length"), p, onto).codes()
    assert "length_not_allowed" not in validate(_ir(sign="P.127", event="length", ttype="length"), p, onto).codes()


def test_length_mismatch_warning(onto, graph):
    p = build(graph, "S1", onto, "I4")
    p.sign_group["supplements"] = [{"id": "SUB9", "code": "S.501", "text": ["300 m"],
                                    "value": {"status": "ok", "distance_m": 300.0}}]
    res = validate(_ir(event="length", ttype="length", extent={"length_m": 500}), p, onto)
    assert "length_mismatch" in res.codes() and res.ok
    assert "length_mismatch" not in validate(_ir(event="length", ttype="length", extent={"length_m": 300}), p, onto).codes()
