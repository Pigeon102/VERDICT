"""Ontology verification as tests (PLAN §9): one scenario per path, every ordered code pair, and a differential test
of asp/zone.lp + asp/relations.lp against the independent reference verdict.ontology.reference."""
import random
from pathlib import Path

import pytest

pytest.importorskip("clingo")

from verdict.ontology import reference as RF  # noqa: E402
from verdict.ontology.compiler import build  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.reasoning.asp_runner import solve  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def setup(tmp_path_factory):
    o = RF.Onto(load_ontology(ROOT / "ontology"))
    facts = build(ROOT / "ontology", tmp_path_factory.mktemp("onto"))["facts"]
    return o, [ROOT / "asp" / "zone.lp", ROOT / "asp" / "relations.lp", facts]


def _model(P, sc):
    return RF.normalise(solve(P, RF.to_facts(sc)))


def test_every_path_scenario(setup):
    o, P = setup
    bad = []
    for s in RF.path_scenarios(o):
        m = _model(P, s["scenario"])
        if not all(e in m for e in s["expect"]) or any(e in m for e in s["expect_not"]):
            bad.append((s["code"], s["path"], sorted(m)))
    assert not bad, bad[:5]


def test_every_code_pair_matches_reference(setup):
    o, P = setup
    bad = [sc for sc in RF.pair_scenarios(o) if _model(P, sc) != RF.evaluate(sc, o)]
    assert not bad, bad[:3]


def test_differential_random(setup):
    o, P = setup
    rng = random.Random(1)
    for _ in range(600):
        sc = RF.random_scenario(rng, o)
        d = RF.diff(_model(P, sc), RF.evaluate(sc, o))
        assert d is None, (sc, d)
