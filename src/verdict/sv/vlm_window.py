"""Experiment "VLM alone" (experiments/verdict/PLAN.md §6, #1): a VLM watches the drive window by window.

The VLM receives only frames (with their chain time) and a running list of the regulations it opened earlier. Two
variants differ ONLY in what the model is told and who decides the zone:

  no_ontology   task definition + the 4 sign names. The VLM itself says when each zone starts, whether it has a zone,
                and when / why it ends. Its zones are scored as they are.
  ontology      the same, plus the legal rules compiled from the ontology (start at the pass point, Term(code), P.102
                has no zone, signs that do not govern ego's road, overlap / supplement / override). The VLM reports
                FACTS only (signs passed, intersections passed, which event ends which regulation); ASP
                (asp/zone.lp + asp/relations.lp) derives the zones and rejects choices that break the rules.

Window state is plain text so that both variants carry the same memory.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

SCOPE = {"P.130": "No stopping or parking (red ring, blue disc, red X)",
         "P.131a": "No parking (red ring, blue disc, one red slash)",
         "P.127": "Maximum speed limit (red ring, white disc, a number in km/h)",
         "P.102": "No entry (red disc with a white horizontal bar)"}

TASK = """You are watching a dashcam video recorded from a car driving in Ho Chi Minh City, Vietnam.
The video is shown in consecutive windows; each frame is labelled with its time t in seconds.
Task: for every traffic sign of the types below that the car passes, determine the regulation and WHERE it applies:
the time the car passes the sign, whether the sign governs the road the car is driving on, and the time its effect ends.
Sign types:
""" + "\n".join(f"- {c}: {d}" for c, d in SCOPE.items())


def ontology_rules(onto) -> str:
    """Legal rules for the 4 codes, generated from the ontology entries (no hand-written law text)."""
    lines = ["Rules of Vietnamese regulation QCVN 41:2024 that you must follow:"]
    for c in SCOPE:
        e = onto.entries[c]
        kind = onto.extent_kind(c)
        if kind == "road_entry":
            lines.append(f"- {c} ({e['name']}): forbids entering the road it faces; it creates NO zone along the road "
                         f"(Article 26.3).")
        else:
            ends = ", ".join(onto.ends_at(c))
            lines.append(f"- {c} ({e['name']}): its zone starts where the car passes the sign and ends at the first of: "
                         f"{ends}. Alleys and driveways do NOT end it (Article 26.9).")
    lines += [
        "- A sign only creates a zone for the car if it governs the road the car is driving on. A no-entry sign at the "
        "head of a median, or a sign facing a side road or another lane, does not govern the car's road.",
        "- If another sign of these types is passed while a zone is active: the same sign again, or a sign whose "
        "prohibition is included in the active one (no parking inside a no-stopping zone), is an OVERLAP and changes "
        "nothing; a new speed limit value OVERRIDES the old one (the old zone ends there); otherwise it SUPPLEMENTS "
        "(both zones hold).",
    ]
    return "\n".join(lines)


OUT_NO_ONTO = """Reply with JSON only:
{"new_signs": [{"id": "<new id, e.g. s12>", "code": "<P.130|P.131a|P.127|P.102>", "t_pass": <seconds>,
   "speed_kmh": <number or null>, "governs_my_road": "<yes|no>", "has_zone": <true|false>}],
 "zone_ends": [{"id": "<id of an open regulation>", "t_end": <seconds>, "reason": "<short reason>"}]}
List only signs the car passes in THIS window. Put a regulation in zone_ends when its effect ends in this window."""

OUT_ONTO = """Reply with JSON only:
{"new_signs": [{"id": "<new id, e.g. s12>", "code": "<P.130|P.131a|P.127|P.102>", "t_pass": <seconds>,
   "speed_kmh": <number or null>, "governs_my_road": "<yes|no|unsure>"}],
 "events": [{"id": "<new id, e.g. e7>", "type": "<intersection|alley|end_of_restriction_sign>", "t": <seconds>}],
 "zone_ends": [{"id": "<id of an open regulation>", "event": "<id of the event that ends it>"}]}
List only signs passed and events that happen in THIS window. An intersection is a crossing or joining road wide
enough for a car; anything smaller is an alley."""


def system_prompt(variant: str, onto=None) -> str:
    if variant == "no_ontology":
        return TASK + "\n\n" + OUT_NO_ONTO
    return TASK + "\n\n" + ontology_rules(onto) + "\n\n" + OUT_ONTO


@dataclass
class State:
    """Regulations opened so far (both variants) and events (ontology variant), on the chain time axis."""
    regs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    events: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    next_s: int = 1
    next_e: int = 1

    def open_text(self, variant: str) -> str:
        op = [(k, r) for k, r in self.regs.items() if r.get("t_end") is None and r.get("end_event") is None
              and r.get("has_zone", True) and r.get("governs") != "no" and r["code"] != "P.102"]
        if not op:
            return "Open regulations: none."
        s = "Open regulations (their zone has not ended yet):\n" + "\n".join(
            f"- {k}: {r['code']}" + (f" {r['speed']} km/h" if r.get("speed") else "") + f", passed at t={r['t_pass']:.1f}"
            for k, r in op[-12:])
        return s


def _num(x) -> Optional[float]:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_json(text: str) -> Optional[Dict[str, Any]]:
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"\{.*\}", t, flags=re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        pass
    # Python-literal fallback (29/11): Idefics3 answers with dict syntax ('...' quotes, None, True). Same structure, so it
    # is read the same way for every model; models that already answer JSON are unaffected.
    try:
        import ast
        lit = re.sub(r"\bnull\b", "None", re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", m.group(0))))
        v = ast.literal_eval(lit)
        return v if isinstance(v, dict) else None
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        return None


def _items(x, info) -> List[Dict[str, Any]]:
    """Entries of a list field that are objects. A model can write placeholders such as `...` inside a list (Qwen3.5-9B
    with thinking, 30/11), which the Python-literal fallback reads as Ellipsis; such entries are counted as dropped."""
    out = []
    for v in (x if isinstance(x, list) else []):
        if isinstance(v, dict):
            out.append(v)
        else:
            info["dropped"] += 1
    return out


def update(state: State, ans: Optional[Dict[str, Any]], variant: str, t0: float, t1: float) -> Dict[str, Any]:
    """Apply one window answer. Returns bookkeeping (parse ok, out-of-window times, unknown ids)."""
    info = {"parsed": ans is not None, "dropped": 0, "unknown_ids": 0}
    if ans is None:
        return info
    idmap = {}
    for s in _items(ans.get("new_signs"), info):
        t = _num(s.get("t_pass"))
        if s.get("code") not in SCOPE or t is None or not (t0 - 1 <= t <= t1 + 1):
            info["dropped"] += 1
            continue
        k = f"s{state.next_s}"; state.next_s += 1
        idmap[str(s.get("id"))] = k
        state.regs[k] = {"code": s["code"], "t_pass": t, "speed": _num(s.get("speed_kmh")),
                         "governs": str(s.get("governs_my_road", "yes")).lower(),
                         "has_zone": bool(s.get("has_zone", True)), "t_end": None, "end_event": None,
                         "reason": None}
    if variant == "ontology":
        for e in _items(ans.get("events"), info):
            t = _num(e.get("t"))
            if t is None or not (t0 - 1 <= t <= t1 + 1):
                info["dropped"] += 1
                continue
            k = f"e{state.next_e}"; state.next_e += 1
            idmap[str(e.get("id"))] = k
            state.events[k] = {"type": str(e.get("type", "")), "t": t}
    for z in _items(ans.get("zone_ends"), info):
        rid = idmap.get(str(z.get("id")), str(z.get("id")))
        if rid not in state.regs:
            info["unknown_ids"] += 1
            continue
        if variant == "no_ontology":
            t = _num(z.get("t_end"))
            if t is not None:
                state.regs[rid]["t_end"] = t
                state.regs[rid]["reason"] = z.get("reason")
        else:
            eid = idmap.get(str(z.get("event")), str(z.get("event")))
            if eid in state.events:
                state.regs[rid]["end_event"] = eid
            else:
                info["unknown_ids"] += 1
    return info


def preds_no_ontology(state: State, chain: str) -> List[Dict[str, Any]]:
    out = []
    for k, r in state.regs.items():
        zone = None
        if r["has_zone"] and r["governs"] != "no":
            zone = [r["t_pass"], r["t_end"]]
        out.append({"clip_id": chain, "sign": r["code"], "start_s": r["t_pass"], "zone": zone, "applies": r["governs"],
                    "end_type": "intersection" if r["t_end"] is not None else "open", "confidence": 1.0, "rid": k})
    return out


EVENT_TYPE = {"intersection": "intersection", "end_of_restriction_sign": "DP.135", "alley": "minor_access"}


def asp_facts(state: State, scale: int = 10, t_end: Optional[float] = None) -> List[str]:
    """Facts for asp/zone.lp + asp/relations.lp from the VLM's reports (ontology variant)."""
    f = []
    for k, r in state.regs.items():
        f += [f"regulation({k}).", f'reg_sign({k},"{r["code"]}").', f"start_s({k},{round(r['t_pass'] * scale)})."]
        g = r["governs"] if r["governs"] in ("yes", "no", "unsure") else "unsure"
        f.append(f"applies({k},{g}).")
        if r.get("speed"):
            f.append(f"param({k},{int(r['speed'])}).")
        if r.get("end_event"):
            f.append(f"chosen_end({k},{r['end_event']}).")
        else:
            f.append(f"chosen_open({k}).")
    for k, e in state.events.items():
        f += [f'event({k},"{EVENT_TYPE.get(e["type"], e["type"])}",{round(e["t"] * scale)}).', f"event_conf({k},90)."]
    if t_end is not None:
        f += [f'event(vend,"video_end",{round(t_end * scale)}).', "event_conf(vend,100)."]
    return f


def preds_from_asp(state: State, chain: str, model: List[str], scale: int = 10) -> List[Dict[str, Any]]:
    zone, opened, absn, nz = {}, {}, {}, {}
    for sym in model:
        m = re.match(r"(\w+)\((.*)\)$", sym)
        if not m:
            continue
        name, args = m.group(1), m.group(2).split(",")
        if name == "zone":
            zone[args[0]] = (int(args[1]) / scale, int(args[2]) / scale)
        elif name == "zone_open":
            opened[args[0]] = int(args[1]) / scale
        elif name == "abstain":
            absn.setdefault(args[0], []).append(args[1])
        elif name == "no_zone_reason":
            nz[args[0]] = args[1]
    out = []
    for k, r in state.regs.items():
        if k in zone:
            z, et, ab = list(zone[k]), "intersection", None
        elif k in opened:
            z, et, ab = [opened[k], None], "open", None
        elif k in nz:
            z, et, ab = None, nz[k], None
        else:
            z, et, ab = None, None, absn.get(k, ["no_decision"])
        out.append({"clip_id": chain, "sign": r["code"], "start_s": r["t_pass"], "zone": z, "applies": r["governs"],
                    "end_type": et, "abstain": ab, "confidence": 1.0, "rid": k})
    return out


def window_plan(index: Dict[str, List[Tuple[int, float]]], clips: List[str], win_s: float = 16.0
                ) -> List[Tuple[float, float, List[Tuple[str, int, float]]]]:
    """Consecutive windows over the clips (in chain order): (t0, t1, [(clip, frame, chain_t), ...])."""
    frames = [(c, f, t) for c in clips for f, t in index[c]]
    frames.sort(key=lambda x: x[2])
    out, cur, t0 = [], [], None
    for fr in frames:
        if t0 is None:
            t0 = fr[2]
        if fr[2] - t0 >= win_s and cur:
            out.append((t0, cur[-1][2], cur)); cur, t0 = [], fr[2]
        cur.append(fr)
    if cur:
        out.append((t0, cur[-1][2], cur))
    return out
