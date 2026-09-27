import pytest

from verdict.packet.builder import build
from verdict.reasoning.asp_runner import interpret
from verdict.reasoning.facts import atom, to_facts
from verdict.schemas.ir import RegulatoryIR


def _ir(event):
    return RegulatoryIR.from_dict({"regulation_id": "S1", "semantic": {"sign": "P.130"},
                                   "termination": {"type": "x", "event": event}, "evidence": []})


def test_atom():
    assert atom("E3") == "e3" and atom("3x") == "x3x" and atom("SUB-2") == "sub_2"


def test_facts(graph, onto):
    p = build(graph, "S1", onto, "I4")
    facts = to_facts(_ir("E1"), p)
    assert "start_s(s1,1000)." in facts
    assert 'event(e1,"intersection",1800).' in facts and "event_conf(e1,90)." in facts
    assert "chosen_end(s1,e1)." in facts


@pytest.mark.parametrize("event,expected", [("open", "chosen_open(s1)."), ("E3", "chosen_open(s1)."),
                                            ("unknown", "chosen_unknown(s1)."), ("E9", "chosen_unknown(s1).")])
def test_special_choices(graph, onto, event, expected):
    assert expected in to_facts(_ir(event), build(graph, "S1", onto, "I4"))


def test_interpret():
    res = interpret(["zone(r1,1000,2500)", "zone_end_event(r1,e1)", "abstain(r2,end_unknown)",
                     "zone_open(r3,500)"])
    assert res["r1"].zone == (100.0, 250.0) and res["r1"].decided
    assert res["r2"].abstain == ["end_unknown"] and not res["r2"].decided
    assert res["r3"].zone == (50.0, None)


def test_length_facts(graph, onto):
    ir = RegulatoryIR.from_dict({"regulation_id": "S1", "semantic": {"sign": "P.130"},
                                 "termination": {"type": "length", "event": "length"}, "evidence": [],
                                 "extent": {"length_m": 300}})
    facts = to_facts(ir, build(graph, "S1", onto, "I4"))
    assert "chosen_length(s1)." in facts and "extent_len(s1,3000)." in facts
