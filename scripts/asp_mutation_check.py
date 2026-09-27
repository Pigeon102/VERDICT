"""Mutation check for asp/zone.lp and asp/priority.lp: each mutant must make at least one ASP test fail.

    python scripts/asp_mutation_check.py        (needs clingo; make asp-mutation)

Each mutant breaks one rule on purpose (e.g. drops "not skipped"); if no test in tests/test_asp_zone.py
fails, the rule is not really tested. Add a mutant here when you add a rule. Exit code 1 if a mutant survives.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\HK261\DATH")
PY = sys.executable
MUTANTS = [
    ("zone.lp", "not skipped(R), not no_zone(R).\nzone(R, S0, SL)", "not no_zone(R).\nzone(R, S0, SL)", "drop 'not skipped' for event ends"),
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
]

survivors = []
for fname, old, new, what in MUTANTS:
    path = ROOT / "asp" / fname
    orig = path.read_text(encoding="utf-8")
    assert old in orig, (fname, old[:60])
    shutil.copy(path, path.with_suffix(".bak"))
    try:
        path.write_text(orig.replace(old, new, 1), encoding="utf-8")
        r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "tests/test_asp_zone.py"], cwd=ROOT, capture_output=True, text=True)
        killed = r.returncode != 0
        failed = [l for l in r.stdout.splitlines() if l.startswith("FAILED")][:1]
        print(("KILLED  " if killed else "SURVIVED"), f"{what:48s}", failed[0][7:90] if failed else "")
        if not killed:
            survivors.append(what)
    finally:
        path.write_text(orig, encoding="utf-8")
        path.with_suffix(".bak").unlink()
print(f"\n{len(MUTANTS) - len(survivors)}/{len(MUTANTS)} mutants killed; survivors: {survivors}")
sys.exit(1 if survivors else 0)
