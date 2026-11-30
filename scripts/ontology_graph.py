"""Draw the ontology as graphs: one overview and one graph per tier (layer).

Everything is read from ontology/entries/*.yaml, ontology/schema.yaml, ontology/unmapped.yaml and
asp/priority.lp, so the pictures always match the data. Only the English glosses of sign names are
written by hand (the entries carry the official Vietnamese names).

    python scripts/ontology_graph.py            # write .dot, and .svg + .png when Graphviz is installed
    python scripts/ontology_graph.py --check    # fail if the committed .dot files are out of date

Output: docs/assets/ontology_graph/{overview,layer1_catalogue,...}.{dot,svg,png}
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from verdict.ontology.loader import load_ontology  # noqa: E402

OUT = ROOT / "docs" / "assets" / "ontology_graph"

EN_NAME = {
    "DP.133": "End of no overtaking", "DP.134": "End of speed limit", "DP.135": "End of all prohibitions",
    "P.101": "Road closed", "P.102": "No entry (one way)", "P.103a": "No cars", "P.103c": "No left turn for cars",
    "P.104": "No motorcycles", "P.106a": "No trucks", "P.107": "No buses or trucks", "P.107a": "No buses",
    "P.117": "Height limit", "P.123a": "No left turn", "P.123b": "No right turn", "P.124a": "No U-turn",
    "P.124b": "No U-turn for cars", "P.124c": "No left turn or U-turn", "P.124d": "No right turn or U-turn",
    "P.124e": "No left turn or U-turn for cars", "P.125": "No overtaking", "P.127": "Speed limit",
    "P.127a": "Night speed limit", "P.128": "No horn", "P.130": "No stopping or parking", "P.131a": "No parking",
    "P.131b": "No parking on odd days", "P.131c": "No parking on even days", "P.137": "No left or right turn",
    "P.139": "No straight or right turn", "R.420": "Urban area begins", "R.421": "Urban area ends",
    "P.121": "Minimum distance between vehicles", "P.126": "No overtaking by trucks",
    "S.501": "zone length", "S.502": "distance ahead", "S.503": "direction", "S.505a": "vehicle type",
    "S.508": "time", "S.509": "explanation", "S.504": "lane",
    "P.127b": "Speed limit per lane", "P.127c": "Speed limit per vehicle and lane", "DP.127": "End of lane speed limits",
    "R.411": "Lane directions", "R.412a": "Coach lane", "R.412b": "Car lane", "R.412c": "Truck lane",
    "R.412d": "Motorcycle lane", "R.412e": "Bus lane", "R.412f": "Motor vehicle lane",
    "R.412g": "Motorcycle and bicycle lane", "R.412h": "Bicycle lane", "R.412i": "End of coach lane",
    "R.412j": "End of car lane", "R.412k": "End of truck lane", "R.412l": "End of motorcycle lane",
    "R.412m": "End of bus lane", "R.412n": "End of motor vehicle lane", "R.412o": "End of motorcycle and bicycle lane",
    "R.412p": "End of bicycle lane", "R.415a": "Lanes by vehicle type", "R.415b": "End of lanes by vehicle type",
}
# Short name for a group of signs that share every relation; keyed by the group's first code.
GROUP_GLOSS = {"DP.133": "End signs", "P.101": "Entry bans", "P.103c": "Turn and U-turn bans", "P.130": "Stopping and parking bans"}
KIND_TEXT = OrderedDict([
    ("segment", "Segment\nuntil the next junction or an end sign (Art. 26.8)"),
    ("distance", "Distance\nthe length on plate S.501, or until DP.135 (Art. 26.5)"),
    ("at_junction", "At junction\nonly at the junction right after the sign (Art. 26.6-26.7)"),
    ("area", "Area\nfrom the start sign to its end sign (App. D.17)"),
    ("road_entry", "Road entry\nbans entering the road: no zone, no end sign (Art. 26.3)"),
    ("marker", "End sign\nends other signs' zones, creates none"),
])
EVENT_TEXT = {
    "intersection": "Junction", "minor_access": "Alley or driveway",
    "designated_stop_area": "Designated stopping area", "same_family_sign": "New sign of the same family",
    "video_end": "End of video",
}
FIELD_TEXT = {
    "extent_length_m": "zone length (m)", "start_offset_m": "distance to where it starts (m)", "direction": "direction",
    "vehicle_scope": "which vehicles", "time_window": "when it applies", "explanation": "explanation text",
    "lane_scope": "which lanes", "turn_direction": "turn direction", "exception": "exception",
}
GROUP_TEXT = {"prohibition": "Prohibition signs (P)", "end_prohibition": "End-of-prohibition signs (DP)",
              "mandatory": "Mandatory signs (R)", "supplement": "Supplementary plates (S)"}
DEONTIC_TEXT = {"forbidden": "Forbidden", "obligatory": "Obligatory", "informative": "Informative"}
AUTHORITY_TEXT = {"officer": "Traffic officer", "traffic_light": "Traffic light", "sign": "Road sign",
                  "marking": "Road marking", "roadside_device": "Roadside device", "sound_device": "Sound device"}
PRIORITY_SOURCE = {("P.127", "P.127a"): "App. B.27a b", ("P.127", "R.420"): "App. D.17 d"}
READ_BY = {"ocr": "text reader (OCR)", "classifier": "shape classifier"}

GREEN, MINT, AMBER, AMBER_BG = "#0B6E4F", "#E3F2EC", "#9A5B00", "#FFF3DC"
DARK, GREY, LIGHT_GREY, CLUSTER, RED, BLUE = "#13212E", "#5E6D79", "#B8C2C9", "#F1F4F2", "#B3261E", "#1F4E79"
FONT = "Segoe UI"


def esc(s) -> str:
    return html.escape(str(s), quote=False)


def natural(c: str):
    m = re.match(r"([A-Z]+)\.(\d+)(.*)", c)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (c, 0, "")


def compress(codes) -> str:
    """P.124a, P.124b, P.124c -> P.124a-c; keeps the order given."""
    out, i, codes = [], 0, list(codes)
    while i < len(codes):
        j = i
        while (j + 1 < len(codes) and natural(codes[j + 1])[:2] == natural(codes[i])[:2]
               and len(natural(codes[j + 1])[2]) == 1 and len(natural(codes[j])[2]) == 1
               and ord(natural(codes[j + 1])[2]) == ord(natural(codes[j])[2]) + 1):
            j += 1
        out.append(codes[i] if j - i < 2 else f"{codes[i]}-{natural(codes[j])[2]}")
        i = j + 1 if j - i >= 2 else i + 1
    return ", ".join(out)


def wrap(text: str, width: int = 34) -> list:
    words, lines, cur = text.split(", "), [], ""
    for w in words:
        cand = f"{cur}, {w}" if cur else w
        if len(cand) > width and cur:
            lines.append(cur + ",")
            cur = w
        else:
            cur = cand
    return lines + [cur] if cur else lines


def header(name: str, rankdir: str = "LR", extra: str = "") -> list:
    return [f"digraph {name} {{",
            f'  graph [rankdir={rankdir}, bgcolor="white", fontname="{FONT}", fontsize=16, nodesep=0.3, '
            f'ranksep=0.6, newrank=true, pad=0.25{extra}];',
            f'  node [fontname="{FONT}", fontsize=15, shape=box, style="rounded,filled", fillcolor="white", '
            f'color="{GREEN}", penwidth=1.5, margin="0.14,0.08"];',
            f'  edge [fontname="{FONT}", fontsize=13, color="{GREY}", arrowsize=0.8, penwidth=1.3];']


def nid(s: str) -> str:
    return "n_" + re.sub(r"[^A-Za-z0-9]", "_", s)


def cluster(name: str, label: str, color: str = DARK, just: str = "c") -> str:
    lab = esc(label).replace("\n", "\\n")
    return (f'  subgraph cluster_{name} {{ label="{lab}"; style="rounded,filled"; fillcolor="{CLUSTER}"; '
            f'color="{CLUSTER}"; fontcolor="{color}"; labeljust="{just}";')


def table(rows, title=None, cols=1) -> str:
    """rows: list of tuples of cell strings (first cell bold). Laid out in `cols` column blocks."""
    per = -(-len(rows) // cols) if rows else 0
    blocks = [rows[k * per:(k + 1) * per] for k in range(cols)]
    width = max(len(r) for r in rows) if rows else 1
    trs = []
    if title:
        trs.append(f'<tr><td align="left" colspan="{width * cols}"><b>{esc(title)}</b></td></tr>')
    for i in range(per):
        cells = ""
        for b in blocks:
            if i < len(b):
                r = b[i]
                cells += f'<td align="left"><b>{esc(r[0])}</b></td>' + "".join(
                    f'<td align="left"><font color="{GREY if k else DARK}">{esc(c)}</font></td>'
                    for k, c in enumerate(r[1:]))
                cells += '<td> </td>' * (width - len(r))
            else:
                cells += '<td> </td>' * width
        trs.append(f"<tr>{cells}</tr>")
    return '<<table border="0" cellborder="0" cellspacing="0" cellpadding="3">' + "".join(trs) + "</table>>"


def profiles(o):
    """Signs grouped by (extent kind, end points, plates). Signs in a group share every relation drawn."""
    groups = OrderedDict()
    for c in sorted(o.main_codes(), key=natural):
        key = (o.extent_kind(c), tuple(o.ends_at(c)), tuple(o.supplements_allowed(c)))
        groups.setdefault(key, []).append(c)
    return [(f"g{i}", k, v) for i, (k, v) in enumerate(groups.items())]


def group_label(codes, plates=None) -> str:
    if len(codes) <= 2:
        head = [f"<b>{esc(c)}</b> {esc(EN_NAME.get(c, c))}" for c in codes]
    else:
        head = [f"<b>{esc(GROUP_GLOSS.get(codes[0], str(len(codes)) + ' signs'))}</b> ({len(codes)})"]
        head += [f'<font color="{GREY}">{esc(line)}</font>' for line in wrap(compress(codes))]
    if plates:
        head.append(f'<font color="{AMBER}" point-size="13">plates: {esc(", ".join(p[2:] for p in plates))}</font>')
    return "<" + "<br/>".join(head) + ">"


def endpoint_node(o, e: str) -> str:
    if e in o.entries:
        return (f'  {nid(e)} [label=<<b>{esc(e)}</b><br/>{esc(EN_NAME.get(e, e))}>, fillcolor="{DARK}", '
                f'fontcolor="white", color="{DARK}"];')
    return f'  {nid(e)} [label="{esc(EVENT_TEXT.get(e, e))}", shape=ellipse, style="filled", fillcolor="{MINT}"];'


def priority_rules(text: str):
    auth = sorted(re.findall(r"authority\((\w+),\s*(\d+)\)", text), key=lambda t: int(t[1]))
    whole = re.findall(r'prevails\(R1, R2\)\s*:-\s*reg_sign\(R1, "([^"]+)"\), reg_sign\(R2, "([^"]+)"\)', text)
    scoped = re.findall(r'prevails_on\(R1, R2, (\w+)\)\s*:-\s*reg_sign\(R1, "([^"]+)"\), reg_sign\(R2, "([^"]+)"\)', text)
    temporary = "temporary(X), not temporary(Y)" in text
    return [a for a, _ in auth], whole, [(a, b, asp) for asp, a, b in scoped], temporary


def zone_kinds_with_groups(o, groups):
    for kind in KIND_TEXT:
        members = [(g, k, v) for g, k, v in groups if k[0] == kind]
        if members:
            yield kind, members


# ---------------------------------------------------------------- overview
def overview(o, prio) -> str:
    L = header("overview", rankdir="TB", extra=", ranksep=1.3, nodesep=0.35")
    groups = profiles(o)
    ends = []
    for kind, members in zone_kinds_with_groups(o, groups):
        if kind == "marker":
            continue
        L.append(cluster(kind, KIND_TEXT[kind], GREEN))
        for g, k, codes in members:
            L.append(f"    {g} [label={group_label(codes, k[2])}];")
            ends += [e for e in k[1] if e not in ends]
        L.append("  }")
    markers = [c for c in sorted(o.main_codes(), key=natural) if o.extent_kind(c) == "marker"]
    L.append(cluster("end", "Where a zone can end: end signs (dark) and road events (green)"))
    for e in [e for e in ends if e not in o.entries] + markers:
        L.append("  " + endpoint_node(o, e))
    L.append("  }")
    # Three rows keep the picture close to slide proportions: segment signs above the end points,
    # the other zone kinds below them (their edges are drawn reversed so arrows still point at the end).
    first_end = nid(([e for e in ends if e not in o.entries] + markers)[0])
    for g, k, codes in groups:
        if k[0] == "marker":
            continue
        for e in k[1]:
            if k[0] == "segment":
                L.append(f'  {g} -> {nid(e)} [color="{GREEN}"];')
            else:
                L.append(f'  {nid(e)} -> {g} [color="{GREEN}", dir=back];')
        if not k[1]:
            L.append(f"  {first_end} -> {g} [style=invis];")
    code_group = {c: g for g, _, codes in groups for c in codes}
    _, whole, scoped, _ = prio
    # Priority edges carry no label (labels collide with cluster titles); a caption line names them.
    notes = []
    for a, b in whole:
        L.append(f'  {code_group[a]} -> {code_group[b]} [color="{RED}", penwidth=2, style=dashed, constraint=false];')
        notes.append(f"{a} overrides {b}")
    for a, b, aspect in scoped:
        L.append(f'  {code_group[a]} -> {code_group[b]} [color="{RED}", penwidth=2, style=dashed, constraint=false];')
        notes.append(f"{a} overrides {b} on {aspect} only")
    L.append(f'  label="Green arrow: the zone can end there.   Red dashed arrow: priority ({"; ".join(notes)}).   '
             f'Plates: the supplementary plates each sign accepts."; labelloc="b"; fontcolor="{GREY}";')
    L.append("}")
    return "\n".join(L) + "\n"


LANE = ("R.41", "P.127b", "P.127c", "DP.127")


def is_lane(c: str) -> bool:
    return c.startswith(LANE)


def overview_paper(o, prio) -> str:
    """The overview for the paper: same data, but the lane-specific signs (R.411-R.415, P.127b/c) and their end
    signs are collapsed into one node each, so the figure fits one page width."""
    L = header("overview_paper", rankdir="TB", extra=", ranksep=0.9, nodesep=0.3")
    groups = [(g, k, codes) for g, k, codes in profiles(o) if not any(is_lane(c) for c in codes)]
    lane = [c for c in sorted(o.main_codes(), key=natural) if is_lane(c) and o.extent_kind(c) == "segment"]
    lane_ends = sorted({e for c in lane for e in o.ends_at(c) if is_lane(e)}, key=natural)
    lane = [c for c in lane if c not in lane_ends]
    ends = []
    for kind, members in zone_kinds_with_groups(o, groups):
        if kind == "marker":
            continue
        L.append(cluster(kind, KIND_TEXT[kind], GREEN))
        for g, k, codes in members:
            L.append(f"    {g} [label={group_label(codes, k[2])}];")
            ends += [e for e in k[1] if e not in ends]
        if kind == "segment" and lane:
            L.append(f'    glane [label=<<b>Lane signs</b> ({len(lane)})<br/><font color="{GREY}">'
                     f'{esc(compress(lane))}</font>>];')
        L.append("  }")
    markers = [c for c in sorted(o.main_codes(), key=natural) if o.extent_kind(c) == "marker" and not is_lane(c)]
    L.append(cluster("end", "Where a zone can end: end signs (dark) and road events (green)"))
    for e in [e for e in ends if e not in o.entries] + markers:
        L.append("  " + endpoint_node(o, e))
    if lane_ends:
        L.append(f'  elane [label=<<b>End-of-lane signs</b> ({len(lane_ends)})<br/>{esc(compress(lane_ends))}>, '
                 f'fillcolor="{DARK}", fontcolor="white", color="{DARK}"];')
    L.append("  }")
    first_end = nid(([e for e in ends if e not in o.entries] + markers)[0])
    for g, k, codes in groups:
        if k[0] == "marker":
            continue
        for e in k[1]:
            if k[0] == "segment":
                L.append(f'  {g} -> {nid(e)} [color="{GREEN}"];')
            else:
                L.append(f'  {nid(e)} -> {g} [color="{GREEN}", dir=back];')
        if not k[1]:
            L.append(f"  {first_end} -> {g} [style=invis];")
    if lane:
        L.append(f'  glane -> elane [color="{GREEN}"];')
        if "intersection" in {e for c in lane for e in o.ends_at(c)}:
            L.append(f'  glane -> {nid("intersection")} [color="{GREEN}"];')
    code_group = {c: g for g, _, codes in groups for c in codes}
    _, whole, scoped, _ = prio
    notes = []
    for a, b in whole:
        if a in code_group and b in code_group:
            L.append(f'  {code_group[a]} -> {code_group[b]} [color="{RED}", penwidth=2, style=dashed, constraint=false];')
            notes.append(f"{a} overrides {b}")
    for a, b, aspect in scoped:
        if a in code_group and b in code_group:
            L.append(f'  {code_group[a]} -> {code_group[b]} [color="{RED}", penwidth=2, style=dashed, constraint=false];')
            notes.append(f"{a} overrides {b} on {aspect} only")
    L.append("}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- layer 1: catalogue
def layer1(o) -> str:
    L = header("layer1_catalogue", extra=", ranksep=0.8")
    unmapped = yaml.safe_load((ROOT / "ontology" / "unmapped.yaml").read_text(encoding="utf-8"))
    cm = o.class_map()
    per_code = {}
    for code in cm.values():
        per_code[code] = per_code.get(code, 0) + 1
    n_classes = len(cm) + sum(len(v or []) for v in unmapped.values())
    L.append(f'  classes [label="{n_classes} sign classes\\nin the public\\ndetector dataset", fillcolor="{MINT}"];')
    L.append(f'  mapped [label="{len(cm)} classes\\nmapped to a\\nQCVN code", fillcolor="{MINT}"];')
    L.append("  classes -> mapped;")
    utext = {"needs_code": "still need a code lookup", "out_of_scope_m1": "outside this milestone",
             "not_a_sign": "are traffic lights"}
    L.append(cluster("unmapped", "Not in the ontology yet (each with a reason)", GREY))
    for k, v in unmapped.items():
        L.append(f'  u_{k} [label="{len(v or [])} {utext.get(k, k)}", color="{LIGHT_GREY}", fontcolor="{GREY}"];')
    L.append("  }")
    for k in unmapped:
        L.append(f'  classes -> u_{k} [color="{LIGHT_GREY}"];')
    by_group = OrderedDict()
    for c in sorted(o.main_codes(), key=natural):
        by_group.setdefault(o.entries[c]["group"], []).append(c)
    for grp, codes in by_group.items():
        rows = [(c, f"x{per_code[c]}" if per_code.get(c) else "none yet") for c in codes]
        L.append(f'  grp_{grp} [label={table(rows, f"{GROUP_TEXT[grp]}: {len(codes)}", cols=5 if len(rows) > 8 else 1)}];')
        L.append(f"  mapped -> grp_{grp};")
    supps = sorted(o.supplement_codes(), key=natural)
    rows = [(s, EN_NAME.get(s, s), READ_BY.get(o.entries[s]["read_by"], o.entries[s]["read_by"])) for s in supps]
    L.append(f'  plates [label="Plates under\\na main sign", fillcolor="{AMBER_BG}", color="{AMBER}"];')
    L.append(f'  grp_supplement [label={table(rows, GROUP_TEXT["supplement"] + ": " + str(len(supps)), cols=2)}, '
             f'fillcolor="{AMBER_BG}", color="{AMBER}"];')
    L.append("  plates -> grp_supplement;")
    L.append('  { rank=same; classes; plates; }')
    params = [(cls, o.params_for_class(cls)) for cls in cm if o.params_for_class(cls)]
    if params:
        vals = sorted(v for _, p in params for v in p.values())
        key, code = list(params[0][1])[0], cm[params[0][0]]
        L.append(f'  params [label="{len(params)} classes of {code} also give a value:\\n{key} = {vals[0]} ... {vals[-1]}", '
                 f'shape=note, style="filled", fillcolor="white", color="{GREY}"];')
        L.append(f'  grp_{o.entries[code]["group"]} -> params [style=dashed, arrowhead=none];')
    L.append("}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- layer 2: meaning
def layer2(o) -> str:
    L = header("layer2_meaning", rankdir="TB", extra=", ranksep=0.5")
    by = OrderedDict()
    for c in sorted(o.main_codes(), key=natural):
        by.setdefault(o.entries[c]["norm"]["deontic"], []).append(c)
    L.append(f'  sign [label="Each main sign has a norm: what it forbids or requires, and the action it is about", fillcolor="{MINT}"];')
    for d, codes in by.items():
        rows = []
        for c in codes:
            n = o.entries[c]["norm"]
            p = n.get("param")
            rows.append((c, n.get("action", "") + (f" ({', '.join(p)})" if p else "")))
        title = f"{DEONTIC_TEXT.get(d, d)}: {len(codes)} sign" + ("s" if len(codes) != 1 else "")
        L.append(f'  d_{d} [label={table(rows, title, cols=3 if len(rows) > 8 else 1)}];')
        L.append(f"  sign -> d_{d};")
    L.append("}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- layer 3: supplementary plates
# Layers 3 and 4 show one sign as a worked example (all signs at once is too dense); every sign follows the
# same pattern, and the ontology browser (tools/ontology_browser) shows the rest.
EXAMPLE = "P.130"


def example_node(o, code: str) -> str:
    return (f'  ex [label=<<b>{esc(code)}</b><br/>{esc(EN_NAME.get(code, code))}>, fillcolor="{MINT}", '
            f'color="{GREEN}", penwidth=2];')


def layer3(o) -> str:
    code = EXAMPLE
    L = header("layer3_plates", extra=", ranksep=0.9, nodesep=0.18")
    L.append(example_node(o, code))
    for s in o.supplements_allowed(code):
        e = o.entries[s]
        f = f"f_{e['modifies']}"
        L.append(f'  {nid(s)} [label=<<b>{esc(s)}</b> {esc(EN_NAME.get(s, s))}<br/>'
                 f'<font color="{GREY}" point-size="13">read by {esc(READ_BY.get(e["read_by"], e["read_by"]))}</font>>, '
                 f'fillcolor="{AMBER_BG}", color="{AMBER}"];')
        L.append(f'  {f} [label="sets: {esc(FIELD_TEXT.get(e["modifies"], e["modifies"]))}", style="rounded", color="{AMBER}"];')
        L.append(f'  ex -> {nid(s)} [color="{AMBER}", label="accepts"];')
        L.append(f'  {nid(s)} -> {f} [color="{AMBER}"];')
    L.append(f'  label="Example: {code}. Every sign lists the plates it accepts; the form check rejects any other plate."; '
             f'labelloc="b"; fontcolor="{GREY}";')
    L.append("}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- layer 4: extent
def layer4(o) -> str:
    code = EXAMPLE
    kind = o.extent_kind(code)
    L = header("layer4_extent", extra=", ranksep=1.0, nodesep=0.25")
    L.append(f'  k [label="{esc(KIND_TEXT[kind])}", fillcolor="{MINT}"];'.replace("\n", "\\n"))
    L.append(example_node(o, code))
    L.append('  k -> ex [label="kind of zone", dir=back];')
    L.append(cluster("end", "Ends the zone: the first of these the car reaches", GREEN))
    right = [nid(e) for e in o.ends_at(code)]
    for e in o.ends_at(code):
        L.append("  " + endpoint_node(o, e))
    if "S.501" in o.supplements_allowed(code):
        L.append(f'  length [label="End of the length on plate S.501\\n(only if the plate is there)", shape=ellipse, style="filled", '
                 f'fillcolor="{AMBER_BG}", color="{AMBER}"];')
        right.append("length")
    L.append("  }")
    # events that never end a zone (Art. 26.9) get their own panel in the same column, below the end points
    ev = o.schema.get("event_types", {})
    passes = [e for e, spec in ev.items() if (spec or {}).get("terminates") is False]
    if passes:
        L.append(cluster("pass", "Does NOT end the zone: the car passes, the ban continues", RED) + ' labelloc="b";')
        for e in passes:
            L.append(f'  no_{e} [label="{esc(EVENT_TEXT.get(e, e))} (Art. 26.9)", shape=ellipse, style="filled,dashed", '
                     f'fillcolor="white", color="{RED}", fontcolor="{RED}"];')
            right.append(f"no_{e}")
        L.append("  }")
    L.append("  { rank=same; " + "; ".join(right) + "; }")
    for e in o.ends_at(code):
        L.append(f'  ex -> {nid(e)} [color="{GREEN}"];')
    if "S.501" in o.supplements_allowed(code):
        L.append(f'  ex -> length [color="{AMBER}", style=dashed];')
    for e in passes:
        L.append(f'  ex -> no_{e}:w [color="{RED}", style=dashed];')
    L.append(f'  label="Example: {code}. The kind of zone decides which end points are valid; the logic rules take the first one."; '
             f'labelloc="b"; fontcolor="{GREY}";')
    L.append("}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- layer 5: events
def layer5(o) -> str:
    L = header("layer5_events", extra=", ranksep=0.8")
    ev = o.schema["event_types"]
    users = {}
    for c in o.main_codes():
        for e in o.ends_at(c):
            users.setdefault(e, []).append(c)
    L.append(cluster("generic", "Road events the system looks for"))
    for e, spec in ev.items():
        terminates = spec.get("terminates", True)
        if e == "video_end":
            role = "the zone is still open when the video stops"
        elif not terminates:
            role = "does NOT end a zone (Art. 26.9)"
        else:
            role = "<br/>".join(esc(x) for x in wrap("ends the zone of " + compress(sorted(users.get(e, []), key=natural)), 40))
        seen = {True: "yes", False: "no"}.get(spec.get("observable"), spec.get("observable"))
        note = "modelling assumption, to be reviewed" if spec.get("inferred") else f"visible on camera: {seen}"
        role = role if "<br/>" in role else esc(role)
        style = f'style="rounded,filled,dashed", color="{RED}", fillcolor="white"' if not terminates else \
            f'style="rounded,filled", color="{GREEN}", fillcolor="{MINT}"'
        L.append(f'  {nid(e)} [label=<<b>{esc(EVENT_TEXT.get(e, e))}</b><br/>{role}<br/>'
                 f'<font color="{GREY}" point-size="13">{esc(note)}</font>>, {style}];')
    L.append("  { rank=same; " + " ".join(nid(e) for e in ev) + "; }")
    L.append("  }")
    enders = [c for c in sorted(o.main_codes(), key=natural) if o.terminates(c)]
    for c in enders:   # keeps the two clusters side by side: events | end signs | what they end
        L.append(f"  {nid(list(ev)[len(ev) // 2])} -> {nid(c)} [style=invis];")
    L.append(cluster("enders", "End signs and the signs they end"))
    for c in enders:
        L.append("  " + endpoint_node(o, c))
        rows = [(t, EN_NAME.get(t, t) + ("" if t in o.entries else " (no entry yet)")) for t in o.terminates(c)]
        L.append(f'  t_{nid(c)} [label={table(rows, cols=2 if len(rows) > 5 else 1)}];')
        L.append(f'  {nid(c)} -> t_{nid(c)} [label="ends", color="{DARK}"];')
    L.append("  }")
    L.append("}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- layer 6: priority
def layer6(o, prio) -> str:
    auth, whole, scoped, temporary = prio
    L = header("layer6_priority", extra=", ranksep=0.45")
    L.append(cluster("auth", "Art. 4.1: when signals disagree, the higher one wins"))
    for a in auth:
        L.append(f'  a_{a} [label="{AUTHORITY_TEXT.get(a, a)}"];')
    for a, b in zip(auth, auth[1:]):
        L.append(f'  a_{a} -> a_{b} [label="beats", color="{RED}"];')
    L.append("  }")
    if temporary:
        L.append(cluster("tmp", "Art. 4.2: two signals of the same kind"))
        L.append('  tmp [label="Temporary signal"]; fixed [label="Fixed signal"];')
        L.append(f'  tmp -> fixed [label="beats", color="{RED}"];')
        L.append("  }")
    L.append(cluster("signs", "Between two signs whose zones overlap"))
    seen = []
    for a, b in whole + [(a, b) for a, b, _ in scoped]:
        for c in (a, b):
            if c not in seen:
                seen.append(c)
                L.append(f'  s_{nid(c)} [label=<<b>{esc(c)}</b><br/>{esc(EN_NAME.get(c, c))}>];')
    for a, b in whole:
        L.append(f'  s_{nid(a)} -> s_{nid(b)} [label="beats ({PRIORITY_SOURCE.get((a, b), "")})", color="{RED}"];')
    for a, b, asp in scoped:
        L.append(f'  s_{nid(a)} -> s_{nid(b)} [label="beats on {asp} only;\\n{b} keeps its other rules\\n({PRIORITY_SOURCE.get((a, b), "")})", '
                 f'color="{RED}", style=dashed];')
    L.append("  }")
    L.append("}")
    return "\n".join(L) + "\n"


def build():
    o = load_ontology(ROOT / "ontology")
    prio = priority_rules((ROOT / "asp" / "priority.lp").read_text(encoding="utf-8"))
    missing = [c for c in list(o.main_codes()) + list(o.supplement_codes()) if c not in EN_NAME]
    if missing:
        print(f"note: no English gloss for {missing}; the code is shown instead", file=sys.stderr)
    return OrderedDict([
        ("overview", overview(o, prio)), ("overview_paper", overview_paper(o, prio)), ("layer1_catalogue", layer1(o)), ("layer2_meaning", layer2(o)),
        ("layer3_plates", layer3(o)), ("layer4_extent", layer4(o)), ("layer5_events", layer5(o)),
        ("layer6_priority", layer6(o, prio)),
    ])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="only compare the .dot files with the ontology")
    args = ap.parse_args()
    graphs = build()
    if args.check:
        stale = [n for n, dot in graphs.items()
                 if not (OUT / f"{n}.dot").exists() or (OUT / f"{n}.dot").read_text(encoding="utf-8") != dot]
        if stale:
            print(f"out of date: {stale}; run python scripts/ontology_graph.py", file=sys.stderr)
            return 1
        print(f"{len(graphs)} ontology graphs up to date")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    dot = shutil.which("dot")
    for name, src in graphs.items():
        with open(OUT / f"{name}.dot", "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        if dot:
            subprocess.run([dot, "-Tsvg", str(OUT / f"{name}.dot"), "-o", str(OUT / f"{name}.svg")], check=True)
            subprocess.run([dot, "-Tpng", "-Gdpi=150", str(OUT / f"{name}.dot"), "-o", str(OUT / f"{name}.png")], check=True)
    print(f"wrote {len(graphs)} graphs to {OUT.relative_to(ROOT)}" + ("" if dot else " (.dot only: Graphviz not found)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
