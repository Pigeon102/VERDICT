"""Ontology browser (tools/ontology_browser): the built page is fresh, its graph is well formed,
its pure logic works (Node), and the page renders in a headless browser."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import build_ontology_browser as bob  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402

NODE = shutil.which("node")
CANDIDATES = ["google-chrome", "chromium", "chromium-browser", "msedge",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
BROWSER = next((b for b in (shutil.which(c) or (c if Path(c).exists() else None) for c in CANDIDATES) if b), None)
PAGE = ROOT / "tools" / "ontology_browser" / "ontology_browser.html"


@pytest.fixture(scope="module")
def graph():
    return bob.build_graph(load_ontology(ROOT / "ontology"))


def test_built_browser_matches_ontology():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_ontology_browser.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_every_entry_is_a_term_and_reaches_the_root(graph):
    terms = {t["id"]: t for t in graph["terms"]}
    onto = load_ontology(ROOT / "ontology")
    assert set(onto.entries) <= set(terms)
    tax = {r["id"] for r in graph["relations"] if r["taxonomy"]}
    up = {}
    for e in graph["edges"]:
        assert e["s"] in terms and e["t"] in terms, e
        if e["rel"] in tax:
            up.setdefault(e["s"], []).append(e["t"])
    for tid in terms:
        cur, seen = tid, set()
        while cur != "root":
            assert cur not in seen, f"taxonomy cycle at {cur}"
            seen.add(cur)
            assert up.get(cur), f"{cur} has no is_a / part_of parent"
            cur = up[cur][0]


def test_relations_follow_the_ontology(graph):
    onto = load_ontology(ROOT / "ontology")
    ends = {(e["s"], e["t"]) for e in graph["edges"] if e["rel"] == "ends_at"}
    for code in onto.main_codes():
        for x in onto.ends_at(code):
            assert (code, x if x in onto.entries else f"event-{x}") in ends
    plates = {(e["s"], e["t"]) for e in graph["edges"] if e["rel"] == "accepts_plate"}
    assert all((c, s) in plates for c in onto.main_codes() for s in onto.supplements_allowed(c))
    assert ("P.127", "P.127a") in {(e["s"], e["t"]) for e in graph["edges"] if e["rel"] == "overrides"}
    assert bob.parse_citations("QCVN 41:2024, Điều 26.8, 26.9 (tr. 23)") == ["26.8", "26.9"]
    assert bob.parse_citations("(Phụ lục D.17, Điều 34.3)") == ["34.3", "D.17"]


CORE_JS = r"""
const fs = require("fs"), vm = require("vm");
const html = fs.readFileSync(process.argv[2], "utf8");
const grab = (id) => html.match(new RegExp(`<script id="${id}"[^>]*>([\\s\\S]*?)</script>`))[1];
const data = JSON.parse(grab("ob-graph"));
const ctx = vm.createContext({}); vm.runInContext(grab("ob-core") + ";this.OBCore = OBCore;", ctx);
const C = ctx.OBCore, ix = C.index(data), on = {};
data.relations.forEach(r => on[r.id] = true);
const up = C.levels(ix, "P.130", on, 99, true);
const lanes = C.lanes(ix, "P.130", on);
const out = {
  up: up.levels.map(l => l.slice()),
  ends: (lanes.find(l => l.rel === "ends_at" && l.dir === "out") || {items: []}).items.map(i => i.id),
  endedBy: (lanes.find(l => l.rel === "ends" && l.dir === "in") || {items: []}).items.map(i => i.id),
  search: C.search(ix, "P.130", 3), vi: C.search(ix, "cam dung xe", 3)[0], cls: C.search(ix, "Speed limit 50", 3)[0],
  kids: C.levels(ix, "group-prohibition", on, 1, false).levels[0].length,
  path: C.pathToRoot(ix, "law-26.8"),
};
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_core_logic_in_node(tmp_path):
    js = tmp_path / "core.js"
    js.write_text(CORE_JS, encoding="utf-8")
    r = subprocess.run([NODE, str(js), str(PAGE)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["up"] == [["group-prohibition"], ["sign"], ["root"]]
    assert out["ends"] == ["event-intersection", "DP.135", "event-designated_stop_area", "event-length"]
    assert out["endedBy"] == ["DP.135"]
    assert out["search"][0] == "P.130"
    assert out["vi"] == "P.130"                       # Vietnamese name without diacritics
    assert out["cls"] == "P.127"                      # detector class name
    assert out["kids"] == 30                          # 28 prohibition entries + P.121, P.126 named by end signs
    assert out["path"] == ["root", "law", "law-art26", "law-26.8"]


PROBE = r"""<script>window.addEventListener('load', function () { setTimeout(function () {
  var out = { sel: (document.querySelector('.node.sel .nid') || {}).textContent, lanes: document.querySelectorAll('.lane').length,
              detail: (document.querySelector('#detail h2') || {}).textContent };
  document.getElementById('tab-map').click();
  out.dots = document.querySelectorAll('#map circle').length;
  var p = document.createElement('pre'); p.textContent = 'OBRESULT' + JSON.stringify(out) + 'END'; document.body.appendChild(p);
}, 300); });</script></body>"""


@pytest.mark.skipif(BROWSER is None, reason="no headless Chromium browser found")
def test_page_renders_in_browser(tmp_path, graph):
    page = tmp_path / "probe.html"
    html = PAGE.read_text(encoding="utf-8").replace("</body>", PROBE)
    page.write_text(html, encoding="utf-8")
    r = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1400,900",
                        "--virtual-time-budget=5000", "--dump-dom", page.as_uri() + "#P.130"],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert "OBRESULT" in r.stdout, r.stderr[-2000:]
    out = json.loads(r.stdout.split("OBRESULT")[-1].split("END")[0].replace("&quot;", '"').replace("&amp;", "&"))
    assert out["sel"] == "P.130" and out["detail"] == "No stopping or parking"
    assert out["lanes"] >= 5                      # kind of zone, zone ends at, ended by, accepts plate, norm, derived from
    assert out["dots"] == len(graph["terms"])
