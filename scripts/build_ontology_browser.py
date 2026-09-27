"""Build the ontology browser: tools/ontology_browser/template.html -> tools/ontology_browser/ontology_browser.html

    python scripts/build_ontology_browser.py                  # make ontology-browser
    python scripts/build_ontology_browser.py --check          # CI: fail if the committed browser is stale
    python scripts/build_ontology_browser.py --artifact x.html   # page body only, for publishing as a claude.ai artifact

The ontology (ontology/entries, ontology/schema.yaml) and asp/priority.lp are turned into a graph of terms
and typed relations, in the style of the Gene Ontology browsers: a taxonomy (is a / part of) plus
cross relations (zone ends at, accepts plate, derived from a clause of QCVN 41:2024, ...).
Only the English glosses are written here; names, rules and quotes come from the ontology files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from verdict.ontology.loader import Ontology, load_ontology  # noqa: E402
from ontology_graph import (AUTHORITY_TEXT, EN_NAME, EVENT_TEXT, FIELD_TEXT, PRIORITY_SOURCE,  # noqa: E402
                            READ_BY, priority_rules)

TEMPLATE = ROOT / "tools" / "ontology_browser" / "template.html"
OUT = ROOT / "tools" / "ontology_browser" / "ontology_browser.html"
PLACEHOLDER = "/*__GRAPH_JSON__*/"

ASPECTS = OrderedDict([
    ("sign", ("Road signs", "Main signs of QCVN 41:2024 covered by this milestone, by group")),
    ("plate", ("Supplementary plates", "Plates placed under a main sign to change its meaning (Art. 41, App. F)")),
    ("zone", ("Kinds of zone", "How far a sign applies and what ends it (Art. 26, App. D.17)")),
    ("event", ("Zone-ending events", "Things on the road that can end a zone")),
    ("field", ("What a plate changes", "The part of a regulation a supplementary plate sets")),
    ("norm", ("Norms", "What a sign does: forbid, require or inform")),
    ("signal", ("Signals and priority", "Which signal wins when two disagree (Art. 4)")),
    ("law", ("QCVN 41:2024 text", "Articles and appendices the entries are derived from")),
])
GROUPS = OrderedDict([
    ("prohibition", ("Prohibition signs (P)", "Signs that forbid an action; most of them have a zone (Art. 26)")),
    ("end_prohibition", ("End-of-prohibition signs (DP)", "Signs that end the zones of earlier signs (App. B.33-B.35)")),
    ("mandatory", ("Mandatory signs (R)", "Signs that require an action or mark an area (Art. 34, App. D)")),
])
KIND_EN = {
    "segment": ("Segment", "From the sign to the next adjoining junction, or to an end sign (Art. 26.8)."),
    "distance": ("Distance", "For the length written on plate S.501, or until sign DP.135 (Art. 26.5)."),
    "at_junction": ("At junction", "Applies at the junction (or median opening) right after the sign; ends once the car has passed it (Art. 26.6-26.7)."),
    "road_entry": ("Road entry", "Bans entering the road where the sign stands; there is no zone and no end sign (Art. 26.3)."),
    "area": ("Area", "From the start sign to its end sign; junctions do not cut the area (App. D.17, Art. 34.3)."),
    "marker": ("End sign", "An end sign or boundary sign: it ends other zones and creates none."),
}
EVENT_EN = {
    "intersection": "Where the road meets another road. Alleys, small lanes and entrances of buildings do not count (Art. 26.8, 26.9).",
    "minor_access": "A junction with an alley, small lane or the entrance of a building. It does NOT end a prohibition (Art. 26.9).",
    "same_family_sign": "A new sign of the same family (e.g. another speed limit) replaces the old one. Not written as an end rule in Art. 26: a modelling assumption based on App. B.27, to be reviewed.",
    "designated_stop_area": "A place designated for stopping or parking; it ends the stopping and parking bans (App. B.30 b).",
    "video_end": "The video stops; choosing this means the zone is still open at the end of the clip.",
    "length": "The length written on plate S.501 has been covered (Art. 26.5, App. F.1).",
}
DEONTIC_EN = {"forbidden": ("Forbidden", "The sign forbids the action."),
              "obligatory": ("Obligatory", "The sign requires the action or sets rules for an area."),
              "permitted": ("Permitted", "The sign allows the action."),
              "informative": ("Informative", "The sign gives information, such as the end of other signs.")}
OBS_EN = {"observable": "observable from a dashcam", "estimable_with_uncertainty": "can be estimated, with uncertainty",
          "not_observable": "cannot be checked from a dashcam (always abstains)"}
RELATIONS = OrderedDict([   # key: (label, inverse label, taxonomy?, colour token)
    ("is_a", ("is a", "has subtype", True, "--rel-isa")),
    ("part_of", ("part of", "has part", True, "--rel-part")),
    ("has_zone_kind", ("kind of zone", "kind of zone of", False, "--rel-zone")),
    ("ends_at", ("zone ends at", "ends the zone of", False, "--rel-ends")),
    ("ends", ("ends", "ended by", False, "--rel-end")),
    ("accepts_plate", ("accepts plate", "plate for", False, "--rel-plate")),
    ("sets_field", ("sets", "set by", False, "--rel-field")),
    ("has_norm", ("norm", "norm of", False, "--rel-norm")),
    ("overrides", ("overrides", "overridden by", False, "--rel-prio")),
    ("beats", ("beats", "beaten by", False, "--rel-prio")),
    ("derived_from", ("derived from", "source of", False, "--rel-src")),
])


def tid(prefix: str, key: str) -> str:
    return f"{prefix}-{re.sub(r'[^A-Za-z0-9._-]+', '_', key)}"


def parse_citations(text: str) -> List[str]:
    """'QCVN 41:2024, Điều 26.8, 26.9 (tr. 23)' -> ['26.8', '26.9']; 'Phụ lục D.17, Điều 34.3' -> ['D.17', '34.3']."""
    out: List[str] = []
    for m in re.finditer(r"Điều ((?:\d+(?:\.\d+)*)(?:\s*,\s*\d+(?:\.\d+)*)*)", text or ""):
        out += [c.strip() for c in m.group(1).split(",")]
    for m in re.finditer(r"Phụ lục ([A-Z](?:\.\d+[a-z]?)?(?: [a-z]\b)?)", text or ""):
        out.append(m.group(1).strip())
    return list(OrderedDict.fromkeys(out))


class Graph:
    def __init__(self):
        self.terms: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self.edges: List[Dict[str, str]] = []

    def term(self, id_: str, aspect: str, label: str, **kw) -> str:
        if id_ not in self.terms:
            t = {"id": id_, "aspect": aspect, "label": label}
            t.update({k: v for k, v in kw.items() if v not in (None, "", [], {})})
            self.terms[id_] = t
        return id_

    def edge(self, s: str, rel: str, t: str, note: str = "") -> None:
        e = {"s": s, "rel": rel, "t": t}
        if note:
            e["note"] = note
        if e not in self.edges:
            self.edges.append(e)

    def cite(self, s: str, clauses) -> None:
        for c in clauses or []:
            self.edge(s, "derived_from", self.clause(str(c)))

    def clause(self, c: str) -> str:
        c = c.strip()
        num = re.match(r"^(\d+)((?:\.\d+)*)", c)
        if num:
            art = self.term(tid("law", "art" + num.group(1)), "law", f"Article {num.group(1)}",
                            definition=f"Article {num.group(1)} of QCVN 41:2024.")
            self.edge(art, "part_of", "law")
            if not num.group(2):
                return art
            cid = self.term(tid("law", c), "law", f"Art. {c}", definition=f"Clause {c} of QCVN 41:2024.")
            self.edge(cid, "part_of", art)
            return cid
        app = re.match(r"^([A-Z])", c)
        letter = app.group(1)
        a = self.term(tid("law", "app" + letter), "law", f"Appendix {letter}",
                      definition=f"Appendix {letter} of QCVN 41:2024.")
        self.edge(a, "part_of", "law")
        if c == letter:
            return a
        cid = self.term(tid("law", c), "law", f"App. {c}", definition=f"Section {c} of QCVN 41:2024.")
        self.edge(cid, "part_of", a)
        return cid


def build_graph(onto: Ontology) -> Dict[str, Any]:
    g = Graph()
    schema = onto.schema
    g.term("root", "root", "VERDICT ontology",
           definition="QCVN 41:2024 (Vietnam's regulation on road signs, Circular 51/2024/TT-BGTVT) in machine-readable form: "
                      "signs, what they mean, what plates change, where each one stops applying, and which one wins.",
           attrs={"schema version": str(schema.get("version")), "entries": str(len(onto.entries))})
    for key, (label, definition) in ASPECTS.items():
        g.term(key if key != "law" else "law", key, label, definition=definition, is_aspect=True)
        g.edge(key if key != "law" else "law", "is_a", "root")
    g.terms["law"]["label"] = "QCVN 41:2024 text"

    # signs and groups
    for grp, (label, definition) in GROUPS.items():
        g.term(tid("group", grp), "sign", label, definition=definition)
        g.edge(tid("group", grp), "is_a", "sign")
    g.term(tid("group", "supplement"), "plate", "Supplementary plates (S)",
           definition="Plates under a main sign: length, hours, vehicles, direction (Art. 41, App. F).")
    g.edge(tid("group", "supplement"), "is_a", "plate")

    cm = onto.class_map()
    classes_of: Dict[str, List[str]] = {}
    for cls, code in cm.items():
        classes_of.setdefault(code, []).append(cls)

    for code in onto.main_codes():
        e = onto.entries[code]
        norm = e.get("norm", {})
        kind = onto.extent_kind(code)
        ends = onto.ends_at(code)
        dname, _ = DEONTIC_EN.get(norm.get("deontic"), (norm.get("deontic"), ""))
        definition = f"{EN_NAME.get(code, code)}. {dname}: {norm.get('action', '')}. Zone: {KIND_EN[kind][0].lower()}."
        attrs = OrderedDict()
        if norm.get("action"):
            attrs["action"] = norm["action"] + (f" ({', '.join(norm['param'])})" if norm.get("param") else "")
        if classes_of.get(code):
            attrs["detector classes"] = sorted(classes_of[code], key=lambda c: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", c)])
        vals = sorted({str(v) for c in classes_of.get(code, []) for v in onto.params_for_class(c).values()}, key=lambda x: float(x))
        if vals:
            attrs["values from detector class"] = ", ".join(vals)
        if onto.family(code):
            attrs["family"] = onto.family(code)
        obs = (e.get("observability") or {}).get("action")
        if obs:
            attrs["checkable from dashcam"] = OBS_EN.get(obs, obs)
        for x in (e.get("extent") or {}).get("ends_at_other", []) or []:
            attrs.setdefault("other end conditions", []).append(x)
        src = e.get("source") or {}
        g.term(code, "sign", EN_NAME.get(code, code), vi=e.get("name"), code=code, definition=definition,
               attrs=attrs, source={"clauses": [str(c) for c in src.get("clauses", [])], "pages": src.get("pages", []),
                                    "quote": src.get("quote", "")},
               verified=bool(e.get("verified")), notes=e.get("review_notes") or [], remarks=e.get("notes") or [])
        g.edge(code, "is_a", tid("group", e["group"]))
        g.edge(code, "has_zone_kind", tid("zone", kind))
        if norm.get("deontic"):
            g.edge(code, "has_norm", tid("norm", norm["deontic"]))
        for s in onto.supplements_allowed(code):
            g.edge(code, "accepts_plate", s)
        for x in ends:
            g.edge(code, "ends_at", x if x in onto.entries else tid("event", x))
        if "S.501" in onto.supplements_allowed(code) and kind in ("segment", "distance"):
            g.edge(code, "ends_at", tid("event", "length"))
        for t in onto.terminates(code):
            if t not in onto.entries:
                g.term(t, "sign", EN_NAME.get(t, t), code=t, missing=True,
                       definition=f"{EN_NAME.get(t, t)}. Named by an end sign but not in the ontology yet.")
                g.edge(t, "is_a", tid("group", "prohibition"))
            g.edge(code, "ends", t)
        g.cite(code, src.get("clauses"))

    for code in onto.supplement_codes():
        e = onto.entries[code]
        f = e["modifies"]
        val = e.get("value") or {}
        attrs = OrderedDict([("value type", val.get("type", "")), ("read by", READ_BY.get(e.get("read_by"), e.get("read_by")))])
        if val.get("grammar"):
            attrs["text grammar"] = val["grammar"]
        src = e.get("source") or {}
        g.term(code, "plate", f"{code} {EN_NAME.get(code, '')}".strip(), vi=e.get("name"), code=code,
               definition=f"Sets {FIELD_TEXT.get(f, f)} of the main sign above it.", attrs=attrs,
               source={"clauses": [str(c) for c in src.get("clauses", [])], "pages": src.get("pages", []),
                       "quote": src.get("quote", "")},
               verified=bool(e.get("verified")), notes=e.get("review_notes") or [])
        g.edge(code, "is_a", tid("group", "supplement"))
        g.edge(code, "sets_field", tid("field", f))
        g.cite(code, src.get("clauses"))
    for code in onto.supplement_codes():
        g.terms[code]["label"] = f"{code} {EN_NAME.get(code, '')}".strip()

    for kind, spec in (schema.get("extent_kinds") or {}).items():
        label, definition = KIND_EN.get(kind, (kind, ""))
        g.term(tid("zone", kind), "zone", label, definition=definition, definition_vi=(spec or {}).get("description"),
               attrs={"needs an end point": "yes" if (spec or {}).get("ends_at_required") else "no"})
        g.edge(tid("zone", kind), "is_a", "zone")
        g.cite(tid("zone", kind), parse_citations((spec or {}).get("description", "")))

    g.term(tid("event", "road"), "event", "Road events", definition="Events on the road that are not signs.")
    g.edge(tid("event", "road"), "is_a", "event")
    g.term(tid("group", "end_signs_as_events"), "event", "End signs reached",
           definition="Reaching an end sign also ends zones; those signs are listed under Road signs and linked by 'zone ends at'.")
    g.edge(tid("group", "end_signs_as_events"), "is_a", "event")
    for ev, spec in (schema.get("event_types") or {}).items():
        spec = spec or {}
        attrs = OrderedDict([("visible on camera", {True: "yes", False: "no"}.get(spec.get("observable"), str(spec.get("observable"))))])
        attrs["ends a zone"] = "no" if spec.get("terminates") is False else "yes"
        if spec.get("inferred"):
            attrs["status"] = "modelling assumption, to be reviewed"
        g.term(tid("event", ev), "event", EVENT_TEXT.get(ev, ev), definition=EVENT_EN.get(ev, ""),
               definition_vi=spec.get("description"), attrs=attrs, source={"text": spec.get("source", "")})
        g.edge(tid("event", ev), "is_a", tid("event", "road"))
        g.cite(tid("event", ev), parse_citations(spec.get("source", "")))
    g.term(tid("event", "length"), "event", "Length on plate S.501 runs out", definition=EVENT_EN["length"],
           attrs={"read from": "plate S.501 (OCR)"})
    g.edge(tid("event", "length"), "is_a", "event")
    g.cite(tid("event", "length"), ["26.5", "F.1"])
    for code in onto.main_codes():
        if onto.extent_kind(code) == "marker":
            g.edge(code, "is_a", tid("group", "end_signs_as_events"))

    for f in schema.get("supplement_fields", []):
        g.term(tid("field", f), "field", FIELD_TEXT.get(f, f), definition=f"The {FIELD_TEXT.get(f, f)} of a regulation.",
               attrs={"field name": f})
        g.edge(tid("field", f), "is_a", "field")
    for d in schema.get("deontic", []):
        label, definition = DEONTIC_EN.get(d, (d, ""))
        g.term(tid("norm", d), "norm", label, definition=definition)
        g.edge(tid("norm", d), "is_a", "norm")

    auth, whole, scoped, temporary = priority_rules((ROOT / "asp" / "priority.lp").read_text(encoding="utf-8"))
    for i, a in enumerate(auth):
        g.term(tid("signal", a), "signal", AUTHORITY_TEXT.get(a, a), definition=f"Rank {i + 1} of {len(auth)} in Art. 4.1.",
               attrs={"rank": str(i + 1)})
        g.edge(tid("signal", a), "is_a", "signal")
        g.cite(tid("signal", a), ["4.1"])
    for a, b in zip(auth, auth[1:]):
        g.edge(tid("signal", a), "beats", tid("signal", b))
    if temporary:
        g.term(tid("signal", "temporary"), "signal", "Temporary signal",
               definition="A temporary signal beats a fixed signal of the same kind at the same place (Art. 4.2).")
        g.term(tid("signal", "fixed"), "signal", "Fixed signal", definition="A permanent signal.")
        for x in ("temporary", "fixed"):
            g.edge(tid("signal", x), "is_a", "signal")
        g.edge(tid("signal", "temporary"), "beats", tid("signal", "fixed"), note="same kind of signal")
        g.cite(tid("signal", "temporary"), ["4.2"])
    for a, b in whole:
        g.edge(a, "overrides", b, note=PRIORITY_SOURCE.get((a, b), ""))
        g.cite(a, [PRIORITY_SOURCE[(a, b)].replace("App. ", "")] if (a, b) in PRIORITY_SOURCE else [])
    for a, b, aspect in scoped:
        src = PRIORITY_SOURCE.get((a, b), "")
        g.edge(a, "overrides", b, note=f"on {aspect} only; {b} keeps its other rules" + (f" ({src})" if src else ""))

    # the law root sits under 'root' like the other aspects; order its parts naturally
    missing = [e for e in g.edges if e["s"] not in g.terms or e["t"] not in g.terms]
    assert not missing, f"dangling relations: {missing[:5]}"
    return {"version": str(schema.get("version")), "terms": list(g.terms.values()), "edges": g.edges,
            "aspects": [{"id": k if k != "law" else "law", "label": v[0]} for k, v in ASPECTS.items()],
            "relations": [{"id": k, "label": v[0], "inverse": v[1], "taxonomy": v[2], "color": v[3]}
                          for k, v in RELATIONS.items()]}


def render_fragment(onto: Ontology) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    assert PLACEHOLDER in tpl, "template lost its graph placeholder"
    data = json.dumps(build_graph(onto), ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    return tpl.replace(PLACEHOLDER, data)


def render_document(fragment: str) -> str:
    cut = fragment.index("</style>") + len("</style>")
    head, body = fragment[:cut], fragment[cut:]
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
            "<!-- Generated by scripts/build_ontology_browser.py from tools/ontology_browser/template.html and ontology/. Do not edit. -->\n"
            f"{head}\n</head>\n<body>{body}\n</body>\n</html>\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--artifact", default=None, help="also write the body-only page to this path")
    args = ap.parse_args()
    onto = load_ontology(ROOT / "ontology")
    frag = render_fragment(onto)
    doc = render_document(frag)
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != doc:
            print(f"stale: {OUT.relative_to(ROOT).as_posix()} -> run `make ontology-browser` and commit it")
            sys.exit(1)
        print("ontology browser up to date")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}")
    if args.artifact:
        with open(args.artifact, "w", encoding="utf-8", newline="\n") as f:
            f.write(frag)
        print(f"wrote {args.artifact}")


if __name__ == "__main__":
    main()
