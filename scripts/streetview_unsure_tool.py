"""Review the round-4 signs that the model-assisted pass could not decide ("unsure"). Localhost tool, saves live into a CSV.

    python scripts/streetview_unsure_tool.py serve --items <unsure_items.json> --videos <dir with the mp4 clips> [--port 8773]

The page shows a zoomed crop around the detector box (or the full frame when there is none) and a small full frame.
Move the frame with the arrows, change the crop with W/A/S/D (pan) and +/- (zoom).
Decide with one key:
  Enter / Y = the model's code is right.   1 = the alternative code the agent suggested.
  Number row buttons / keys below = pick the code directly (see the buttons).
  X = not a regulatory sign / wrong object.   D = duplicate of a neighbouring item.   U = still unsure.   S = skip.
Output: inventory_review_human.csv next to the items file (item, sign, code_alt, decision, code_final, status, note).
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

FIELDS = ["item", "sign", "code_alt", "decision", "code_final", "status", "note"]
CODES = ["P.131a", "P.130", "P.123a", "P.123b", "P.124a", "P.124b", "P.124c", "P.106a", "P.104", "P.103a", "P.107", "P.102", "P.127", "P.137", "R.411", "R.415a"]

PAGE = """<!doctype html><meta charset=utf-8><title>Unsure signs</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:10px}
b{color:#facc15}#meta{font-size:15px}#ev{font-size:13px;opacity:.85;max-width:1300px;margin:3px 0 6px}
#row{display:flex;gap:10px;align-items:flex-start}#zoom{height:62vh;border:1px solid #444}#full{width:420px;border:1px solid #444}
button{font-size:14px;padding:6px 10px;margin:2px 3px 2px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.ok{background:#16a34a}button.no{background:#dc2626}button.un{background:#ca8a04}
input{padding:5px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
</style>
<div id=meta></div><div id=ev></div>
<div id=row><img id=zoom><div><img id=full><div id=info style="font-size:12px"></div></div></div>
<div><button onclick="mv(-15)">-15</button><button onclick="mv(-3)">-3</button><button onclick="mv(3)">+3</button><button onclick="mv(15)">+15</button>
<button onclick="cur=items[i].frame;draw()">Về frame gốc (R)</button><button onclick="zoomBy(.8)">Phóng to (+)</button><button onclick="zoomBy(1.25)">Thu nhỏ (-)</button></div>
<div style="margin-top:4px"><button class=ok onclick="decide('keep')">Mã model đúng (Enter)</button><button class=ok id=alt onclick="decide('alt')">Mã agent gợi ý (1)</button>
<button class=no onclick="decide('not_sign')">Không phải biển (X)</button><button class=no onclick="decide('duplicate')">Trùng (D)</button>
<button class=un onclick="decide('unsure')">Vẫn chưa chắc (U)</button><button onclick="decide('skip')">Bỏ qua (S)</button><button onclick="go(i-1)">&larr; trước</button></div>
<div id=codes style="margin-top:4px"></div>
<div style="margin-top:4px"><input id=note size=60 placeholder="ghi chú (tuỳ chọn)"></div>
<script>
const CODES=__CODES__;let items=[],i=0,cur=0,cx=0,cy=0,sz=240;
async function init(){items=await (await fetch('/api/items')).json();const k=items.findIndex(x=>!x.status||x.status==='unsure_pending');i=k<0?0:k;
 document.getElementById('codes').innerHTML=CODES.map(c=>`<button onclick="decide('code','${c}')">${c}</button>`).join('');show()}
function show(){const it=items[i];if(!it){document.body.innerHTML='<h2>Xong. File: inventory_review_human.csv</h2>';return}
 cur=it.frame;const b=it.box;if(b){cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2;sz=Math.max(b[2]-b[0],b[3]-b[1])*2.6+60}else{cx=640;cy=360;sz=1280}
 document.getElementById('meta').innerHTML=`${i+1}/${items.length} <b>${it.item}</b> · mã model <b>${it.sign}</b>`+(it.alt?` · agent gợi ý <b>${it.alt}</b>`:'')+` · trạng thái <b>${it.status||'-'}</b>`;
 document.getElementById('ev').textContent='Agent: '+(it.agent||'')+'  |  Ghi chú lượt trước: '+(it.pre||'');
 document.getElementById('alt').style.display=it.alt?'':'none';document.getElementById('note').value=it.note_h||'';draw()}
function draw(){const it=items[i];document.getElementById('info').textContent='frame '+cur+' ('+(cur-it.sf)+' so với sign_frame); crop '+Math.round(sz)+'px';
 document.getElementById('zoom').src=`/crop/${i}/${cur}/${Math.round(cx)}/${Math.round(cy)}/${Math.round(sz)}.jpg`;document.getElementById('full').src=`/full/${i}/${cur}.jpg`}
function mv(d){cur=Math.max(0,cur+d);draw()}function zoomBy(f){sz=Math.min(1280,Math.max(60,sz*f));draw()}
async function decide(kind,code){const it=items[i];it.note_h=document.getElementById('note').value;
 if(kind==='skip'){it.status='skip'}else if(kind==='unsure'){it.status='unsure';it.decision='';it.code_final=''}
 else{it.status='ok';it.decision=kind==='code'?'other':kind;it.code_final=kind==='keep'?it.sign:kind==='alt'?it.alt:kind==='code'?code:''}
 await fetch('/api/save',{method:'POST',body:JSON.stringify(it)});go(i+1)}
function go(k){i=Math.min(Math.max(0,k),items.length);show()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;
 const k=e.key;if(k==='ArrowRight')mv(e.shiftKey?15:3);else if(k==='ArrowLeft')mv(e.shiftKey?-15:-3);
 else if(k==='w'||k==='W'){cy-=sz*.15;draw()}else if(k==='s'){cy+=sz*.15;draw()}else if(k==='a'||k==='A'){cx-=sz*.15;draw()}else if(k==='d'){cx+=sz*.15;draw()}
 else if(k==='+'||k==='=')zoomBy(.8);else if(k==='-')zoomBy(1.25);
 else if(k==='Enter'||k==='y'||k==='Y')decide('keep');else if(k==='1'&&items[i].alt)decide('alt');
 else if(k==='x'||k==='X')decide('not_sign');else if(k==='D')decide('duplicate');else if(k==='u'||k==='U')decide('unsure');else if(k==='S')decide('skip');
 else if(k==='r'||k==='R'){cur=items[i].frame;draw()}});
init();
</script>"""


def store(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows({**r, "note": r.get("note_h", "")} for r in rows)
    tmp.replace(path)


def serve(items_path: Path, videos: Path, port: int) -> None:
    rows = json.loads(items_path.read_text(encoding="utf-8"))
    out = items_path.with_name("inventory_review_human.csv")
    if out.exists():
        old = {r["item"]: r for r in csv.DictReader(out.open(encoding="utf-8-sig"))}
        for r in rows:
            o = old.get(r["item"], {})
            r.update({"status": o.get("status", ""), "decision": o.get("decision", ""), "code_final": o.get("code_final", ""), "note_h": o.get("note", "")})
    store(out, rows)
    caps: dict[str, cv2.VideoCapture] = {}
    lock = threading.Lock()
    cache: dict[tuple, bytes] = {}

    def video_path(clip: str) -> str:
        hits = glob.glob(str(videos / "**" / f"{clip}.mp4"), recursive=True)
        return hits[0]

    def read(i: int, f: int):
        clip = rows[i]["item"].split("|")[0]
        if clip not in caps:
            caps[clip] = cv2.VideoCapture(video_path(clip))
        caps[clip].set(cv2.CAP_PROP_POS_FRAMES, max(0, f))
        ok, fr = caps[clip].read()
        return fr if ok else None

    def render(kind: str, i: int, f: int, cx=0, cy=0, sz=0) -> bytes:
        key = (kind, i, f, cx, cy, sz)
        with lock:
            if key in cache:
                return cache[key]
            fr = read(i, f)
            if fr is None:
                return b""
            H, W = fr.shape[:2]
            if kind == "crop":
                half = sz // 2
                x1, y1 = max(0, cx - half), max(0, cy - half)
                x2, y2 = min(W, cx + half), min(H, cy + half)
                fr = fr[y1:y2, x1:x2]
                s = 900.0 / max(fr.shape[:2])
                fr = cv2.resize(fr, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
            else:
                fr = cv2.resize(fr, (420, int(H * 420 / W)))
            data = cv2.imencode(".jpg", fr, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()
            if len(cache) > 300:
                cache.clear()
            cache[key] = data
            return data

    class H(BaseHTTPRequestHandler):
        def _send(self, body: bytes, ctype: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/":
                self._send(PAGE.replace("__CODES__", json.dumps(CODES)).encode("utf-8"), "text/html; charset=utf-8")
            elif p == "/api/items":
                self._send(json.dumps(rows, ensure_ascii=False).encode("utf-8"), "application/json")
            elif p.startswith("/crop/"):
                i, f, cx, cy, sz = p[6:-4].split("/")
                self._send(render("crop", int(i), int(f), int(cx), int(cy), int(sz)), "image/jpeg")
            elif p.startswith("/full/"):
                i, f = p[6:-4].split("/")
                self._send(render("full", int(i), int(f)), "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in rows:
                if r["item"] == body["item"]:
                    for k in ("status", "decision", "code_final", "note_h"):
                        r[k] = body.get(k, r.get(k, ""))
            store(out, rows)
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(rows)} items -> http://localhost:{port}  saving to {out}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--videos", type=Path, default=Path("data/07_streetview_drafts/package"))
    ap.add_argument("--port", type=int, default=8773)
    a = ap.parse_args()
    serve(a.items.resolve(), a.videos.resolve(), a.port)
