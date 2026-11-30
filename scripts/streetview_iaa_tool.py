"""Second-annotator pass for the inter-annotator agreement of Verdict-SV. Localhost tool, saves live into a CSV.

    python scripts/streetview_iaa_tool.py serve --annotator nhut --videos data [--sample labels/streetview_v3/iaa/sample.json] [--port 8776]

You label 30 regulations WITHOUT seeing the gold labels (the sample file holds only where each sign is). For every item the page shows a zoomed crop
around the detector box (or the whole frame when there is no box), the full frame, and a second viewer for the end of the zone.
Fill in, in this order:
  1. code        : the sign code (buttons), or "not a sign".
  2. applies     : does the sign govern the road the camera car drives on? yes / no / unsure (a sign facing a side road or a parallel road = no).
  3. pass frame  : only if the sign applies. Move to the frame where the vehicle is level with the sign pole, press P.
  4. end         : only for the signs that create a zone (P.130, P.131a, P.127) when they apply. Use the lower viewer to find the end, press E. Choose the kind:
                   intersection (the first real cross street), DP.135, designated stopping area, same-family sign (next sign of the same family),
                   still open (the clip sequence ends first).
                   An alley, a driveway and a pedestrian crossing in the middle of a block do NOT end the zone (QCVN 41:2024 Art. 26.8 and 26.9).
                   Entry bans (P.102, P.103a, P.104, P.106a, ...) create no zone: choose "no zone".
Keys: Left/Right = -/+ 3 frames (Shift = 15), Up/Down = +/-1, click a viewer to make it the active one. P = pass frame, E = end frame (uses the lower viewer),
      Enter = save and go to the next item, U = mark the item unsure and go on. + / - = zoom the crop, W/A/S/D = pan the crop.
Output: labels/streetview_v3/iaa/second_annotator_<name>.csv (saved after every item; reopen the tool to continue where you stopped).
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

FIELDS = ["item", "annotator", "code", "applies", "pass_frame", "end_kind", "end_clip", "end_frame", "status", "note"]
CODES = ["P.131a", "P.130", "P.127", "P.102", "P.103a", "P.104", "P.106a", "P.107", "P.107a", "P.117", "P.123a", "P.123b", "P.124a", "P.124b", "P.124c", "R.411", "R.415a", "other sign", "not a sign"]
END_KINDS = [("", "-"), ("no zone", "no zone (entry or vehicle ban)"), ("intersection", "intersection"), ("DP.135", "DP.135"),
             ("stop_area", "designated stopping area"), ("same_family", "same-family sign"), ("open", "still open")]

PAGE = """<!doctype html><meta charset=utf-8><title>IAA second annotator</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:10px}
b{color:#facc15}#top{font-size:15px}#help{font-size:12px;opacity:.8;margin:2px 0 6px}
#row{display:flex;gap:10px;align-items:flex-start}#zoom{height:48vh;border:1px solid #444}#full{width:430px;border:1px solid #444}
.v{border:3px solid #333;cursor:pointer}.v.act{border-color:#facc15}
#end{height:34vh;display:block}
button{font-size:14px;padding:6px 10px;margin:2px 3px 2px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.sel{background:#16a34a}button.un{background:#ca8a04}
input,select{padding:5px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
</style>
<div id=top></div><div id=help>Xem hướng dẫn ở đầu file scripts/streetview_iaa_tool.py hoặc labels/streetview_v3/iaa/README.md. Bạn KHÔNG thấy nhãn gốc.</div>
<div id=row><img id=zoom class="v act" onclick="act=0;paint()"><div><img id=full class=v onclick="act=0;paint()"><div id=info style="font-size:12px"></div></div></div>
<div style="margin:4px 0"><button onclick="mv(-15)">-15</button><button onclick="mv(-3)">-3</button><button onclick="mv(3)">+3</button><button onclick="mv(15)">+15</button>
<button onclick="zoomBy(.8)">+ zoom</button><button onclick="zoomBy(1.25)">- zoom</button></div>
<div id=codes></div>
<div style="margin:4px 0">Áp cho đường xe mình chạy:
 <button id=ay onclick="setApp('yes')">yes</button><button id=an onclick="setApp('no')">no</button><button id=au onclick="setApp('unsure')">unsure</button>
 &nbsp; frame đi ngang: <input id=pf size=7> <button onclick="setPass()">Lấy frame đang xem (P)</button></div>
<div style="margin:4px 0">Kết thúc vùng: <select id=ek></select> điểm kết thúc (clip, frame): <input id=ec size=9> <input id=ef size=7>
 <button onclick="setEnd()">Lấy khung dưới làm điểm kết thúc (E)</button></div>
<div class=v id=endbox onclick="act=1;paint()"><img id=end>
<div style="font-size:12px;padding:2px">Khung xem điểm kết thúc: clip <input id=vc size=9 onchange="vclip=this.value;paint()"> frame <b id=vf></b>
 <button onclick="act=1;mv(-30)">-30</button><button onclick="act=1;mv(30)">+30</button><button onclick="act=1;mv(300)">+300</button><button onclick="vclip=nextClip();paint()">Clip kế</button></div></div>
<div style="margin-top:4px"><input id=note size=60 placeholder="ghi chú (tuỳ chọn)">
<button class=sel onclick="save('ok')">Lưu và tiếp (Enter)</button><button class=un onclick="save('unsure')">Chưa chắc, tiếp (U)</button><button onclick="go(i-1)">&larr; trước</button></div>
<script>
const CODES=__CODES__,ENDK=__ENDK__;let items=[],i=0,act=0,fr=0,cx=0,cy=0,sz=240,vclip='',vfr=0,cur={};
async function init(){items=await (await fetch('/api/items')).json();const k=items.findIndex(x=>!x.status);i=k<0?0:k;
 document.getElementById('codes').innerHTML=CODES.map(c=>`<button data-c="${c}" onclick="setCode('${c}')">${c}</button>`).join('');
 document.getElementById('ek').innerHTML=ENDK.map(e=>`<option value="${e[0]}">${e[1]}</option>`).join('');show()}
function show(){const t=items[i];if(!t){document.body.innerHTML='<h2>Xong cả 30 mục. File: labels/streetview_v3/iaa/second_annotator_*.csv. Commit và push file đó.</h2>';return}
 cur={code:t.code||'',applies:t.applies||'',pass_frame:t.pass_frame||'',end_kind:t.end_kind||'',end_clip:t.end_clip||'',end_frame:t.end_frame||'',note:t.note||''};
 fr=t.frame;const b=t.box;if(b){cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2;sz=Math.max(b[2]-b[0],b[3]-b[1])*2.6+60}else{cx=640;cy=360;sz=1280}
 vclip=t.clip;vfr=t.frame;act=0;
 document.getElementById('top').innerHTML=`${i+1}/${items.length} · <b>${t.item}</b> · trạng thái <b>${t.status||'-'}</b>`;
 document.getElementById('pf').value=cur.pass_frame;document.getElementById('ek').value=cur.end_kind;document.getElementById('ec').value=cur.end_clip;document.getElementById('ef').value=cur.end_frame;document.getElementById('note').value=cur.note;
 mark();paint()}
function mark(){document.querySelectorAll('#codes button').forEach(b=>b.className=b.dataset.c===cur.code?'sel':'');
 for(const [id,v] of [['ay','yes'],['an','no'],['au','unsure']])document.getElementById(id).className=cur.applies===v?'sel':''}
function paint(){const t=items[i];
 document.getElementById('zoom').className='v'+(act===0?' act':'');document.getElementById('endbox').className='v'+(act===1?' act':'');
 document.getElementById('zoom').src=`/crop/${i}/${fr}/${Math.round(cx)}/${Math.round(cy)}/${Math.round(sz)}.jpg`;
 document.getElementById('full').src=`/full/${t.clip}/${fr}.jpg`;
 document.getElementById('info').textContent='frame '+fr+' (clip '+t.clip+')';
 document.getElementById('end').src=`/full2/${vclip}/${vfr}.jpg`;document.getElementById('vc').value=vclip;document.getElementById('vf').textContent=vfr}
function mv(d){if(act===0)fr=Math.max(0,fr+d);else vfr=Math.max(0,vfr+d);paint()}
function zoomBy(f){sz=Math.min(1280,Math.max(60,sz*f));paint()}
function setCode(c){cur.code=c;mark()}function setApp(v){cur.applies=v;mark()}
function setPass(){document.getElementById('pf').value=fr}
function setEnd(){document.getElementById('ec').value=vclip;document.getElementById('ef').value=vfr}
function nextClip(){const m=vclip.match(/^(\\D+)(\\d+)$/);return m?m[1]+String(+m[2]+1).padStart(m[2].length,'0'):vclip}
async function save(st){const t=items[i];t.code=cur.code;t.applies=cur.applies;t.pass_frame=document.getElementById('pf').value;t.end_kind=document.getElementById('ek').value;
 t.end_clip=document.getElementById('ec').value;t.end_frame=document.getElementById('ef').value;t.note=document.getElementById('note').value;t.status=st;
 await fetch('/api/save',{method:'POST',body:JSON.stringify(t)});go(i+1)}
function go(k){i=Math.min(Math.max(0,k),items.length);show()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT'||e.target.tagName==='SELECT')return;const k=e.key;
 if(k==='ArrowRight')mv(e.shiftKey?15:3);else if(k==='ArrowLeft')mv(e.shiftKey?-15:-3);else if(k==='ArrowUp'){e.preventDefault();mv(1)}else if(k==='ArrowDown'){e.preventDefault();mv(-1)}
 else if(k==='p'||k==='P')setPass();else if(k==='e'||k==='E')setEnd();else if(k==='Enter')save('ok');else if(k==='u'||k==='U')save('unsure');
 else if(k==='+'||k==='=')zoomBy(.8);else if(k==='-')zoomBy(1.25);
 else if(k==='w'||k==='W'){cy-=sz*.15;paint()}else if(k==='a'||k==='A'){cx-=sz*.15;paint()}else if(k==='s'||k==='S'){cy+=sz*.15;paint()}else if(k==='d'||k==='D'){cx+=sz*.15;paint()}});
init();
</script>"""


def serve(sample: Path, annotator: str, videos: Path, port: int) -> None:
    rows = json.loads(sample.read_text(encoding="utf-8"))["items"]
    out = sample.parent / f"second_annotator_{annotator}.csv"
    if out.exists():
        old = {r["item"]: r for r in csv.DictReader(out.open(encoding="utf-8-sig"))}
        for r in rows:
            o = old.get(r["item"])
            if o:
                r.update({k: o[k] for k in FIELDS if k in o and k not in ("item", "annotator")})
    for r in rows:
        r.setdefault("status", "")

    def store() -> None:
        tmp = out.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows({**{k: r.get(k, "") for k in FIELDS}, "annotator": annotator} for r in rows)
        tmp.replace(out)

    store()
    caps: dict[str, cv2.VideoCapture] = {}
    lock = threading.Lock()
    cache: dict[tuple, bytes] = {}

    def read(clip: str, f: int):
        if clip not in caps:
            for p in glob.glob(str(videos / "**" / f"{clip}.mp4"), recursive=True):
                c = cv2.VideoCapture(p)
                if c.get(cv2.CAP_PROP_FRAME_COUNT) > 100:
                    caps[clip] = c
                    break
            else:
                return None
        caps[clip].set(cv2.CAP_PROP_POS_FRAMES, max(0, f))
        ok, fr = caps[clip].read()
        return fr if ok else None

    def render(kind: str, key: tuple) -> bytes:
        with lock:
            k = (kind, *key)
            if k in cache:
                return cache[k]
            if kind == "crop":
                i, f, cx, cy, sz = key
                fr = read(rows[i]["clip"], f)
                if fr is None:
                    return b""
                H, W = fr.shape[:2]
                half = sz // 2
                fr = fr[max(0, cy - half):min(H, cy + half), max(0, cx - half):min(W, cx + half)]
                s = 800.0 / max(fr.shape[:2])
                fr = cv2.resize(fr, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
            else:
                clip, f = key
                fr = read(clip, f)
                if fr is None:
                    return b""
                w = 430 if kind == "full" else 900
                fr = cv2.resize(fr, (w, int(fr.shape[0] * w / fr.shape[1])))
            data = cv2.imencode(".jpg", fr, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()
            if len(cache) > 300:
                cache.clear()
            cache[k] = data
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
                page = PAGE.replace("__CODES__", json.dumps(CODES)).replace("__ENDK__", json.dumps(END_KINDS))
                self._send(page.encode("utf-8"), "text/html; charset=utf-8")
            elif p == "/api/items":
                self._send(json.dumps(rows).encode("utf-8"), "application/json")
            elif p.startswith("/crop/"):
                i, f, cx, cy, sz = p[6:-4].split("/")
                self._send(render("crop", (int(i), int(f), int(cx), int(cy), int(sz))), "image/jpeg")
            elif p.startswith("/full/") or p.startswith("/full2/"):
                kind = "full" if p.startswith("/full/") else "full2"
                clip, f = p[len(kind) + 2:-4].split("/")
                self._send(render(kind, (clip, int(f))), "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in rows:
                if r["item"] == body["item"]:
                    for k in FIELDS:
                        if k in body and k not in ("item", "annotator"):
                            r[k] = body[k]
            store()
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(rows)} items -> http://localhost:{port}  saving to {out}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--annotator", required=True, help="short name, used in the output file name, e.g. nhut")
    ap.add_argument("--sample", type=Path, default=Path("labels/streetview_v3/iaa/sample.json"))
    ap.add_argument("--videos", type=Path, default=Path("data"))
    ap.add_argument("--port", type=int, default=8776)
    a = ap.parse_args()
    serve(a.sample.resolve(), a.annotator, a.videos.resolve(), a.port)
