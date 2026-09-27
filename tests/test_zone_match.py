"""X6 matching and scores (verdict.eval.zone_match). Expected numbers are computed by hand in the comments."""
import pytest

from verdict.eval.zone_match import match, score


def G(rid, clip, sign, s0, s1, end=None, clip_end=500.0):
    return {"regulation": rid, "clip_id": clip, "sign": sign, "zone": [s0, s1], "clip_end": clip_end, "end_reason": end}


def P(rid, clip, sign, start, zone=None, end_type=None, abstain=(), conf=None, **kw):
    return {"regulation": rid, "clip_id": clip, "sign": sign, "start_s": start, "zone": zone,
            "end_type": end_type, "abstain": list(abstain), "confidence": conf, **kw}


def test_same_code_only_and_gate():
    golds = [G("g1", "c1", "P.130", 100, 200, "intersection")]
    preds = [P("p1", "c1", "P.131a", 101, [101, 200], "intersection"),      # wrong code -> FP
             P("p2", "c1", "P.130", 150, [150, 200], "intersection")]       # 50 m away > 20 m gate -> FP
    r = match(golds, preds, gate_m=20)
    assert [m.status for m in r.matches] == ["missed"] and len(r.false_positives) == 2


def test_optimal_not_greedy():
    """Starts g1=100, g2=110, p1=108, p2=118, gate 9 m. Allowed pairs: (g1,p1)=8, (g2,p1)=2, (g2,p2)=8.
    Greedy takes the closest pair (g2,p1) first and then nothing else fits: 1 match.
    The optimum is (g1,p1) + (g2,p2): 2 matches."""
    golds = [G("g1", "c", "P.130", 100, 200), G("g2", "c", "P.130", 110, 200)]
    preds = [P("p1", "c", "P.130", 108, [108, 200]), P("p2", "c", "P.130", 118, [118, 200])]
    r = match(golds, preds, gate_m=9)
    pairs = {m.gold["regulation"]: m.pred["regulation"] for m in r.matches if m.pred}
    assert pairs == {"g1": "p1", "g2": "p2"} and not r.false_positives


def test_abstained_candidate_matches_on_detector_code():
    golds = [G("g1", "c1", "P.130", 100, 200, "intersection")]
    preds = [P("p1", "c1", None, 102, abstain=["validator:end_type_not_allowed"], detector_sign="P.130")]
    r = match(golds, preds)
    assert r.matches[0].status == "abstained" and not r.false_positives
    s = score(r)
    assert s["coverage"] == 0.0 and s["recall"] == 1.0 and s["abstain_reasons"] == {"validator:end_type_not_allowed": 1}


def test_scores_by_hand():
    golds = [G("g1", "c1", "P.130", 100, 200, "intersection"),       # decided, IoU = 80/100 = 0.8, end ok
             G("g2", "c1", "P.127", 300, None, None),                 # decided open, pred [300, open] -> IoU 1.0, "open" ok
             G("g3", "c2", "P.125", 50, 150, "DP.133"),               # abstained
             G("g4", "c2", "P.102", 10, None)]                        # missed
    preds = [P("p1", "c1", "P.130", 100, [100, 180], "intersection", conf=0.9),
             P("p2", "c1", "P.127", 305, [300, None], "open", conf=0.6),
             P("p3", "c2", "P.125", 51, None, None, abstain=["earlier_valid_event_skipped"]),
             P("p4", "c2", "P.131a", 400, [400, 450], "intersection")]            # FP
    s = score(match(golds, preds))
    assert (s["n_gold"], s["n_pred"], s["matched"], s["decided"], s["abstained"], s["missed"], s["false_positives"]) \
        == (4, 4, 3, 2, 1, 1, 1)
    assert s["precision"] == 0.75 and s["recall"] == 0.75 and s["coverage"] == 0.5
    assert s["zone_iou_decided"] == pytest.approx(0.9) and s["zone_iou_e2e"] == pytest.approx(1.8 / 4)
    assert s["end_type_acc"] == 1.0 and s["end_type_evaluated"] == 2
    assert s["correct_at_iou"] == 0.5          # 2 decided with IoU >= 0.5 out of 4 golds
    # risk-coverage over decided ranked by confidence: (0.9, correct), (0.6, correct) -> risk 0 at both -> AURC 0
    assert s["aurc"] == 0.0


def test_wrong_end_type_counts():
    golds = [G("g1", "c1", "P.130", 100, 200, "DP.135")]
    preds = [P("p1", "c1", "P.130", 100, [100, 200], "intersection")]
    assert score(match(golds, preds))["end_type_acc"] == 0.0


def test_x6_runner_end_to_end(tmp_path):
    import json, os, subprocess, sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    work = tmp_path / "work" / "c1"
    work.mkdir(parents=True)
    (work / "zones.jsonl").write_text(json.dumps(P("p1", "c1", "P.130", 100, [100, 180], "intersection")))
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps(G("g1", "c1", "P.130", 100, 200, "intersection")))
    r = subprocess.run([sys.executable, str(root / "experiments/x6_zone/run.py"), "--gold", str(gold),
                        "--work-root", str(tmp_path / "work"), "--results-root", str(tmp_path / "res")],
                       capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(root / "src")})
    assert r.returncode == 0, r.stderr
    m = json.loads((tmp_path / "res" / "x6_zone" / "VERDICT" / "metrics.json").read_text())
    assert m["decided"] == 1 and m["zone_iou_decided"] == 0.8
