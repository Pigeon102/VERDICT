"""Write fig_onto_overview.tex: the whole ontology as one graph (centre, eight hubs, one leaf per entry or value).

    python make_onto_overview.py        (run from figures/src; reads ontology/entries/*.yaml of the repository)

Leaves are read from the entries, so the picture matches the data: every sign entry is a dot under its family, every
supplementary plate, zone kind, ending event and norm value that the entries use is a labelled leaf.
"""
from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[5]
ENT = ROOT / "ontology" / "entries"
OUT = Path(__file__).with_name("fig_onto_overview.tex")

COL = {"src": "8A8A8A", "sign": "2A78D6", "plate": "EB6834", "change": "C99A1A", "kind": "1BAF7A", "event": "0E8A8A",
       "norm": "8E6CC0", "prio": "D6322B"}
EVENT_TEXT = {"intersection": "junction", "designated_stop_area": "stopping area", "same_family_sign": "same family",
              "minor_access": "alley (no end)"}
KIND_TEXT = {"segment": "segment", "at_junction": "at junction", "road_entry": "road entry", "distance": "distance",
             "area": "area", "marker": "marker"}
FIELD_TEXT = {"S.501": "zone length", "S.502": "start offset", "S.503": "direction", "S.504": "lane",
              "S.505a": "vehicles", "S.508": "time", "S.509": "text"}


def main() -> None:
    fam = defaultdict(list)
    kinds, events, norms, plates = set(), set(), set(), []
    for f in sorted(ENT.glob("*.yaml")):
        y = yaml.safe_load(f.read_text(encoding="utf-8"))
        fam[y["group"]].append(y["code"])
        if y["group"] == "supplement":
            plates.append(y["code"])
            continue
        ext = y.get("extent") or {}
        if ext.get("kind"):
            kinds.add(ext["kind"])
        for e in ext.get("ends_at") or []:
            events.add(EVENT_TEXT.get(e, "end sign" if e[:2] in ("DP", "R.") and e != "DP.135" else e))
        if (y.get("norm") or {}).get("deontic"):
            norms.add(y["norm"]["deontic"])
    events.add("alley (no end)")
    hubs = [  # name, colour key, angle, leaves
        ("QCVN 41:2024 text", "src", 160, ["Art. 4.1", "Art. 26.3", "Art. 26.5", "Art. 26.8", "Art. 26.9", "App. B", "App. D.17", "App. F"]),
        ("Road signs", "sign", 115, None),
        ("Supplementary plates", "plate", 62, plates),
        ("What a plate sets", "change", 20, [FIELD_TEXT[p] for p in plates if p in FIELD_TEXT]),
        ("Kinds of zone", "kind", -22, [KIND_TEXT[k] for k in KIND_TEXT if k in kinds]),
        ("Zone-ending events", "event", -65, sorted(events)),
        ("Norms", "norm", -108, sorted(norms)),
        ("Signals and priority", "prio", -150, ["officer", "light", "sign", "marking", "device"]),
    ]
    cx, cy, rx, ry = 8.8, -3.5, 5.6, 2.6
    L = [r"\documentclass[tikz,border=2pt]{standalone}", r"\usepackage{mathptmx}", r"\usepackage[T1]{fontenc}",
         r"\usepackage{xcolor}", r"\usetikzlibrary{calc,arrows.meta}"]
    L += [rf"\definecolor{{c{k}}}{{HTML}}{{{v}}}" for k, v in COL.items()]
    L += [r"\tikzset{hub/.style={draw=black!70,fill=white,rounded corners=4pt,line width=0.5pt,font=\scriptsize\bfseries,inner sep=2.5pt,align=center},",
          r"  leaf/.style={circle,inner sep=0pt,minimum size=1.4mm},",
          r"  ll/.style={font=\tiny,inner sep=1pt,text=black!80},",
          r"  edge/.style={black!35,line width=0.4pt},", r"  spoke/.style={black!55,line width=0.7pt}}",
          r"\begin{document}", r"\begin{tikzpicture}[x=1cm,y=1cm]"]
    L.append(rf"\node[hub,fill=black!85,text=white,font=\footnotesize\bfseries] (C) at ({cx},{cy}) {{Ontology}};")
    for name, key, ang, leaves in hubs:
        a = math.radians(ang)
        hx, hy = cx + rx * math.cos(a), cy + ry * math.sin(a)
        hid = key
        L.append(rf"\draw[spoke] (C) -- ({hx:.2f},{hy:.2f});")
        if leaves is None:  # road signs: three family hubs, one dot per entry
            L.append(rf"\node[hub,draw=c{key}] ({hid}) at ({hx:.2f},{hy:.2f}) {{{name}}};")
            for k, (g, lab, da) in enumerate((("prohibition", "P", 55), ("mandatory", "R", 0), ("end_prohibition", "DP", -55))):
                sa = a + math.radians(da)
                sx, sy = hx + 1.95 * math.cos(sa), hy + 1.05 * math.sin(sa)
                L.append(rf"\draw[edge] ({hid}) -- ({sx:.2f},{sy:.2f});")
                codes = fam[g]
                n = len(codes)
                for j, _ in enumerate(codes):
                    t = 2 * math.pi * j / n
                    r = 0.62 if n > 15 else 0.5
                    px, py = sx + r * math.cos(t), sy + 0.72 * r * math.sin(t)
                    L.append(rf"\draw[edge] ({sx:.2f},{sy:.2f}) -- ({px:.2f},{py:.2f}); \node[leaf,fill=c{key}] at ({px:.2f},{py:.2f}) {{}};")
                L.append(rf"\node[hub,font=\scriptsize,inner sep=1.5pt] at ({sx:.2f},{sy:.2f}) {{{lab} ({n})}};")
            continue
        n = len(leaves)
        spread = min(170, 26 * (n - 1))
        for j, lab in enumerate(leaves):
            t = a + math.radians((-spread / 2 + spread * j / max(1, n - 1)) if n > 1 else 0)
            px, py = hx + 1.6 * math.cos(t), hy + 1.05 * math.sin(t)
            col = "cprio" if lab == "alley (no end)" else f"c{key}"
            L.append(rf"\draw[edge] ({hx:.2f},{hy:.2f}) -- ({px:.2f},{py:.2f}); \node[leaf,fill={col}] (l) at ({px:.2f},{py:.2f}) {{}};")
            deg = math.degrees(t) % 360
            anchor = "west" if deg < 80 or deg > 280 else ("east" if 100 < deg < 260 else ("south" if deg <= 100 else "north"))
            L.append(rf"\node[ll,anchor={anchor}] at (l.{'east' if anchor == 'west' else 'west' if anchor == 'east' else 'north' if anchor == 'south' else 'south'}) {{{lab}}};")
        L.append(rf"\node[hub,draw=c{key}] ({hid}) at ({hx:.2f},{hy:.2f}) {{{name}}};")
    cross = [("sign", "kind", "creates"), ("sign", "norm", "has"), ("sign", "plate", "accepts"), ("plate", "change", "sets"),
             ("kind", "event", "ends at"), ("src", "sign", "cites"), ("prio", "sign", "ranks")]
    bend = {"ranks": "bend right=35", "cites": "bend left=12"}
    for a_, b_, lab in cross:
        L.append(rf"\draw[black!45,dashed,line width=0.5pt,-{{Latex[length=1.4mm]}}] ({a_}) to[{bend.get(lab, 'bend left=12')}] "
                 rf"node[font=\tiny,fill=white,inner sep=0.8pt,text=black!60,pos=0.62] {{{lab}}} ({b_});")
    L += [r"\end{tikzpicture}", r"\end{document}"]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
