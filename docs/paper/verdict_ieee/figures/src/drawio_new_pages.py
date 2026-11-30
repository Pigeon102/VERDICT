"""Extra draw.io pages for the figures added later: ontology overview, main pipeline, perception, teaser, qualitative.

Imported by make_drawio.py; every function returns one Page. Coordinates are in cm with y pointing up, as in the TikZ sources.
"""
from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

import yaml

from make_drawio import FONT, Page

ROOT = Path(__file__).resolve().parents[5]
HUBCOL = {"src": "#8A8A8A", "sign": "#2A78D6", "plate": "#EB6834", "change": "#C99A1A", "kind": "#1BAF7A",
          "event": "#0E8A8A", "norm": "#8E6CC0", "prio": "#D6322B"}


def _box(p, xc, yc, w, h, txt, fill="#FFFFFF", stroke="#4D4D4D", font="#000000", bold=False, align="center"):
    v = f"<b>{txt}</b>" if bold else txt
    return p.vertex(xc - w / 2, yc + h / 2, xc + w / 2, yc - h / 2, v,
                    f"rounded=1;arcSize=12;whiteSpace=wrap;html=1;strokeColor={stroke};fillColor={fill};fontColor={font};align={align};spacing=2;{FONT}")


def _dot(p, xc, yc, col, r=0.07):
    return p.vertex(xc - r, yc + r, xc + r, yc - r, "", f"ellipse;html=1;strokeColor=none;fillColor={col};")


def onto_overview() -> Page:
    p = Page("Ontology overview")
    fam = defaultdict(list)
    kinds, events, norms, plates = set(), set(), set(), []
    ev_text = {"intersection": "junction", "designated_stop_area": "stopping area", "same_family_sign": "same family"}
    for f in sorted((ROOT / "ontology" / "entries").glob("*.yaml")):
        y = yaml.safe_load(f.read_text(encoding="utf-8"))
        fam[y["group"]].append(y["code"])
        if y["group"] == "supplement":
            plates.append(y["code"])
            continue
        ext = y.get("extent") or {}
        if ext.get("kind"):
            kinds.add(ext["kind"])
        for e in ext.get("ends_at") or []:
            events.add(ev_text.get(e, "end sign" if e[:2] in ("DP", "R.") and e != "DP.135" else e))
        if (y.get("norm") or {}).get("deontic"):
            norms.add(y["norm"]["deontic"])
    events.add("alley (no end)")
    fields = {"S.501": "zone length", "S.502": "start offset", "S.503": "direction", "S.504": "lane", "S.505a": "vehicles",
              "S.508": "time", "S.509": "text"}
    hubs = [("QCVN 41:2024 text", "src", 160, ["Art. 4.1", "Art. 26.3", "Art. 26.5", "Art. 26.8", "Art. 26.9", "App. B", "App. D.17", "App. F"]),
            ("Road signs", "sign", 115, None), ("Supplementary plates", "plate", 62, plates),
            ("What a plate sets", "change", 20, [fields[x] for x in plates if x in fields]),
            ("Kinds of zone", "kind", -22, sorted(kinds)), ("Zone-ending events", "event", -65, sorted(events)),
            ("Norms", "norm", -108, sorted(norms)), ("Signals and priority", "prio", -150, ["officer", "light", "sign", "marking", "device"])]
    cx, cy, rx, ry = 8.8, -3.5, 5.6, 2.6
    c = _box(p, cx, cy, 1.6, 0.5, "Ontology", fill="#262626", stroke="#262626", font="#FFFFFF", bold=True)
    ids = {}
    for name, key, ang, leaves in hubs:
        a = math.radians(ang)
        hx, hy = cx + rx * math.cos(a), cy + ry * math.sin(a)
        h = _box(p, hx, hy, 2.6, 0.45, name, stroke=HUBCOL[key], bold=True)
        ids[key] = h
        p.edge(c, h, style="endArrow=none;strokeColor=#808080;")
        if leaves is None:
            for g, lab, da in (("prohibition", "P", 55), ("mandatory", "R", 0), ("end_prohibition", "DP", -55)):
                sa = a + math.radians(da)
                sx, sy = hx + 1.95 * math.cos(sa), hy + 1.05 * math.sin(sa)
                sub = _box(p, sx, sy, 0.8, 0.32, f"{lab} ({len(fam[g])})")
                p.edge(h, sub, style="endArrow=none;strokeColor=#B0B0B0;")
                n = len(fam[g])
                for j in range(n):
                    t = 2 * math.pi * j / n
                    r = 0.62 if n > 15 else 0.5
                    _dot(p, sx + r * math.cos(t), sy + 0.72 * r * math.sin(t), HUBCOL[key])
            continue
        n = len(leaves)
        spread = min(170, 26 * (n - 1))
        for j, lab in enumerate(leaves):
            t = a + math.radians((-spread / 2 + spread * j / max(1, n - 1)) if n > 1 else 0)
            px, py = hx + 1.6 * math.cos(t), hy + 1.05 * math.sin(t)
            d = _dot(p, px, py, HUBCOL["prio"] if lab == "alley (no end)" else HUBCOL[key])
            p.edge(h, d, style="endArrow=none;strokeColor=#B0B0B0;")
            right = math.cos(t) >= 0
            x0 = px + 0.1 if right else px - 1.6
            p.text(x0, py + 0.15, x0 + 1.5, py - 0.15, f"<font style=\"font-size:8px\">{lab}</font>", "left" if right else "right")
    for a_, b_, lab in (("sign", "kind", "creates"), ("sign", "norm", "has"), ("sign", "plate", "accepts"), ("plate", "change", "sets"),
                        ("kind", "event", "ends at"), ("src", "sign", "cites"), ("prio", "sign", "ranks")):
        p.edge(ids[a_], ids[b_], lab, style="curved=1;dashed=1;strokeColor=#909090;labelBackgroundColor=#FFFFFF;")
    return p


def main_pipeline() -> Page:
    p = Page("Main pipeline (perception + latent)")
    for k, f in enumerate(("v_600.jpg", "v_672.jpg", "v_747.jpg")):
        p.image(0.85 + 0.1 * k, -1.5 - 0.15 * k, f, width=1.7)
    p.text(0.05, -2.3, 1.95, -2.7, "dashcam video")
    p.band(2.25, 0.3, 5.35, -4.4, "blue", "Perception (0.27B)")
    for t, y in (("P1 detector and tracker", -0.75), ("P2 code classifier", -1.45), ("P3 pass-frame estimator", -2.15),
                 ("P0 segmentation", -2.95), ("P4 junction candidates", -3.65)):
        p.card(2.5, y + 0.2, 5.1, y - 0.2, t)
    p.free_edge((1.95, -2.0), (2.25, -2.0))
    p.band(5.6, 0.3, 8.9, -4.4, "green", "Latent hub (trained)")
    se = p.card(5.7, -0.8, 7.1, -1.4, "sign expert MLP")
    je = p.card(5.7, -3.0, 7.1, -3.6, "junction expert MLP")
    pj = p.card(7.47, -0.4, 8.77, -4.0, "projection<br><br>Linear<br>LayerNorm<br>gate")
    p.text(5.75, -1.8, 7.15, -2.6, "<font style=\"font-size:8px\">inputs: crops, probabilities, box; 18 statistics x 9 frames</font>")
    p.edge(se, pj, style="exitX=1;exitY=0.5;entryX=0;entryY=0.19;")
    p.edge(je, pj, style="exitX=1;exitY=0.5;entryX=0;entryY=0.8;")
    p.free_edge((5.35, -1.1), (5.8, -1.1)); p.free_edge((5.35, -3.3), (5.8, -3.3))
    p.band(9.15, 0.3, 13.0, -2.3, "grey", "VLM")
    vlm = p.card(9.32, -0.4, 12.82, -2.15, "")
    for x, lab, col in ((9.65, "", "#FFFFFF"), (10.0, "s", "#B4CDF0"), (10.35, "s", "#B4CDF0"), (10.7, "j", "#F6C3AE"), (11.05, "j", "#F6C3AE"),
                        (11.4, "r", "#F6EEDC"), (11.75, "r", "#F6EEDC"), (12.1, "", "#D9D9D9"), (12.45, "", "#D9D9D9")):
        p.vertex(x - 0.16, -0.59, x + 0.16, -0.91, lab, f"rounded=1;html=1;strokeColor=#666666;fillColor={col};fontSize=8;")
    p.vertex(9.47, -1.32, 12.67, -1.78, "decoder, LoRA r=16", f"rounded=1;html=1;strokeColor=#4D4D4D;fillColor=#ECECEC;{FONT}")
    p.text(9.4, -1.83, 12.8, -2.1, "<font style=\"font-size:8px\">s, j: soft tokens; grey: image; r: rules</font>")
    p.free_edge((8.77, -0.75), (9.32, -0.75))
    p.free_edge((1.05, -1.0), (12.27, -0.58), points=[(1.05, 0.6), (12.27, 0.6)])
    p.text(5.0, 0.95, 7.0, 0.65, "<font style=\"font-size:8px\">crops and frames</font>")
    p.band(9.15, -2.55, 13.0, -5.15, "gold", "Ontology (QCVN 41:2024)")
    oc = p.vertex(10.69, -3.74, 11.31, -4.36, "sign", f"ellipse;html=1;strokeColor=#4D4D4D;fillColor=#FFFFFF;fontSize=8;")
    for x, y, lab in ((9.75, -3.6, "plate"), (10.35, -3.5, "norm"), (11.75, -3.5, "zone"), (12.35, -3.95, "end"),
                      (12.0, -4.75, "priority"), (9.95, -4.75, "source"), (9.65, -4.1, "")):
        n = p.vertex(x - 0.15, y + 0.15, x + 0.15, y - 0.15, "", "ellipse;html=1;strokeColor=#4D4D4D;fillColor=#FFFFFF;")
        p.edge(oc, n, style="endArrow=none;strokeColor=#808080;")
        if lab:
            p.text(x - 0.6, y + 0.45, x + 0.6, y + 0.17, f"<font style=\"font-size:8px\">{lab}</font>")
    p.free_edge((11.07, -2.55), (11.07, -2.15), label="rules in the prompt")
    p.band(13.25, 0.3, 17.0, -5.15, "green", "ASP (clingo)")
    fm = p.card(13.5, -0.55, 16.7, -1.35, "<b>forms</b>: S25 governs the ego road: yes; J81 is a junction: 0.41", "left")
    asp = p.card(13.5, -1.85, 16.7, -3.25, "zone(s25,29.7,52.1).<br>zone_end(s25,j81).<br>relation(s24,s25, overlap).", "left", mono=True)
    p.image(15.1, -4.05, "q_verdict_1000.jpg", width=3.2)
    p.free_edge((12.82, -1.25), (13.5, -1.25))
    p.edge(fm, asp, style="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
    p.free_edge((15.1, -3.25), (15.1, -3.4))
    p.free_edge((13.0, -3.0), (13.5, -3.0), dashed=True, label="rules")
    p.free_edge((3.8, -4.4), (16.7, -2.55), points=[(3.8, -5.45), (17.25, -5.45), (17.25, -2.55)], dashed=True, red=True)
    p.text(5.0, -5.3, 12.0, -5.65, "codes and pass frames go straight to ASP; the VLM cannot change them", color="#D6322B")
    return p


def perception() -> Page:
    p = Page("Perception modules")
    mods = [("P1 Sign detector and tracker", "finds every sign in each frame and links them into tracks", "one track per sign: S24, S25", [("m_p1.jpg", 1.625, 2.95, None)]),
            ("P2 Code classifier", "re-reads the code from the crops of a track", "S25: P.131a, 0.99 (the detector said P.130)", [("p_crop_left.jpg", 1.1, None, 1.3), ("p_crop_right.jpg", 2.2, None, 1.3)]),
            ("P3 Pass-frame estimator", "finds when the car passes the pole: last frame of the track plus a learned offset", "S25 passed at frame 738 (29.7 s)", [("m_p3.jpg", 1.625, 2.95, None)]),
            ("P0 Road segmentation", "labels road, sidewalk and crosswalk in every tenth frame", "road layout per frame", [("m_p0.jpg", 1.625, 2.95, None)]),
            ("P4 Junction candidates", "proposes a candidate where a crosswalk appears or the road reaches the image edge", "J80 at 46.1 s, J81 at 52.1 s", [("p_junction_1150.jpg", 0.9, 1.45, None), ("p_junction_1280.jpg", 2.4, 1.45, None)])]
    for k, (title, job, out, imgs) in enumerate(mods):
        x = 3.45 * k
        p.band(x, 0, x + 3.25, -4.3, "blue")
        p.text(x + 0.15, -0.1, x + 3.1, -0.45, f"<b>{title}</b>", "left")
        p.text(x + 0.15, -0.45, x + 3.1, -1.25, job, "left")
        for f, dx, w, h in imgs:
            p.image(x + dx, -2.05, f, width=w, height=h)
        p.card(x + 0.15, -3.05, x + 3.1, -3.95, f"<b>output</b>  {out}", "left")
        if k < 4:
            p.free_edge((x + 3.25, -2.05), (x + 3.45, -2.05))
    return p


def teaser() -> Page:
    p = Page("Teaser (Fig. 1)")
    caps = {"672": "<b>First seen.</b> Two P.131a no-parking signs, one on each kerb",
            "747": "<b>Passed.</b> The zone starts here, not where the sign was first seen",
            "1000": "<b>In force.</b> The signs are out of view but the rule still applies",
            "1150": "<b>Mid-block crossing.</b> Not an intersection, so the zone continues",
            "1255": "<b>Intersection.</b> The zone ends, as QCVN 41:2024 prescribes"}
    for k, f in enumerate(("672", "747", "1000", "1150", "1255")):
        x = 3.62 * k
        p.image(x + 1.75, -0.8, f"t_{f}.jpg", width=3.5)
        p.text(x, -1.7, x + 3.5, -2.6, caps[f])
    p.free_edge((3.62, 0.18), (14.63, 0.18))
    p.text(7.0, 0.6, 11.5, 0.25, "no parking in force, 20 s", color="#2A78D6")
    return p


def qualitative() -> Page:
    p = Page("Qualitative comparison")
    rows = [("gold", "Gold zone"), ("verdict", "VERDICT"), ("perception", "Perception and rules"), ("vlm", "VLM alone 27B")]
    for r, (key, name) in enumerate(rows):
        y = -1.45 * r
        p.text(0, y - 0.4, 2.0, y - 0.9, name, "right")
        for k, f in enumerate(("747", "1000", "1150", "1200", "1280")):
            p.image(2.2 + 3.25 * k + 1.575, y - 0.65, f"q_{key}_{f}.jpg", width=3.15)
    return p
