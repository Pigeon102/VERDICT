"""Independent Python reference of the zone / relation semantics (PLAN §9, O3b differential test).

Written from the specification, not translated from asp/zone.lp + asp/relations.lp:
  - QCVN 41:2024 Điều 26 as encoded in the ontology (extent.kind, extent.ends_at, S.501 length, markers, road entry);
  - the earliest-valid-end principle (Điều 26.8 lists alternatives; a choice that skips an earlier, confident valid
    end is rejected);
  - the 28/11 relation rule: a segment sign ends at the first intersection after it; a later in-scope sign passed while
    it is still active relates to it in exactly one way: override (same family, different parameter: the earlier zone
    then ends at the later sign; end signs DP.* end zones as events, not as relations), overlap (same code and parameter, or the
    later action is included in the earlier one), supplement (anything else, both zones hold);
  - "applies to ego road": no -> no zone; unsure -> abstain.

A scenario is plain data (dict); `to_facts` writes the ASP input, `evaluate` returns the expected answer set restricted
to the shown atoms (zone/3, zone_end_event/2, zone_open/2, abstain/2, relation/3, no_zone_reason/2).
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Set

CONF_MIN = 70
ZONE_KINDS = ("segment", "distance", "at_junction", "area")


class Onto:
    """The few ontology facts the semantics needs, read from verdict.ontology.loader.Ontology."""

    def __init__(self, onto):
        self.codes = onto.main_codes()
        self.kind = {c: onto.extent_kind(c) for c in self.codes}
        self.ends = {c: set(onto.ends_at(c)) for c in self.codes}
        self.s501 = {c for c in self.codes if "S.501" in onto.supplements_allowed(c)}
        self.family = {c: onto.family(c) for c in self.codes}
        self.term = {c: set(onto.terminates(c)) for c in self.codes}
        self.action = {c: (onto.entries[c].get("norm") or {}).get("action") for c in self.codes}
        self.includes = {a: set(b) for a, b in (onto.schema.get("action_includes") or {}).items()}

    def event_vocabulary(self) -> List[str]:
        return sorted(set().union(*self.ends.values()) | {"minor_access", "video_end"})


# ----------------------------------------------------------------------------------------------- semantics
def evaluate(sc: Dict[str, Any], o: Onto) -> Set[str]:
    regs, events = sc["regs"], sc["events"]
    ev = {e["id"]: e for e in events}
    high = lambda e: e["conf"] >= CONF_MIN
    out: Set[str] = set()
    R = {r["id"]: r for r in regs}

    def no_zone(r):
        return o.kind[r["code"]] in ("road_entry", "marker") or r.get("applies") == "no"

    def zone_sign(r):          # only segment signs take part as the earlier sign of a relation (28/11 rule)
        return o.kind[r["code"]] == "segment" and not no_zone(r)

    for r in regs:
        k = o.kind[r["code"]]
        if k == "road_entry":
            out.add(f"no_zone_reason({r['id']},road_entry)")
        elif r.get("applies") == "no":
            out.add(f"no_zone_reason({r['id']},not_ego_road)")
        if k == "marker":
            out.add(f"no_zone_reason({r['id']},marker)")

    # relations (only events end a zone before the later sign: the relation layer does not chain through overrides)
    def ended_before(r1, s2):
        return any(e["type"] in o.ends[r1["code"]] and high(e) and r1["start"] < e["s"] < s2 for e in events)

    rel: Dict[tuple, str] = {}
    for r1 in regs:
        for r2 in regs:
            if r1 is r2 or not zone_sign(r1) or no_zone(r2) or not r1["start"] < r2["start"] \
                    or ended_before(r1, r2["start"]):
                continue
            c1, c2 = r1["code"], r2["code"]
            p1, p2 = r1.get("param"), r2.get("param")
            differs = p1 is not None and p2 is not None and p1 != p2
            if o.family[c1] and o.family[c1] == o.family[c2] and differs:
                rel[(r1["id"], r2["id"])] = "override"
            elif (c1 == c2 and not differs) or (c1 != c2 and o.action[c2] in o.includes.get(o.action[c1], ())):
                rel[(r1["id"], r2["id"])] = "overlap"
            elif zone_sign(r2):
                rel[(r1["id"], r2["id"])] = "supplement"
    for (a, b), x in rel.items():
        out.add(f"relation({a},{b},{x})")

    for r in regs:
        rid, s0, ch = r["id"], r["start"], r["choice"]
        nz = no_zone(r)
        blocked = r.get("applies") == "unsure" and not nz
        if nz:
            out.add(f"abstain({rid},sign_has_no_zone)")
        if blocked:
            out.add(f"abstain({rid},applies_unknown)")
        # valid ends: allowed event types after the start, plus overrides by later signs (always confident)
        valid = [(e["id"], e["s"], high(e)) for e in events if e["type"] in o.ends[r["code"]] and e["s"] > s0]
        valid += [(f"ov({b})", R[b]["start"], True) for (a, b), x in rel.items() if a == rid and x == "override"]
        first_high = min((s for _, s, h in valid if h), default=None)
        L = r.get("length")
        allowed_len = r["code"] in o.s501
        end_s, end_ev = None, None
        if ch[0] == "end":
            hit = [s for i, s, _ in valid if i == ch[1]]
            if not hit:
                if not nz:
                    out.add(f"abstain({rid},end_type_not_allowed)")
            else:
                end_s, end_ev = hit[0], ch[1]
        elif ch[0] == "length":
            if L is None and not nz:
                out.add(f"abstain({rid},length_unknown)")
            if not allowed_len and not nz:
                out.add(f"abstain({rid},length_not_allowed)")
            if L is not None and allowed_len:
                end_s = s0 + L
        elif ch[0] == "unknown":
            if not nz:
                out.add(f"abstain({rid},end_unknown)")
        elif ch[0] == "open":
            vend = [e["s"] for e in events if e["type"] == "video_end"]
            len_in_clip = L is not None and allowed_len and any(s0 + L < v for v in vend)
            if not nz and first_high is not None:
                out.add(f"abstain({rid},open_but_valid_end_observed)")
            if not nz and len_in_clip:
                out.add(f"abstain({rid},open_but_length_ends_in_clip)")
            if not nz and not blocked and first_high is None and not len_in_clip:
                out.add(f"zone_open({rid},{s0})")
        if end_s is not None:
            skipped = first_high is not None and first_high < end_s
            if skipped and not nz:
                out.add(f"abstain({rid},earlier_valid_event_skipped)")
            if not skipped and not nz and not blocked:
                out.add(f"zone({rid},{s0},{end_s})")
                if end_ev is not None:
                    out.add(f"zone_end_event({rid},{end_ev})")
    return out


# ----------------------------------------------------------------------------------------------- ASP input
def to_facts(sc: Dict[str, Any]) -> List[str]:
    f = []
    for r in sc["regs"]:
        i = r["id"]
        f += [f"regulation({i}).", f'reg_sign({i},"{r["code"]}").', f"start_s({i},{r['start']})."]
        if r.get("param") is not None:
            f.append(f"param({i},{r['param']}).")
        if r.get("applies") is not None:
            f.append(f"applies({i},{r['applies']}).")
        if r.get("length") is not None:
            f.append(f"extent_len({i},{r['length']}).")
        ch = r["choice"]
        f.append({"end": lambda: f"chosen_end({i},{ch[1]}).", "open": lambda: f"chosen_open({i}).",
                  "unknown": lambda: f"chosen_unknown({i}).", "length": lambda: f"chosen_length({i})."}[ch[0]]())
    for e in sc["events"]:
        f += [f'event({e["id"]},"{e["type"]}",{e["s"]}).', f"event_conf({e['id']},{e['conf']})."]
    return f


SHOWN = ("zone(", "zone_end_event(", "zone_open(", "abstain(", "relation(", "no_zone_reason(")


def normalise(model: List[str]) -> Set[str]:
    return {a.replace(" ", "") for a in model if a.startswith(SHOWN)}


# ----------------------------------------------------------------------------------------------- random scenarios
IN_SCOPE = ("P.130", "P.131a", "P.127", "P.102")


def random_scenario(rng: random.Random, o: Onto, max_regs: int = 4, max_events: int = 4) -> Dict[str, Any]:
    vocab = o.event_vocabulary()
    events = []
    for j in range(rng.randint(0, max_events)):
        t = rng.choice(["intersection", "intersection", "minor_access", "video_end"] + vocab)
        events.append({"id": f"e{j}", "type": t, "s": rng.randrange(0, 1000, 10), "conf": rng.choice([50, 69, 70, 90])})
    regs = []
    for k in range(rng.randint(1, max_regs)):
        code = rng.choice(IN_SCOPE * 3 + tuple(o.codes))
        ids = [e["id"] for e in events] + ["e99"]
        ch = rng.choice([("end", rng.choice(ids))] * 4 + [("open",), ("unknown",), ("length",)])
        r = {"id": f"r{k}", "code": code, "start": rng.randrange(0, 800, 10), "choice": ch,
             "applies": rng.choice([None, None, "yes", "no", "unsure"])}
        if (o.family.get(code) and rng.random() < 0.8) or rng.random() < 0.15:   # params on non-family codes too
            r["param"] = rng.choice([40, 50, 60])                               # (e.g. a weight limit)
        if rng.random() < 0.3:
            r["length"] = rng.randrange(50, 500, 50)
        regs.append(r)
    return {"regs": regs, "events": events}


def diff(asp: Set[str], ref: Set[str]) -> Optional[Dict[str, List[str]]]:
    if asp == ref:
        return None
    return {"only_asp": sorted(asp - ref), "only_reference": sorted(ref - asp)}


# ----------------------------------------------------------------------------------------------- path scenarios (O2a)
def path_scenarios(o: Onto) -> List[Dict[str, Any]]:
    """One scenario per ontology path, with the expectation written from the specification (not from `evaluate`):
    (code, allowed end type) -> zone to that event; (code, end type not allowed) -> abstain end_type_not_allowed;
    S.501 length allowed / not allowed; open; road entry / marker -> no zone."""
    out = []

    def one(code, events, choice, expect, expect_not=(), length=None, path=""):
        r = {"id": "r1", "code": code, "start": 100, "choice": choice}
        if length is not None:
            r["length"] = length
        out.append({"path": path, "code": code, "scenario": {"regs": [r], "events": events},
                    "expect": list(expect), "expect_not": list(expect_not)})

    vocab = o.event_vocabulary()
    for c in o.codes:
        k = o.kind[c]
        if k in ("road_entry", "marker"):
            one(c, [{"id": "e1", "type": "intersection", "s": 300, "conf": 90}], ("end", "e1"),
                [f"abstain(r1,sign_has_no_zone)", f"no_zone_reason(r1,{k})"], ["zone(r1,100,300)"], path=f"{k}: no zone")
            continue
        for t in sorted(o.ends[c]):
            one(c, [{"id": "e1", "type": t, "s": 300, "conf": 90}], ("end", "e1"),
                ["zone(r1,100,300)", "zone_end_event(r1,e1)"], path=f"end at {t}")
        for t in vocab:
            if t not in o.ends[c] and t != "video_end":
                one(c, [{"id": "e1", "type": t, "s": 300, "conf": 90}], ("end", "e1"),
                    ["abstain(r1,end_type_not_allowed)"], ["zone(r1,100,300)"], path=f"not ended by {t}")
        if c in o.s501:
            one(c, [], ("length",), ["zone(r1,100,300)"], length=200, path="end after S.501 length")
        else:
            one(c, [], ("length",), ["abstain(r1,length_not_allowed)"], ["zone(r1,100,300)"], length=200,
                path="S.501 length not allowed")
        one(c, [{"id": "e1", "type": "video_end", "s": 900, "conf": 90}], ("open",), ["zone_open(r1,100)"],
            path="open (nothing ends it in the clip)")
    return out


def relation_rule(sc: Dict[str, Any], o: Onto, rel: str) -> str:
    """Name of the specification clause behind a relation of a two-sign scenario (for the coverage table)."""
    r1, r2 = sc["regs"]
    c1, c2 = r1["code"], r2["code"]
    if rel == "override":
        return "override: same family, other parameter"
    if rel == "overlap":
        return "overlap: same code and parameter" if c1 == c2 else "overlap: action included"
    return "supplement"


def pair_scenarios(o: Onto) -> List[Dict[str, Any]]:
    """Every ordered pair of main codes, signs 100 s apart before one intersection (params 50/60 and 50/50 for codes
    with a family)."""
    out = []
    for c1 in o.codes:
        for c2 in o.codes:
            params = [(None, None)]
            if o.family[c1] or o.family[c2]:
                params = [(50, 60), (50, 50)]
            elif c1 == c2:                 # same code, own parameter, no family (lane signs R.411 / R.412 / R.415a):
                params += [(1, 2), (1, 1)]  # another lane supplements, the same lane overlaps
            for p1, p2 in params:
                regs = [{"id": "r1", "code": c1, "start": 100, "choice": ("end", "e1"), "param": p1},
                        {"id": "r2", "code": c2, "start": 200, "choice": ("end", "e1"), "param": p2}]
                out.append({"regs": regs, "events": [{"id": "e1", "type": "intersection", "s": 400, "conf": 90}]})
    return out
