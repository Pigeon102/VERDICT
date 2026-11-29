"""Mutation check for asp/zone.lp, asp/priority.lp and asp/relations.lp: each mutant must make at least one ASP test fail.

    python scripts/asp_mutation_check.py        (needs clingo; make asp-mutation)

Each mutant breaks one rule on purpose (e.g. drops "not skipped"); if no test in tests/test_asp_zone.py or
tests/test_ontology_check.py fails, the rule is not really tested. Add a mutant here when you add a rule. Exit code 1
if a mutant survives, except the ones in EXPECTED_SURVIVORS (dead rules, reported in experiments/verdict/ONTOLOGY_CHECK.md).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\HK261\DATH")
PY = sys.executable
MUTANTS = [
    ("zone.lp", "not skipped(R), not no_zone(R), not blocked(R).\nzone(R, S0, SL)", "not no_zone(R), not blocked(R).\nzone(R, S0, SL)", "drop 'not skipped' for event ends"),
    ("zone.lp", "start_s(R, S0), not skipped(R), not no_zone(R), not blocked(R).\nzone(R, S0, SL)",
     "start_s(R, S0), not skipped(R), not no_zone(R).\nzone(R, S0, SL)", "blocked (applies unsure) still gets a zone"),
    ("zone.lp", "skipped(R) :- length_end(R, SL), valid_end(R, E2, S2), high_conf(E2), S2 < SL.", "", "drop the length-skip rule"),
    ("zone.lp", "length_end(R, S0 + L) :- chosen_length(R), start_s(R, S0), extent_len(R, L), length_allowed(R).",
     "length_end(R, S0 + L) :- chosen_length(R), start_s(R, S0), extent_len(R, L).", "length without the S.501 check"),
    ("zone.lp", "no_zone(R) :- reg_sign(R, Code), extent_kind(Code, marker).", "", "markers create zones"),
    ("zone.lp", "start_s(R, S0), S > S0.", "start_s(R, S0), S >= 0.", "events before the start count"),
    ("zone.lp", "high_conf(E) :- event_conf(E, C), C >= conf_min.", "high_conf(E) :- event_conf(E, C).", "low-confidence events force an end"),
    ("zone.lp", "not length_ends_in_clip(R), not no_zone(R).", "not no_zone(R).", "open ok although the length ended in the clip"),
    ("zone.lp", "zone_open(R, S0) :- chosen_open(R), start_s(R, S0), not any_high_valid(R),",
     "zone_open(R, S0) :- chosen_open(R), start_s(R, S0),", "open ok although a valid end was seen"),
    ("priority.lp", "authority(KX, AX), authority(KY, AY), AX < AY.", "authority(KX, AX), authority(KY, AY), AX > AY.", "authority order reversed"),
    ("priority.lp", "prevails(X, Y) :- conflict(X, Y), temporary(X), not temporary(Y),", "prevails(X, Y) :- conflict(X, Y), temporary(X),", "temporary beats temporary"),
    ("priority.lp", "prevails_on(R1, R2, speed) :- reg_sign(R1, \"P.127\"), reg_sign(R2, \"R.420\"), overlaps(R1, R2).",
     "prevails(R1, R2) :- reg_sign(R1, \"P.127\"), reg_sign(R2, \"R.420\"), overlaps(R1, R2).", "P.127 suppresses R.420 as a whole"),
    ("priority.lp", "overlaps(R1, R2) :- zone_open(R1, _), zone_open(R2, _), R1 != R2.", "", "open/open overlap missing"),
    # relations.lp (PLAN §9, O3a)
    ("relations.lp", "no_zone(R) :- reg_sign(R, C), extent_kind(C, road_entry).", "", "road-entry signs get a zone"),
    ("relations.lp", "no_zone(R) :- applies(R, no).", "", "not-ego-road signs get a zone"),
    ("relations.lp", "blocked(R) :- applies(R, unsure), not no_zone(R).", "", "applies=unsure is not blocked"),
    ("relations.lp", "event(E, T, S), high_conf(E),\n", "event(E, T, S),\n", "low-confidence events end a zone before a later sign"),
    ("relations.lp", "S1 < S2, not base_ended_before(R1, S2).", "S1 < S2.", "relations across an ended zone"),
    ("relations.lp", "start_s(R1, S1), start_s(R2, S2), S1 < S2,", "start_s(R1, S1), start_s(R2, S2), S1 != S2,",
     "a sign relates to an earlier one"),
    ("relations.lp", "param_differs(R1, R2) :- param(R1, V1), param(R2, V2), V1 != V2.",
     "param_differs(R1, R2) :- param(R1, V1), param(R2, V2).", "equal parameters count as different"),
    ("relations.lp", "family(C1, F), family(C2, F), param_differs(R1, R2).", "family(C1, F), family(C2, F).",
     "same family always overrides"),
    ("relations.lp", "reg_sign(R1, C), reg_sign(R2, C), not param_differs(R1, R2).", "reg_sign(R1, C), reg_sign(R2, C).",
     "same code overlaps whatever the parameter"),
    ("relations.lp", "action_includes(A1, A2).", "action_includes(A2, A1).", "action inclusion reversed"),
    ("relations.lp", "relation(R1, R2, supplement) :- active_at(R1, R2), zone_sign(R2),",
     "relation(R1, R2, supplement) :- active_at(R1, R2),", "supplement with a no-zone sign"),
    ("relations.lp", "valid_end(R1, ov(R2), S2) :- relation(R1, R2, override), start_s(R2, S2).", "",
     "override does not end the earlier zone"),
    ("relations.lp", "zone_sign(R) :- reg_sign(R, C), extent_kind(C, segment), not no_zone(R).",
     "zone_sign(R) :- reg_sign(R, C), not no_zone(R).", "non-segment signs open relations"),
    ("relations.lp", "family(C1, F), family(C2, F), param_differs(R1, R2).", "family(C1, F), family(C2, F), C1 = C2.",
     "override only within one code"),
]
# A mutant that survives because its rule can never fire is a dead rule: remove the rule and record it in
# ONTOLOGY_CHECK.md (29/11: the "end sign terminates" override clause was removed that way).
EXPECTED_SURVIVORS = set()

survivors = []
for fname, old, new, what in MUTANTS:
    path = ROOT / "asp" / fname
    orig = path.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in orig else "\n"          # keep the file's own line endings
    old, new = old.replace("\n", eol), new.replace("\n", eol)
    assert old in orig, (fname, old[:60])
    shutil.copy(path, path.with_suffix(".bak"))
    try:
        path.write_bytes(orig.replace(old, new, 1).encode("utf-8"))
        r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "tests/test_asp_zone.py", "tests/test_ontology_check.py"],
                           cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
        killed = r.returncode != 0
        failed = [l for l in r.stdout.splitlines() if l.startswith("FAILED")][:1]
        print(("KILLED  " if killed else "SURVIVED"), f"{what:48s}", failed[0][7:90] if failed else "")
        if not killed:
            survivors.append(what)
    finally:
        path.write_bytes(orig.encode("utf-8"))
        path.with_suffix(".bak").unlink()
unexpected = [x for x in survivors if x not in EXPECTED_SURVIVORS]
print(f"\n{len(MUTANTS) - len(survivors)}/{len(MUTANTS)} mutants killed; survivors: {survivors}; unexpected: {unexpected}")
sys.exit(1 if unexpected else 0)
