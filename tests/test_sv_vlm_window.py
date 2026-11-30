"""verdict.sv.vlm_window: state updates, prompts, and the ontology variant end to end through ASP (no VLM call)."""
from pathlib import Path

import pytest

from verdict.sv import vlm_window as W

ROOT = Path(__file__).resolve().parents[1]


def test_window_plan_is_consecutive():
    index = {"A": [(f, f / 2) for f in range(0, 80)]}          # 2 fps, 40 s
    plan = W.window_plan(index, ["A"], win_s=16)
    assert len(plan) == 3 and plan[0][0] == 0 and plan[1][0] == 16


def test_no_ontology_zone_is_taken_as_is():
    st = W.State()
    W.update(st, {"new_signs": [{"id": "x", "code": "P.131a", "t_pass": 5, "governs_my_road": "yes", "has_zone": True}]},
             "no_ontology", 0, 16)
    W.update(st, {"zone_ends": [{"id": "s1", "t_end": 20, "reason": "junction"}]}, "no_ontology", 16, 32)
    p = W.preds_no_ontology(st, "chain3")
    assert p[0]["zone"] == [5, 20]


def test_out_of_window_and_unknown_ids_are_counted():
    st = W.State()
    info = W.update(st, {"new_signs": [{"id": "x", "code": "P.131a", "t_pass": 99}],
                         "zone_ends": [{"id": "nope", "t_end": 3}]}, "no_ontology", 0, 16)
    assert info["dropped"] == 1 and info["unknown_ids"] == 1 and not st.regs


def test_ontology_prompt_is_generated_from_ontology():
    from verdict.ontology.loader import load_ontology
    txt = W.system_prompt("ontology", load_ontology(ROOT / "ontology"))
    assert "P.102" in txt and "NO zone" in txt and "intersection" in txt
    assert "Rules of Vietnamese" not in W.system_prompt("no_ontology")


def test_ontology_variant_through_asp():
    pytest.importorskip("clingo")
    from verdict.ontology.compiler import build
    from verdict.reasoning.asp_runner import solve
    facts = build(ROOT / "ontology", ROOT / "ontology" / "build")["facts"]
    st = W.State()
    W.update(st, {"new_signs": [{"id": "a", "code": "P.131a", "t_pass": 5, "governs_my_road": "yes"},
                                {"id": "b", "code": "P.102", "t_pass": 8, "governs_my_road": "no"}],
                  "events": [{"id": "j", "type": "intersection", "t": 12}, {"id": "k", "type": "intersection", "t": 15}],
                  "zone_ends": [{"id": "a", "event": "k"}]}, "ontology", 0, 16)
    model = solve([ROOT / "asp" / "zone.lp", ROOT / "asp" / "relations.lp", facts], W.asp_facts(st, t_end=16))
    p = {x["sign"]: x for x in W.preds_from_asp(st, "chain3", model)}
    # the VLM skipped the earlier intersection at t=12: ASP rejects its choice
    assert p["P.131a"]["zone"] is None and p["P.131a"]["abstain"] == ["earlier_valid_event_skipped"]
    assert p["P.102"]["zone"] is None and p["P.102"]["end_type"] == "road_entry"


def test_parse_json_python_literal_fallback():
    """Idefics3 answers in Python dict syntax (29/11); JSON answers are read as before."""
    from verdict.sv import vlm_window as W
    assert W.parse_json('{"code": "P.130", "x": null}') == {"code": "P.130", "x": None}
    assert W.parse_json(" {'code': 'P.131a', 'speed_kmh': None, 'evidence': ['S1']}.") == \
        {"code": "P.131a", "speed_kmh": None, "evidence": ["S1"]}
    assert W.parse_json("{'a': null, 'b': 'nullable', 'c': true}") == {"a": None, "b": "nullable", "c": True}
    assert W.parse_json(" no.") is None


def test_update_skips_placeholder_entries():
    """A model may write `...` inside a list (Qwen3.5-9B with thinking); the literal fallback reads it as Ellipsis."""
    from verdict.sv import vlm_window as W
    ans = W.parse_json("{'new_signs': [{'id': 's1', 'code': 'P.130', 't_pass': 5.0}, ...], 'events': [...], 'zone_ends': []}")
    st = W.State()
    info = W.update(st, ans, "ontology", 0.0, 16.0)
    assert len(st.regs) == 1 and info["dropped"] == 2
