import pytest

from verdict.packet.builder import build


def test_graph_nodes_and_edges(graph):
    assert set(graph.of_kind("sign")) == {"S1"}
    assert graph.neighbours("S1", "has_subsign") == ["SUB2"]
    assert graph.nodes["S1"]["s"] == 100.0
    assert graph.nodes["S1"]["codes"][0] == ("P.130", 0.9)
    assert set(graph.neighbours("S1", "before")) == {"E1", "E2", "E3"}


def test_variants_add_blocks(graph, onto):
    p0 = build(graph, "S1", onto, "I0", frames=["f0.jpg"])
    assert p0.frames == ["f0.jpg"] and p0.sign_group is None

    p1 = build(graph, "S1", onto, "I1")
    assert "codes" not in p1.sign_group["main"] and not p1.timeline

    p2 = build(graph, "S1", onto, "I2")
    assert p2.sign_group["supplements"][0]["value"]["from"] == "06:00" and not p2.timeline

    p3 = build(graph, "S1", onto, "I3")
    assert p3.s_sign == 100.0 and [e["id"] for e in p3.timeline] == ["E1", "E2", "E3"]
    assert not p3.ontology and not p3.constrained_output

    p4 = build(graph, "S1", onto, "I4")
    assert "P.130" in p4.ontology["signs"] and p4.constrained_output
    assert {e["type"] for e in p4.timeline} <= set(onto.ends_at("P.130")) | {"video_end"}


def test_max_events_and_bad_variant(graph, onto):
    assert len(build(graph, "S1", onto, "I3", max_events=2).timeline) == 2
    with pytest.raises(ValueError):
        build(graph, "S1", onto, "I9")


def test_truncation_keeps_video_end(graph, onto):
    tl = build(graph, "S1", onto, "I3", max_events=2).timeline
    assert [e["type"] for e in tl] == ["intersection", "video_end"]      # DP.135 dropped, video_end kept
