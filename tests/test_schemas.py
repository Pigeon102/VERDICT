import pytest

from verdict.schemas.io import BBox, Event, Track, from_dict, to_dict
from verdict.schemas.ir import IRFormatError, RegulatoryIR
from verdict.schemas.packet import EvidencePacket, SceneObservationGraph


def test_bbox_geometry():
    b = BBox(10, 20, 40, 60)
    assert (b.width, b.height, b.area) == (30, 40, 1200)
    assert BBox(5, 5, 1, 1).area == 0


def test_track_roundtrip_with_nested_boxes():
    t = Track(3, [("P.127", 0.8)], [1, 2], [BBox(0, 0, 1, 1), BBox(1, 1, 2, 2)], is_supplement=False)
    back = from_dict(Track, to_dict(t))
    assert back.boxes[1] == BBox(1, 1, 2, 2)
    assert back.top_class == "P.127"


def test_from_dict_ignores_unknown_keys():
    e = from_dict(Event, {"event_id": "E1", "type": "intersection", "frame": 3, "s": 1.0,
                          "conf": 0.5, "source": "x", "future_field": 1})
    assert e.event_id == "E1" and e.attrs == {}


def test_ir_requires_termination_event():
    base = {"regulation_id": "R1", "semantic": {"sign": "P.123a"}, "evidence": []}
    with pytest.raises(IRFormatError):
        RegulatoryIR.from_dict({**base, "termination": {"type": "intersection"}})
    with pytest.raises(IRFormatError):
        RegulatoryIR.from_dict({"regulation_id": "R1"})
    ir = RegulatoryIR.from_dict({**base, "termination": {"type": "intersection", "event": "E1"}})
    assert ir.sign == "P.123a" and ir.end_event == "E1"
    assert RegulatoryIR.from_dict(ir.to_dict()) == ir


def test_graph_and_packet_ids():
    g = SceneObservationGraph()
    g.add_node("S1", "sign")
    g.add_node("E1", "event")
    g.add_edge("S1", "before", "E1")
    assert g.neighbours("S1", "before") == ["E1"] and list(g.of_kind("event")) == ["E1"]
    p = EvidencePacket("S1", "I4", sign_group={"main": {"id": "S1"}, "supplements": [{"id": "SUB2"}]},
                       timeline=[{"id": "E1", "type": "intersection"}])
    assert p.ids() == ["S1", "SUB2", "E1"]
