"""Write the paper figures (Fig. 2, 3, 5, 7) as one editable draw.io file, one page per figure.

    python make_drawio.py            (run from figures/src; writes ../verdict_figures.drawio)

The layout follows the TikZ sources in this folder (coordinates in cm, y pointing up as in TikZ). Images are embedded, so the
.drawio file opens on its own in draw.io / diagrams.net. The TikZ PDFs stay the versions used by the paper.
"""
from __future__ import annotations

import base64
import html
from pathlib import Path

from PIL import Image

FIG = Path(__file__).resolve().parents[1]
PX = 40.0  # pixels per cm
FONT = "fontFamily=Times New Roman;fontSize=10;"
COL = {"blue": "#E4EBF7", "gold": "#F6EEDC", "green": "#E3F1E6", "grey": "#ECECEC", "chipblue": "#C9D9F0", "chiporange": "#F6D3C3"}
EDGE = "endArrow=block;endFill=1;endSize=5;strokeColor=#4D4D4D;strokeWidth=1.2;html=1;"


class Page:
    def __init__(self, name: str):
        self.name, self.cells, self.n = name, [], 1

    def _id(self) -> str:
        self.n += 1
        return f"c{self.n}"

    def _geo(self, x0, y0, x1, y1):
        return f'<mxGeometry x="{x0 * PX:.1f}" y="{-y0 * PX:.1f}" width="{(x1 - x0) * PX:.1f}" height="{(y0 - y1) * PX:.1f}" as="geometry"/>'

    def vertex(self, x0, y0, x1, y1, value: str, style: str) -> str:
        i = self._id()
        self.cells.append(f'<mxCell id="{i}" value="{html.escape(value)}" style="{style}" vertex="1" parent="1">{self._geo(x0, y0, x1, y1)}</mxCell>')
        return i

    def band(self, x0, y0, x1, y1, color, label=""):
        self.vertex(x0, y0, x1, y1, "", f"rounded=1;arcSize=4;strokeColor=none;fillColor={COL[color]};")
        if label:
            self.vertex(x0 + 0.1, y0 - 0.05, x1 - 0.1, y0 - 0.45, f"<i>{label}</i>", f"text;html=1;align=left;verticalAlign=top;{FONT}")

    def card(self, x0, y0, x1, y1, value, align="center", mono=False, valign="middle"):
        fam = "fontFamily=Courier New;fontSize=9;" if mono else FONT
        return self.vertex(x0, y0, x1, y1, value, f"rounded=1;arcSize=10;whiteSpace=wrap;html=1;strokeColor=#4D4D4D;fillColor=#FFFFFF;align={align};verticalAlign={valign};spacing=4;{fam}")

    def text(self, x0, y0, x1, y1, value, align="center", italic=False, color="#000000", mono=False):
        fam = "fontFamily=Courier New;fontSize=9;" if mono else FONT
        v = f"<i>{value}</i>" if italic else value
        return self.vertex(x0, y0, x1, y1, v, f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=top;fontColor={color};{fam}")

    def image(self, xc, yc, path, width=None, height=None):
        im = Image.open(FIG / path)
        w, h = im.size
        if width is None:
            width = height * w / h
        if height is None:
            height = width * h / w
        data = base64.b64encode((FIG / path).read_bytes()).decode()
        return self.vertex(xc - width / 2, yc + height / 2, xc + width / 2, yc - height / 2, "", f"shape=image;imageAspect=0;image=data:image/jpeg,{data};")

    def chip(self, x0, y0, x1, y1, value, color):
        return self.vertex(x0, y0, x1, y1, value, f"rounded=1;arcSize=15;html=1;strokeColor=#666666;fillColor={COL[color]};fontFamily=Courier New;fontSize=9;")

    def edge(self, src, tgt, label="", points=(), style="", dashed=False, red=False):
        i = self._id()
        st = EDGE + style + ("dashed=1;" if dashed else "") + ("strokeColor=#D6322B;fontColor=#D6322B;" if red else "")
        pts = "".join(f'<mxPoint x="{x * PX:.1f}" y="{-y * PX:.1f}"/>' for x, y in points)
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        lab = f"<i>{label}</i>" if label else ""
        s = f'source="{src}" ' if src else ""
        t = f'target="{tgt}" ' if tgt else ""
        self.cells.append(f'<mxCell id="{i}" value="{html.escape(lab)}" style="{st}{FONT}labelBackgroundColor=none;" edge="1" parent="1" {s}{t}><mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')

    def free_edge(self, p0, p1, points=(), dashed=False, red=False, arrow=True, label=""):
        i = self._id()
        st = EDGE + ("" if arrow else "endArrow=none;") + ("dashed=1;" if dashed else "") + ("strokeColor=#D6322B;fontColor=#D6322B;" if red else "")
        pts = "".join(f'<mxPoint x="{x * PX:.1f}" y="{-y * PX:.1f}"/>' for x, y in points)
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        self.cells.append(f'<mxCell id="{i}" value="{html.escape(label)}" style="{st}{FONT}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                          f'<mxPoint x="{p0[0] * PX:.1f}" y="{-p0[1] * PX:.1f}" as="sourcePoint"/><mxPoint x="{p1[0] * PX:.1f}" y="{-p1[1] * PX:.1f}" as="targetPoint"/>{arr}</mxGeometry></mxCell>')

    def xml(self) -> str:
        body = "".join(self.cells)
        return (f'<diagram name="{self.name}"><mxGraphModel grid="0" page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram>')


H = "entryX=0;entryY=0.5;exitX=1;exitY=0.5;"  # straight left-to-right


def fig2() -> Page:
    p = Page("Fig 2 ontology layers")
    CUR = "curved=1;"
    def panel(x, y, title):
        p.band(x, y, x + 5.75, y - 4.2, "blue", title)
    def box(xc, yc, w, h, txt, kind="n", align="center"):
        st = {"n": ("#4D4D4D", "#FFFFFF", "#000000"), "mint": ("#4D4D4D", "#DCE6F5", "#000000"), "amb": ("#B8541F", "#FCE9DF", "#000000"),
              "dark": ("#262626", "#262626", "#FFFFFF"), "gry": ("#A6A6A6", "#FFFFFF", "#4D4D4D")}[kind]
        return p.vertex(xc - w / 2, yc + h / 2, xc + w / 2, yc - h / 2, txt,
                        f"rounded=1;arcSize=12;whiteSpace=wrap;html=1;strokeColor={st[0]};fillColor={st[1]};fontColor={st[2]};align={align};spacing=3;{FONT}")
    def ell(xc, yc, w, h, txt, red=False):
        col = "strokeColor=#D6322B;fontColor=#D6322B;dashed=1;fillColor=#FFFFFF;" if red else "strokeColor=#4D4D4D;fillColor=#DCE6F5;"
        return p.vertex(xc - w / 2, yc + h / 2, xc + w / 2, yc - h / 2, txt, f"ellipse;whiteSpace=wrap;html=1;{col}{FONT}")
    def link(a, b, style="", label="", red=False, dashed=False):
        p.edge(a, b, label, style=CUR + style, red=red, dashed=dashed)
    R = "exitX=1;exitY=0.5;entryX=0;entryY=0.5;"
    # (a) catalogue
    panel(0, 0, "(a) Layer 1: sign catalogue")
    a0 = box(0.8, -2.35, 1.35, 1.2, "82 classes of the public detector", "mint")
    a1 = box(2.45, -1.55, 1.35, 0.85, "39 mapped to a QCVN code", "mint")
    a2 = box(2.45, -3.25, 1.35, 0.95, "43 not modelled, each with a reason", "gry")
    link(a0, a1, "exitX=0.5;exitY=0;entryX=0;entryY=0.5;"); link(a0, a2, "exitX=0.5;exitY=1;entryX=0;entryY=0.5;")
    for y, t, k in ((-0.8, "<b>P</b> prohibition, 28", "n"), (-1.45, "<b>R</b> mandatory, 21", "n"), (-2.15, "<b>DP</b> end of prohibition, 4", "dark"), (-2.95, "<b>S</b> supplementary plates, 7", "amb")):
        link(a1, box(4.6, y, 1.95, 0.55, t, k), R)
    # (b) meaning
    panel(6, 0, "(b) Layer 2: what each sign means")
    b0 = box(8.875, -0.85, 4.5, 0.75, "each main sign has a norm: what it forbids or requires, and the action it is about", "mint")
    for x, w, t, k in ((6.95, 1.8, "<b>forbidden</b>, 36<br>P.130 stop or park<br>P.131a park<br>P.102 enter", "n"),
                       (8.8, 1.7, "<b>obligatory</b>, 3<br>R.411 follow the lane arrow", "n"),
                       (10.72, 1.95, "<b>informative</b>, 14<br>DP.135 end of all prohibitions", "dark")):
        link(b0, box(x, -2.55, w, 1.15, t, k, "left"), "exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
    p.text(6.15, -3.55, 11.6, -4.1, "stop or park includes park, so a P.131a inside a P.130 zone is an overlap", "left", color="#4D4D4D")
    # (c) plates
    panel(12, 0, "(c) Layer 3: supplementary plates")
    c0 = box(12.9, -2.25, 1.5, 0.95, "<b>P.130</b><br>no stopping or parking", "mint")
    for k, (c, t) in enumerate((("S.501", "zone length"), ("S.502", "distance ahead"), ("S.503", "direction"), ("S.505a", "vehicle type"), ("S.508", "time"), ("S.509", "explanation"))):
        link(c0, box(16.25, -0.75 - 0.52 * k, 2.55, 0.42, f"<b>{c}</b>  {t}", "amb"), R, label="accepts" if k == 0 else "")
    p.text(12.15, -3.7, 17.6, -4.1, "each plate sets one field; any other plate is rejected", "left", color="#4D4D4D")
    # (d) kind of zone
    panel(0, -4.45, "(d) Layer 4: how far a sign applies")
    d0 = box(0.8, -6.75, 1.35, 0.95, "kind of zone (Art. 26)", "mint")
    for k, (t, d) in enumerate((("segment", "P.127, P.130, P.131a"), ("at junction", "turn bans"), ("road entry", "P.102, no zone"), ("distance", "P.128 (S.501)"), ("area", "R.420"), ("marker", "end signs"))):
        link(d0, box(3.9, -5.2 - 0.57 * k, 3.3, 0.42, f"<b>{t}</b>  {d}", "mint" if k == 0 else "n", "left"), R)
    # (e) events
    panel(6, -4.45, "(e) Layer 5: events that end a zone")
    e0 = box(6.85, -6.65, 1.4, 0.95, "<b>P.131a</b><br>no parking<br>segment", "mint")
    link(e0, ell(9.95, -5.2, 1.7, 0.4, "junction"), R)
    link(e0, box(9.95, -5.9, 2.2, 0.55, "<b>DP.135</b> end of all prohibitions", "dark"), R)
    link(e0, ell(9.95, -6.7, 1.9, 0.6, "designated stopping area"), R)
    link(e0, ell(9.95, -7.5, 1.8, 0.6, "alley or driveway", red=True), R, red=True, dashed=True)
    p.text(6.15, -8.05, 11.6, -8.6, "solid: the first one reached ends it (26.8)<br><font color=\"#D6322B\">red: does not end it (Art. 26.9)</font>", "left", color="#4D4D4D")
    # (f) priority
    panel(12, -4.45, "(f) Layer 6: priority (Art. 4.1)")
    prev = None
    for k, t in enumerate(("traffic officer", "traffic light", "road sign", "road marking", "roadside device")):
        cur = box(13.15, -5.35 - 0.65 * k, 1.95, 0.42, t)
        if prev:
            p.edge(prev, cur, "beats" if k == 1 else "", style="exitX=0.5;exitY=1;entryX=0.5;entryY=0;", red=True)
        prev = cur
    p0 = box(14.95, -6.3, 1.1, 0.75, "<b>P.127</b><br>speed limit")
    link(p0, box(16.85, -5.5, 1.55, 0.6, "<b>P.127a</b><br>night limit"), R, label="beats", red=True)
    link(p0, box(16.85, -7.1, 1.55, 0.6, "<b>R.420</b><br>urban area"), R, label="on speed", red=True, dashed=True)
    p.text(14.3, -7.75, 17.7, -8.6, "zone relations derived in ASP: override, overlap, supplement", "left", color="#4D4D4D")
    return p


def fig3() -> Page:
    p = Page("Fig 3 pipeline")
    for k, f in enumerate(("v_600.jpg", "v_672.jpg", "v_747.jpg")):
        p.image(0.8 + 0.1 * k, -2.45 - 0.15 * k, f"figures/{f}" if False else f, width=1.6)
    p.text(0.05, -3.6, 1.95, -4.3, "RGB video from one dashcam")
    p.band(2.4, 0.25, 9.75, -5.75, "blue", "Stage 1: perception, 0.27B parameters in total")
    def comp(x, y, title, cap):
        c = p.card(x, y, x + 2.1, y - 2.2, "", "center")
        p.text(x + 0.05, y - 0.05, x + 2.05, y - 0.55, f"<b>{title}</b>")
        p.text(x + 0.05, y - 1.4, x + 2.05, y - 2.15, cap)
        return c
    p1 = comp(2.55, -0.65, "P1 sign detector and tracker", "tracks S24 and S25")
    p.image(3.6, -1.6, "m_p1.jpg", width=1.9)
    p2 = comp(5.05, -0.65, "P2 code classifier on crops", "both P.131a; the detector said P.130")
    p.image(5.7, -1.8, "p_crop_left.jpg", height=0.85)
    c2 = p.image(6.5, -1.8, "p_crop_right.jpg", height=0.85)
    p3 = comp(7.55, -0.65, "P3 pass-frame estimator", "last seen 702, plus 36: frame 738")
    p.image(8.6, -1.6, "m_p3.jpg", width=1.9)
    p0 = comp(2.55, -3.25, "P0 road segmentation", "every tenth frame")
    p.image(3.6, -4.2, "m_p0.jpg", width=1.9)
    p4 = comp(5.05, -3.25, "P4 junction candidates", "J80 and J81")
    p.image(5.65, -4.2, "p_junction_1150.jpg", width=0.92)
    p.image(6.6, -4.2, "p_junction_1280.jpg", width=0.92)
    p.text(7.6, -3.3, 9.6, -3.9, "each module has one job", italic=True)
    ev = p.card(10.2, -0.35, 12.5, -5.15, "<b>Evidence packet</b><br><br><span style=\"font-family:Courier New\">S24 P.131a 0.91<br>S25 P.131a 0.85<br>J80 at 46.1 s<br>J81 at 52.1 s</span><br><br>every item has an identifier, crops and frames", valign="top")
    p.free_edge((1.85, -2.75), (2.15, -2.75), arrow=False)
    p.free_edge((2.15, -1.75), (2.15, -4.35), arrow=False)
    p.free_edge((2.15, -1.75), (2.55, -1.75))
    p.free_edge((2.15, -4.35), (2.55, -4.35))
    p.edge(p1, p2, style=H); p.edge(p2, p3, style=H); p.edge(p0, p4, style=H)
    p.edge(p3, ev, style=f"exitX=1;exitY=0.5;entryX=0;entryY={(1.75 - 0.35) / 4.8:.3f};")
    p.edge(p4, ev, style=f"exitX=1;exitY=0.5;entryX=0;entryY={(4.35 - 0.35) / 4.8:.3f};")
    p.band(12.95, 0.25, 15.55, -5.75, "gold", "Stage 2: small VLM")
    p.card(13.1, -0.65, 15.4, -2.85, "<b>Sign form</b><br>S24 and S25<br>governs the ego road: yes<br>plate: text", "left", valign="top")
    p.card(13.1, -3.25, 15.4, -5.45, "<b>Junction form</b><br>J80: 0.12, <font color=\"#D6322B\">rejected</font><br>J81: 0.41, accepted<br>threshold 0.27", "left", valign="top")
    p.free_edge((12.5, -2.75), (12.95, -2.75))
    p.band(16.0, 0.25, 19.1, -5.75, "green", "Stage 3: ontology and ASP")
    p.free_edge((15.55, -2.75), (16.0, -2.75))
    p.card(16.1, -0.65, 19.0, -2.85, "zone(s24,28.4,52.1)<br>zone(s25,29.7,52.1)<br>zone_end(s24,j81)<br>relation(s24,s25, overlap)", "left", mono=True, valign="top")
    p.card(16.1, -3.25, 19.0, -5.45, "", "center")
    p.image(17.55, -3.95, "q_verdict_1000.jpg", width=2.7)
    p.text(16.2, -4.6, 18.9, -5.3, "zone in force, painted on the road")
    p.free_edge((8.6, -5.75), (17.5, -5.75), points=[(8.6, -6.45), (17.5, -6.45)], dashed=True, red=True)
    p.text(9.0, -6.5, 17.2, -6.95, "codes and pass frames go straight to ASP; the VLM cannot change them", color="#D6322B")
    return p


def fig5() -> Page:
    p = Page("Fig 5 latent channel")
    p.image(0.9, -0.8, "p_crop_right.jpg", height=0.7)
    p.text(0.05, -1.2, 1.75, -2.4, "sign track S25: crops, probabilities, box numbers")
    p.image(0.9, -3.75, "p_junction_1280.jpg", width=1.5)
    p.text(0.05, -4.2, 1.75, -5.2, "junction J81: segmentation statistics, 2 cues")
    p.band(2.2, 0.25, 7.9, -5.45, "blue", "Sign expert")
    p.text(2.3, -3.25, 5.0, -3.65, "Junction expert", "left", italic=True)
    e1 = p.card(2.35, -1.3, 3.65, -2.2, "element MLP")
    e2 = p.card(4.0, -1.2, 5.3, -2.3, "type and position, mean")
    e3 = p.card(6.1, -0.6, 7.6, -1.7, "MLP head, 256 → 1024 → 2×256")
    e4 = p.card(6.1, -1.85, 7.6, -3.15, "summary MLP: probabilities, crop mean")
    j1 = p.card(2.35, -3.75, 3.65, -4.85, "element MLP, one per frame")
    j2 = p.card(4.0, -3.75, 5.3, -4.85, "type and position, mean")
    j3 = p.card(6.1, -3.75, 7.6, -4.85, "MLP head, 256 → 1024 → 2×256")
    p.free_edge((1.8, -1.75), (2.35, -1.75)); p.free_edge((1.8, -4.3), (2.35, -4.3))
    p.edge(e1, e2, style=H)
    p.free_edge((5.3, -1.75), (5.55, -1.75), arrow=False)
    p.free_edge((5.55, -1.15), (5.55, -2.5), arrow=False)
    p.free_edge((5.55, -1.15), (6.1, -1.15)); p.free_edge((5.55, -2.5), (6.1, -2.5))
    p.edge(j1, j2, style=H); p.edge(j2, j3, style=H)
    p.band(8.15, 0.25, 10.4, -5.45, "green", "Projection")
    pr = p.card(8.33, -0.65, 10.18, -4.95, "Linear to 2560<br><br>LayerNorm, scaled to the norm of word embeddings<br><br>gate, initialised at 0.1<br><br>expert dropout 0.25, learned null tokens")
    for y in (-1.15, -2.5, -4.3):
        p.free_edge((7.6, y), (8.33, y))
    p.band(10.7, 0.25, 14.3, -5.45, "gold", "Prompt")
    x = 10.85
    for lab, col, w in (("... S25:", None, 0.95), ("s1", "chipblue", 0.42), ("s2", "chipblue", 0.42), ("Σ", "chipblue", 0.42), ("...", None, 0.5)):
        (p.chip(x, -1.53, x + w, -1.97, lab, col) if col else p.card(x, -1.53, x + w, -1.97, lab, mono=True)); x += w + 0.05
    x = 10.85
    for lab, col, w in (("... J81:", None, 0.95), ("j1", "chiporange", 0.42), ("j2", "chiporange", 0.42), ("...", None, 0.5)):
        (p.chip(x, -4.08, x + w, -4.52, lab, col) if col else p.card(x, -4.08, x + w, -4.52, lab, mono=True)); x += w + 0.05
    p.text(10.9, -2.5, 14.1, -3.6, "soft tokens replace the placeholders &lt;|perc_sign|&gt; and &lt;|perc_junc|&gt; in the input embeddings")
    p.free_edge((10.18, -1.75), (10.85, -1.75)); p.free_edge((10.18, -4.3), (10.85, -4.3))
    p.band(14.65, 0.25, 17.3, -5.45, "grey", "VLM")
    vlm = p.card(14.85, -0.65, 17.05, -4.95, "Qwen3.5-4B decoder<br><br>LoRA r=16 on attention and MLP<br><br>vision encoder, frozen")
    p.free_edge((14.05, -1.75), (14.85, -1.75)); p.free_edge((13.65, -4.3), (14.85, -4.3))
    out = p.card(17.68, -2.25, 19.0, -3.35, "sign and junction forms, ASP")
    p.edge(vlm, out, style=H)
    p.text(2.2, -5.75, 10.4, -6.4, "Stage 1: the VLM is frozen; the experts and the projection learn to answer questions about their own features.", "left", italic=True)
    p.text(10.7, -5.75, 17.3, -6.4, "Stage 2: LoRA and the experts are trained together on the sign and junction forms.", "left", italic=True)
    return p


def fig7() -> Page:
    p = Page("Fig 7 latent variants")
    p.band(0, 0.25, 8.7, -4.1, "blue", "(a) Encoder with query attention")
    a = [p.card(x - 0.8, -1.55, x + 0.8, -2.95, t) for x, t in ((1.05, "element tokens, MLP, type and position"), (3.2, "Transformer encoder, 2 layers, 4 heads, d=256"), (5.35, "cross-attention, queries attend to elements"), (7.5, "Linear to 2560, LayerNorm, gate"))]
    for u, v in zip(a, a[1:]):
        p.edge(u, v, style=H)
    q1 = p.chip(4.67, -0.72, 5.23, -1.18, "q1", "chipblue")
    q2 = p.chip(5.47, -0.72, 6.03, -1.18, "q2", "chipblue")
    p.text(6.15, -0.72, 8.5, -1.18, "learned queries", "left")
    p.edge(q1, a[2], style="exitX=0.5;exitY=1;entryX=0.25;entryY=0;")
    p.edge(q2, a[2], style="exitX=0.5;exitY=1;entryX=0.75;entryY=0;")
    p.text(0.25, -3.55, 8.4, -4.0, "replaces the mean pooling of the MLP expert", "left")
    p.band(9.2, 0.25, 18.0, -4.1, "gold", "(b) Middle-layer injection, junctions only")
    b1 = p.card(9.4, -1.5, 11.0, -2.7, "junction table, 9×18 statistics, 2 cues")
    b2 = p.card(11.4, -1.5, 13.3, -2.7, "MLP, 164 → 512 → 2×2560, LayerNorm")
    p.edge(b1, b2, style=H)
    p.band(15.2, -0.55, 17.9, -3.95, "grey", "Qwen3.5-4B + LoRA")
    p.free_edge((13.3, -2.1), (14.2, -2.1), arrow=False)
    p.free_edge((14.2, -1.25), (14.2, -3.05), arrow=False)
    for y, t, g in ((-1.25, "input embeddings", "0.1"), (-1.85, "decoder layer 11", "g11"), (-2.45, "decoder layer 15", "g15"), (-3.05, "decoder layer 19", "g19")):
        p.card(15.4, y + 0.22, 17.6, y - 0.22, t)
        p.free_edge((14.2, y), (15.4, y))
        p.text(14.45, y + 0.42, 15.1, y + 0.02, f"<i>{g}</i>")
    p.card(15.4, -3.43, 17.6, -3.87, "remaining layers")
    return p


def main() -> None:
    import drawio_new_pages as N
    # one page per figure, in the order of the paper; "Old pipeline" is the earlier Fig. 3 kept for reference
    pages = [N.teaser(), N.onto_overview(), fig2(), N.main_pipeline(), N.perception(), N.qualitative(), fig5(), fig7(), fig3()]
    names = ["Fig 1 teaser", "Fig 2 ontology overview", "Fig 3 ontology layers", "Fig 4 main pipeline", "Fig 5 perception",
             "Fig 6 qualitative", "Fig 7 latent channel", "Fig 9 latent variants", "old pipeline (text packet, not in the paper)"]
    for pg, nm in zip(pages, names):
        pg.name = nm
    xml = '<mxfile host="app.diagrams.net">' + "".join(pg.xml() for pg in pages) + "</mxfile>"
    out = FIG / "verdict_figures.drawio"
    out.write_text(xml, encoding="utf-8")
    print("wrote", out, len(xml) // 1024, "KB,", len(pages), "pages")


if __name__ == "__main__":
    main()
