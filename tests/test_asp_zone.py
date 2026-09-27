"""Scenario tests for asp/zone.lp: each asp/tests/cases/*.lp lists `% expect:` lines.

Skipped when clingo is not installed (pip install clingo).
"""
from pathlib import Path

import pytest

clingo = pytest.importorskip("clingo")

from verdict.reasoning.asp_runner import solve  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RULES = [ROOT / "asp" / "zone.lp", ROOT / "asp" / "priority.lp"]
CASES = sorted((ROOT / "asp" / "tests" / "cases").glob("*.lp"))
LEGAL = sorted((ROOT / "asp" / "tests" / "legal").glob("*.lp"))


@pytest.fixture(scope="module")
def ontology_facts(tmp_path_factory):
    from verdict.ontology.compiler import build
    return build(ROOT / "ontology", tmp_path_factory.mktemp("onto"))["facts"]


def _expectations(path):
    exp, not_exp = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("% expect:"):
            exp.append(line.split(":", 1)[1].strip())
        elif line.startswith("% expect_not:"):
            not_exp.append(line.split(":", 1)[1].strip())
    return exp, not_exp


def _check(case, programs):
    exp, not_exp = _expectations(case)
    assert exp, f"{case.name} has no '% expect:' line"
    model = set(solve(programs, []))
    for e in exp:
        assert e in model, f"missing {e}; model = {sorted(model)}"
    for e in not_exp:
        assert e not in model, f"unexpected {e}"


@pytest.mark.parametrize("case", CASES, ids=[c.stem for c in CASES])
def test_case(case):
    _check(case, RULES + [case])


@pytest.mark.parametrize("case", LEGAL, ids=[c.stem for c in LEGAL])
def test_legal_case_against_ontology(case, ontology_facts):
    """asp/tests/legal/: no ends_at in the file, the compiled ontology decides."""
    text = case.read_text(encoding="utf-8")
    assert "% clause:" in text and "ends_at(" not in text, f"{case.name}: needs '% clause:' and no own ends_at"
    _check(case, RULES + [ontology_facts, case])


def test_end_to_end_with_compiled_ontology(tmp_path, graph, onto):
    from verdict.ontology.compiler import build as build_onto
    from verdict.packet.builder import build as build_packet
    from verdict.reasoning.asp_runner import run
    from verdict.reasoning.facts import to_facts
    from verdict.schemas.ir import RegulatoryIR

    paths = build_onto(ROOT / "ontology", tmp_path)
    p = build_packet(graph, "S1", onto, "I4")
    ir = RegulatoryIR.from_dict({"regulation_id": "S1", "semantic": {"sign": "P.130"},
                                 "termination": {"type": "DP.135", "event": "E2"}, "evidence": []})
    res = run(to_facts(ir, p), ROOT / "asp" / "zone.lp", paths["facts"])
    # E1 (intersection, conf 0.9) lies before the chosen E2 -> ASP rejects the choice
    assert res["s1"].abstain == ["earlier_valid_event_skipped"]
