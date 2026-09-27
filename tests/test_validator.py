from verdict.packet.builder import build
from verdict.schemas.ir import RegulatoryIR
from verdict.validator.validate import validate


def _ir(**over):
    d = {"regulation_id": "S1", "semantic": {"sign": "P.123a"},
         "termination": {"type": "intersection", "event": "E1"}, "evidence": ["S1", "SUB2", "E1"]}
    d.update(over)
    return RegulatoryIR.from_dict(d)


def test_valid_ir(graph, onto):
    res = validate(_ir(), build(graph, "S1", onto, "I4"), onto)
    assert res.ok and res.issues == []


def test_errors(graph, onto):
    p = build(graph, "S1", onto, "I4")
    assert "unknown_sign" in validate(_ir(semantic={"sign": "X.1"}), p, onto).codes()
    assert "unknown_event" in validate(_ir(termination={"type": "intersection", "event": "E9"}), p, onto).codes()
    assert "event_type_mismatch" in validate(_ir(termination={"type": "DP.135", "event": "E1"}), p, onto).codes()
    open_ir = validate(_ir(termination={"type": "open", "event": "open"}), p, onto)
    assert open_ir.ok


def test_end_type_not_allowed_needs_unfiltered_timeline(graph, onto):
    p3 = build(graph, "S1", onto, "I3")            # I3 does not filter by ends_at
    p3.timeline.append({"id": "E7", "type": "R.421", "s": 300.0, "conf": 0.9, "crop": None})
    res = validate(_ir(termination={"type": "R.421", "event": "E7"}), p3, onto)
    assert "end_type_not_allowed" in res.codes() and not res.ok


def test_unknown_evidence_is_warning(graph, onto):
    res = validate(_ir(evidence=["S1", "ZZZ"]), build(graph, "S1", onto, "I4"), onto)
    assert res.ok and res.codes() == ["unknown_evidence"]
