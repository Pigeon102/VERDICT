import json

import pytest

from verdict.mllm.confidence import field_agreement, per_field
from verdict.mllm.parse import parse_ir
from verdict.mllm.prompts import image_paths, messages
from verdict.packet.builder import build
from verdict.schemas.ir import IRFormatError, RegulatoryIR

IR = {"regulation_id": "S1", "semantic": {"sign": "P.123a"},
      "termination": {"type": "intersection", "event": "E1"}, "evidence": ["S1", "E1"]}


def test_messages_hide_paths_and_list_images(graph, onto):
    p = build(graph, "S1", onto, "I4")
    msgs = messages(p)
    body = json.loads(msgs[1]["content"])
    assert "crops" not in body["sign_group"]["main"] and "qcvn" in body
    assert image_paths(p) == ["crops/1_0.jpg", "crops/2_0.jpg"]


def test_parse_tolerates_fences():
    text = "Kết quả:\n```json\n" + json.dumps(IR) + "\n```"
    assert parse_ir(text).end_event == "E1"
    with pytest.raises(IRFormatError):
        parse_ir("không có json")


def test_confidence():
    ref = RegulatoryIR.from_dict(IR)
    other = RegulatoryIR.from_dict({**IR, "termination": {"type": "DP.135", "event": "E2"}})
    assert field_agreement(ref, [ref, ref, other, ref]) == 0.75
    assert per_field(ref, [ref, other]) == [1.0, 0.5, 1.0]
