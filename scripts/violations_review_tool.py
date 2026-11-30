"""Review the parked-vehicle (violation) proposals zone by zone. Localhost tool, saves live into review_sheet.csv.

    python scripts/violations_review_tool.py serve --sheet labels/violations/review_sheet.csv --images labels/violations/sheets [--port 8774]

One zone per page: the contact sheets (6 frames, 3 s apart, t= in the corner), the sign side, the time span and the agent proposal.
A violation = ANOTHER vehicle at the kerb on the side of the sign, inside the zone: P.130 stopped or parked; P.131a parked only
(a stopped vehicle with the driver in it does not count). Ignore the other kerb, moving or queueing vehicles, and yours.
Keys:
  Enter = agree with the agent (marks the row reviewed, leaves the human_* columns empty).
  Y = at least one violation   N = none   U = not sure     (set human_verdict and mark reviewed)
  L / R = the sign is on the left / right kerb (sets human_side; only when the sheet's side is wrong)
  Left / Right = previous / next zone (nothing is saved by moving).
Type the vehicle list and a note in the boxes, then press Y / N / U / Enter (the text is saved with the decision).
Output: the same CSV; only human_verdict, human_side, human_vehicles, human_note and reviewed are written.
"""
from __future__ import annotations

import argparse
import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = """<!doctype html><meta charset=utf-8><title>Violation review</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:10px}
b{color:#facc15}#meta{font-size:16px}#ag{font-size:14px;max-width:1500px;margin:4px 0 8px;line-height:1.4}
#imgs img{max-width:100%;max-height:78vh;display:block;margin:4px 0;border:1px solid #444;cursor:zoom-in}
button{font-size:15px;padding:7px 12px;margin:3px 4px 3px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.ok{background:#16a34a}button.no{background:#dc2626}button.un{background:#ca8a04}
input{padding:6px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
#bar{position:sticky;top:0;background:#111;padding-bottom:6px}
</style>
<div id=bar><div id=meta></div><div id=ag></div>
<div><button class=ok onclick="decide('agree')">Đồng ý agent (Enter)</button><button class=ok onclick="decide('yes')">Có vi phạm (Y)</button>
<button class=no onclick="decide('no')">Không vi phạm (N)</button><button class=un onclick="decide('unsure')">Chưa chắc (U)</button>
<button onclick="setSide('left')">Biển ở lề TRÁI (L)</button><button onclick="setSide('right')">Biển ở lề PHẢI (R)</button>
<button onclick="go(i-1)">&larr; trước</button><button onclick="go(i+1)">sau &rarr;</button></div>
<div style="margin-top:4px"><input id=veh size=70 placeholder="xe (khi agent sai): motorbike 3 parked 1404-1420; car 1 stopped 1450-1452">
<input id=note size=40 placeholder="ghi chú"> <span id=side></span></div></div>
<div id=imgs></div>
<script>
let rows=[],i=0,hs='';
async function init(){rows=await (await fetch('/api/rows')).json();const k=rows.findIndex(r=>!r.reviewed);i=k<0?0:k;show()}
function show(){const r=rows[i];if(!r){document.body.innerHTML='<h2>Xong. File: review_sheet.csv</h2>';return}
 hs=r.human_side||'';
 document.getElementById('meta').innerHTML=`${i+1}/${rows.length} · ưu tiên <b>${r.priority}</b> · <b>${r.zone}</b> (${r.split}) · <b>${r.sign}</b> · biển ở lề <b>${r.side}</b> · t ${r.t0}–${r.t1} s · ${r.reviewed?'<b>đã duyệt</b>':'chưa duyệt'}`+(r.human_verdict?' · bạn: <b>'+r.human_verdict+'</b>':'');
 document.getElementById('ag').innerHTML=`Agent: <b>${r.agent_verdict}</b> | xe: ${r.agent_vehicles||'-'}<br>${r.agent_note||''}`;
 document.getElementById('veh').value=r.human_vehicles||'';document.getElementById('note').value=r.human_note||'';sideTxt();
 document.getElementById('imgs').innerHTML=(r.sheets||'').split(' ').filter(Boolean).map(s=>`<img src="/img/${s}" onclick="window.open('/img/${s}')">`).join('');window.scrollTo(0,0)}
function sideTxt(){document.getElementById('side').textContent=hs?'human_side: '+hs:''}
function setSide(s){hs=s;sideTxt()}
async function decide(kind){const r=rows[i];r.human_vehicles=document.getElementById('veh').value;r.human_note=document.getElementById('note').value;r.human_side=hs;
 if(kind!=='agree')r.human_verdict=kind;r.reviewed='x';
 await fetch('/api/save',{method:'POST',body:JSON.stringify(r)});go(i+1)}
function go(k){i=Math.min(Math.max(0,k),rows.length);show()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT'){if(e.key==='Enter')decide('agree');return}
 const k=e.key;if(k==='Enter')decide('agree');else if(k==='y'||k==='Y')decide('yes');else if(k==='n'||k==='N')decide('no');else if(k==='u'||k==='U')decide('unsure');
 else if(k==='l'||k==='L')setSide('left');else if(k==='r'||k==='R')setSide('right');else if(k==='ArrowLeft')go(i-1);else if(k==='ArrowRight')go(i+1)});
init();
</script>"""


def serve(sheet: Path, images: Path, port: int) -> None:
    with sheet.open(encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        fields = rd.fieldnames
        rows = list(rd)
    keys = ("human_verdict", "human_side", "human_vehicles", "human_note", "reviewed")

    def store() -> None:
        tmp = sheet.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        tmp.replace(sheet)

    class H(BaseHTTPRequestHandler):
        def _send(self, body: bytes, ctype: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/rows":
                self._send(json.dumps(rows, ensure_ascii=False).encode("utf-8"), "application/json")
            elif self.path.startswith("/img/"):
                p = images / Path(self.path[5:]).name
                if p.exists():
                    self._send(p.read_bytes(), "image/jpeg")
                else:
                    self.send_error(404)
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in rows:
                if r["zone"] == body["zone"]:
                    for k in keys:
                        r[k] = body.get(k, r[k])
            store()
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(rows)} zones -> http://localhost:{port}  saving to {sheet}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--sheet", type=Path, default=Path("labels/violations/review_sheet.csv"))
    ap.add_argument("--images", type=Path, default=Path("labels/violations/sheets"))
    ap.add_argument("--port", type=int, default=8774)
    a = ap.parse_args()
    serve(a.sheet.resolve(), a.images.resolve(), a.port)
