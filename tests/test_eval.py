import pytest

from verdict.eval.metrics import aurc, cer, event_recall, risk_coverage, rule_prf, zone_iou


def test_cer():
    assert cer("6h-22h", "6h-22h") == 0
    assert cer("6h-2h", "6h-22h") == pytest.approx(1 / 6)


def test_event_recall_window_and_type():
    gold = [("intersection", 100.0), ("DP.135", 200.0)]
    pred = [("intersection", 105.0), ("intersection", 198.0)]
    assert event_recall(pred, gold, window_m=10) == 0.5


def test_rule_prf():
    g = [{"sign": "P.123a", "end_type": "intersection", "condition": {}}]
    p = g + [{"sign": "P.127", "end_type": "intersection", "condition": {}}]
    r = rule_prf(p, g)
    assert r["precision"] == 0.5 and r["recall"] == 1.0


def test_zone_iou():
    assert zone_iou((100, 200), (100, 200), 400) == 1.0
    assert zone_iou((100, 150), (100, 200), 400) == 0.5
    assert zone_iou((100, None), (100, 400), 400) == 1.0
    assert zone_iou(None, (0, 1), 1) == 0.0


def test_risk_coverage():
    pts = risk_coverage([0.9, 0.8, 0.1], [True, True, False])
    assert pts[1] == (2 / 3, 0.0) and pts[2] == (1.0, 1 / 3)
    assert aurc(pts) == pytest.approx(1 / 9)
