from verdict.eval import verdict_metrics as vm


def _g(key, sign, t0, t1, clip_end=1000.0):
    return {"clip_id": "chain1", "sign": sign, "start_s": t0, "zone": [t0, t1], "key": key, "clip_end": clip_end,
            "end_reason": "intersection"}


def test_family_match_scores_code_separately():
    golds = [_g("MOVI1|r1", "P.131a", 10, 30)]
    preds = [{"clip_id": "chain1", "sign": "P.130", "start_s": 11, "zone": [11, 30], "end_type": "intersection"}]
    s = vm.zone_scores(golds, preds)
    assert s["recall"] == 1.0 and s["code_acc_matched"] == 0.0
    assert s["end_within_tol"] == 1.0 and s["end_early"] == 0.0


def test_end_error_early_late_and_open():
    golds = [_g("A|r1", "P.131a", 10, 30), _g("A|r2", "P.131a", 100, 140), _g("A|r3", "P.131a", 200, None)]
    preds = [{"clip_id": "chain1", "sign": "P.131a", "start_s": 10, "zone": [10, 20]},     # 10 s early
             {"clip_id": "chain1", "sign": "P.131a", "start_s": 100, "zone": [100, 141]},  # within tol
             {"clip_id": "chain1", "sign": "P.131a", "start_s": 200, "zone": [200, None]}]  # open, correct
    s = vm.zone_scores(golds, preds)
    assert s["end_early"] == 0.5 and s["end_within_tol"] == 0.5 and s["open_correct"] == "1/1"


def test_binary_scores_balanced_and_mcc():
    gold = ["yes"] * 8 + ["no"] * 2
    always_yes = ["yes"] * 10
    s = vm.binary_scores(gold, always_yes)
    assert s["balanced_acc"] == 0.5 and s["mcc"] == 0.0          # plain accuracy would be 0.8
    s2 = vm.binary_scores(gold, ["yes"] * 8 + ["no", None])
    assert s2["coverage"] == 0.9 and s2["balanced_acc"] == 1.0


def test_false_zone_rate_by_family():
    nozone = [{"clip_id": "chain1", "sign": "P.131a", "start_s": 50, "key": "A|r9", "why": "not_ego_road"}]
    preds = [{"clip_id": "chain1", "sign": "P.130", "start_s": 52, "zone": [52, 70]}]
    assert vm.false_zone_rate(nozone, preds)["false_zones"] == 1


def test_bootstrap_is_clustered_and_paired_detects_difference():
    items = [{"key": f"C{i // 3}|r{i}", "a": 1.0, "b": 0.0} for i in range(30)]
    mean = lambda f: (lambda xs: sum(x[f] for x in xs) / len(xs))
    ci = vm.bootstrap_ci(items, mean("a"), vm.clip_of, n=200)
    assert ci["clusters"] == 10 and ci["lo"] == ci["hi"] == 1.0
    pb = vm.paired_bootstrap(items, mean("a"), mean("b"), vm.clip_of, n=200)
    assert pb["diff"] == 1.0 and pb["p"] == 0.0


def test_hallucination_rate():
    out = [{"cited": ["e1"], "available": ["e1", "e2"]}, {"cited": ["e9"], "available": ["e1"]}]
    assert vm.hallucination_rate(out)["rate"] == 0.5
