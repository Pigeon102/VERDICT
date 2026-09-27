"""Drive the built labeling tool in a headless Chromium browser (Chrome / Chromium / Edge) and check the UI rules.
Skipped when no such browser is installed (GitHub's ubuntu runners have google-chrome)."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ["google-chrome", "chromium", "chromium-browser", "msedge",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
BROWSER = next((b for b in (shutil.which(c) or (c if Path(c).exists() else None) for c in CANDIDATES) if b), None)

PROBE = r"""<script>window.addEventListener('load', function () {
  var $ = function (id) { return document.getElementById(id); }, out = {};
  function pick(c) { $('sign').value = c; $('sign').dispatchEvent(new Event('change')); }
  function opts() { return Array.prototype.map.call($('end-reason').options, function (o) { return o.value; }).filter(Boolean); }
  pick('P.102'); out.p102 = [$('end-open').checked, $('end-open').disabled, opts().length];
  pick('P.130'); out.p130 = [$('end-open').checked, opts().join(',')];
  $('end-open').checked = true; $('end-open').dispatchEvent(new Event('change')); pick('P.102'); pick('P.125');
  out.kept = $('end-open').checked;
  out.markers = ['DP.133','DP.134','DP.135','R.421'].filter(function (c) { return !!document.querySelector('#sign option[value="' + c + '"]'); });
  $('reset-reg').click(); pick('P.130'); $('add-reg').click();
  out.rejected = [$('reg-errs').hidden, document.querySelectorAll('#reg-list .item').length];
  $('mark-start').click(); $('end-open').checked = true; $('end-open').dispatchEvent(new Event('change')); $('add-reg').click();
  out.added = document.querySelectorAll('#reg-list .item').length;
  document.querySelector('.tabs button[data-tab=ev]').click(); $('add-ev').click();
  out.events = document.querySelectorAll('#ev-list .item').length;
  var exp = JSON.parse($('preview').textContent); out.format = exp.format; out.nreg = exp.regulations.length;
  var p = document.createElement('pre'); p.id = 'probe'; p.textContent = 'UIRESULT' + JSON.stringify(out) + 'END';
  document.body.appendChild(p); });</script></body>"""


@pytest.mark.skipif(BROWSER is None, reason="no headless Chromium browser found")
def test_ui_rules_in_browser(tmp_path):
    import json
    page = tmp_path / "probe.html"
    html = (ROOT / "tools" / "annotator" / "verdict_annotator.html").read_text(encoding="utf-8")
    page.write_text(html.replace("</body>", PROBE), encoding="utf-8")
    r = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1200,900",
                        "--virtual-time-budget=3000", "--dump-dom", page.as_uri()],
                       capture_output=True, text=True, encoding="utf-8", timeout=90)
    dom = r.stdout
    assert "UIRESULT" in dom, r.stderr[-2000:]
    text = dom.split("UIRESULT")[-1].split("END")[0].replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    out = json.loads(text)
    assert out["p102"] == [True, True, 0]                       # road_entry: end locked to "open" (Điều 26.3)
    assert out["p130"][0] is False                               # auto-ticked "open" undone when leaving P.102
    assert out["p130"][1] == "intersection,DP.135,designated_stop_area,length"
    assert out["kept"] is True                                   # a tick made by the person is kept
    assert out["markers"] == []                                  # end signs are not offered as regulations
    assert out["rejected"] == [False, 0]                         # invalid form: errors shown, nothing added
    assert out["added"] == 1 and out["events"] == 1
    assert out["format"] == "verdict-annotations/2" and out["nreg"] == 1
