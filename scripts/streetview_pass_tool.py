"""Set the frame where the ego car passes (is abeam of) each sign. Localhost tool, saves live into a CSV.

    python scripts/streetview_pass_tool.py serve [--v3 labels/streetview_v3] [--videos data/streetview_subset/videos] [--port 8769]

The labelled pass_frame in streetview_v3 is "the sign just left the image", about 2 s before the car is abeam of the sign
(median 2.2 s on 19 estimable signs). The tool starts each item on label + 28 frames (calibrated on 68 human-checked items, see CALIBRATED_LAG);
estimate() is the older box-growth extrapolation, kept for reference but no longer used.

Keys: Left/Right = -/+ 5 frames, Shift+Left/Right = -/+ 25, Up/Down = -/+ 1, Enter = confirm and next item, S = skip, J = jump to sign_frame,
L = jump to the labelled pass_frame. Click a thumbnail to jump to it. Output: <v3>/pass_frames_review.csv (labels in annotations/ are untouched).
"""
from __future__ import annotations

import argparse
import csv
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

# Measured on 68 items checked by a person (27 Nov 2026): human pass frame - labelled pass frame has median 27 frames
# (IQR 20-35, p10 15, p90 42) once 5 outliers with several signs / lane doubts are left out. The fixed lag puts 61/68 items
# within 25 frames of the human frame; the old label puts 28/68 and the extrapolation in estimate() 39/68.
CALIBRATED_LAG = 28

FIELDS = ["item", "sign", "sign_frame", "pass_label", "pass_estimated", "pass_human", "status", "note"]

PAGE = """<!doctype html><meta charset=utf-8><title>Pass frame</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:12px}
#top{display:flex;gap:14px;align-items:baseline;flex-wrap:wrap;margin-bottom:6px} b{color:#facc15}
#main{max-width:100%;max-height:60vh;display:block;border:1px solid #444}
#strip{display:flex;gap:6px;margin:8px 0;flex-wrap:wrap}#strip div{cursor:pointer;font-size:12px;text-align:center}
#strip img{height:96px;border:2px solid #333;display:block}#strip .cur img{border-color:#facc15}
button{font-size:15px;padding:7px 12px;margin:3px 4px 3px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.ok{background:#16a34a}.hint{opacity:.6;font-size:13px}
input{padding:6px;width:380px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
</style>
<div id=top><b id=t></b><span id=meta></span></div>
<img id=main><div id=strip></div>
<div><button onclick="mv(-25)">-25</button><button onclick="mv(-5)">-5</button><button onclick="mv(-1)">-1</button>
<b id=cur style="margin:0 8px"></b>
<button onclick="mv(1)">+1</button><button onclick="mv(5)">+5</button><button onclick="mv(25)">+25</button>
<button onclick="jump('sign_frame')">sign_frame (J)</button><button onclick="jump('pass_label')">pass nhãn cũ (L)</button><button onclick="jump('pass_estimated')">đề xuất</button>
<button class=ok onclick="confirmItem()">Xác nhận &amp; tiếp (Enter)</button><button onclick="skip()">Bỏ qua (S)</button>
<button onclick="go(i-1)">&larr; mục trước</button></div>
<div style="margin-top:6px"><input id=note placeholder="ghi chú (tuỳ chọn)"> <span class=hint>Frame đúng = xe vừa ngang biển (biển nằm sát bên cạnh xe, chuẩn bị ra khỏi mép khung).</span></div>
<script>
let items=[],i=0,cur=0;
async function init(){items=await (await fetch('/api/items')).json();const k=items.findIndex(x=>!x.status);i=k<0?0:k;show()}
function show(){const it=items[i];if(!it){document.body.innerHTML='<h2>Xong. File: pass_frames_review.csv</h2>';return}
 cur=it.pass_human?+it.pass_human:+it.pass_estimated;
 document.getElementById('t').textContent=`${i+1}/${items.length}  ${it.item}`;
 document.getElementById('meta').innerHTML=`mã <b>${it.sign}</b> · sign_frame ${it.sign_frame} · nhãn cũ <b>${it.pass_label}</b> · đề xuất <b>${it.pass_estimated}</b> · trạng thái <b>${it.status||'-'}</b>`;
 document.getElementById('note').value=it.note||'';draw()}
function draw(){const it=items[i];document.getElementById('cur').textContent='frame '+cur+' ('+(cur-it.pass_label>=0?'+':'')+(cur-it.pass_label)+' so với nhãn cũ)';
 document.getElementById('main').src=`/frame/${i}/${cur}.jpg`;
 document.getElementById('strip').innerHTML=[-50,-25,0,25,50,75].map(d=>{const f=cur+d;return `<div class="${d===0?'cur':''}" onclick="cur=${f};draw()"><img src="/frame/${i}/${f}.jpg?s=1"><span>${f} (${d>=0?'+':''}${d})</span></div>`}).join('')}
function mv(d){cur=Math.max(0,cur+d);draw()}
function jump(k){cur=+items[i][k];draw()}
async function post(status){const it=items[i];it.status=status;it.note=document.getElementById('note').value;
 if(status==='ok')it.pass_human=cur;await fetch('/api/save',{method:'POST',body:JSON.stringify(it)})}
async function confirmItem(){await post('ok');go(i+1)}
async function skip(){await post('skip');go(i+1)}
function go(k){i=Math.min(Math.max(0,k),items.length);show()}
addEventListener('keydown',e=>{if(e.target.id==='note')return;
 if(e.key==='ArrowRight')mv(e.shiftKey?25:5);else if(e.key==='ArrowLeft')mv(e.shiftKey?-25:-5);
 else if(e.key==='ArrowUp'){e.preventDefault();mv(1)}else if(e.key==='ArrowDown'){e.preventDefault();mv(-1)}
 else if(e.key==='Enter')confirmItem();else if(e.key==='s'||e.key==='S')skip();
 else if(e.key==='j'||e.key==='J')jump('sign_frame');else if(e.key==='l'||e.key==='L')jump('pass_label')});
init();
</script>"""


def estimate(dets: list, code: str, label: int) -> int | None:
    near = [d for d in dets if d["code"] == code and label - 120 <= d["frame"] <= label + 10]
    if len(near) < 4:
        return None
    ref = max(near, key=lambda d: d["frame"])
    cx, cy = (ref["bbox"][0] + ref["bbox"][2]) / 2, (ref["bbox"][1] + ref["bbox"][3]) / 2
    tr = [d for d in near if abs((d["bbox"][0] + d["bbox"][2]) / 2 - cx) < 260 and abs((d["bbox"][1] + d["bbox"][3]) / 2 - cy) < 200]
    t = np.array([d["frame"] for d in tr], float) / 25.0
    h = np.array([max(d["bbox"][2] - d["bbox"][0], d["bbox"][3] - d["bbox"][1]) for d in tr])
    if len(tr) < 4 or h.max() / h.min() < 1.3:
        return None
    b, a = np.polyfit(t, 1.0 / h, 1)
    if b >= 0:
        return None
    est = round(-a / b * 25)
    return est if label - 25 <= est <= label + 200 else None


def build(v3: Path, dets_dir: Path, out: Path) -> list[dict]:
    old = {r["item"]: r for r in csv.DictReader(out.open(encoding="utf-8-sig"))} if out.exists() else {}
    rows = []
    for f in sorted((v3 / "annotations").glob("MOVI*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        dp = dets_dir / f"{f.stem}.json"
        dets = json.loads(dp.read_text(encoding="utf-8")) if dp.exists() else []
        for r in doc["regulations"]:
            ap = (r.get("applies_to_ego_road") or {}).get("value")
            if r["sign"] == "P.102" or ap in ("no", "unsure") or r.get("review", {}).get("excluded"):
                continue
            label = r.get("frame_start") or r["sign_frame"]
            est = label + CALIBRATED_LAG
            item = f"{f.stem}|{r['id']}"
            o = old.get(item, {})
            rows.append({"item": item, "sign": r["sign"], "sign_frame": r["sign_frame"], "pass_label": label,
                         "pass_estimated": est if est is not None else label + 50, "pass_human": o.get("pass_human", ""),
                         "status": o.get("status", ""), "note": o.get("note", "")})
    return rows


def store(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def serve(v3: Path, videos: Path, dets_dir: Path, port: int) -> None:
    out = v3 / "pass_frames_review.csv"
    rows = build(v3, dets_dir, out)
    store(out, rows)
    caps: dict[str, cv2.VideoCapture] = {}
    lock = threading.Lock()  # cv2.VideoCapture is not thread-safe; the page requests 7 frames in parallel
    cache: dict[tuple, bytes] = {}

    def video(clip: str) -> Path:
        for ext in (".mp4", ".avi"):
            if (videos / f"{clip}{ext}").exists():
                return videos / f"{clip}{ext}"
        raise FileNotFoundError(clip)

    def frame(i: int, f: int, small: bool) -> bytes:
        clip = rows[i]["item"].split("|")[0]
        key = (clip, f, small)
        with lock:
            if key in cache:
                return cache[key]
            cap = caps.setdefault(clip, cv2.VideoCapture(str(video(clip))))
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, f))
            ok, fr = cap.read()
            if not ok:
                return b""
            w = 240 if small else 1100
            fr = cv2.resize(fr, (w, int(fr.shape[0] * w / fr.shape[1])))
            out = cv2.imencode(".jpg", fr, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
            if len(cache) > 400:
                cache.clear()
            cache[key] = out
            return out

    class H(BaseHTTPRequestHandler):
        def _send(self, body: bytes, ctype: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/items":
                self._send(json.dumps(rows, ensure_ascii=False).encode("utf-8"), "application/json")
            elif self.path.startswith("/frame/"):
                p = self.path[7:]
                small = "s=1" in p
                i, f = p.split("?")[0][:-4].split("/")
                self._send(frame(int(i), int(f), small), "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in rows:
                if r["item"] == body["item"]:
                    r.update(status=body["status"], note=body.get("note", ""), pass_human=body.get("pass_human", r["pass_human"]))
            store(out, rows)
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(rows)} items (proposal = label + {CALIBRATED_LAG}) -> http://localhost:{port}  saving to {out}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--v3", type=Path, default=Path("labels/streetview_v3"))
    ap.add_argument("--videos", type=Path, default=Path("data/streetview_subset/videos"))
    ap.add_argument("--dets", type=Path, default=Path("data/07_streetview_drafts/dets"),
                    help="detector output per clip (list of {frame, code, bbox}); items without it fall back to label + 50")
    ap.add_argument("--port", type=int, default=8769)
    a = ap.parse_args()
    serve(a.v3.resolve(), a.videos.resolve(), a.dets.resolve(), a.port)
