"""Adjudicate the disagreements between the gold labels and the second annotator (IAA). Localhost tool, saves live into a CSV.

    python scripts/streetview_adjudicate_tool.py serve --annotator nhan --videos data [--second labels/streetview_v3/iaa/second_annotator_nhut.csv] [--port 8777]

The agreement numbers in the paper stay as they are (measured before adjudication). This tool is only for fixing the gold labels where the second
annotator is right, or recording that the gold stands.

For every regulation where the two annotators differ (code, applies to the ego road, end kind, end time off by more than 3 s) the page shows
  - a zoomed crop around the sign and the frame where the sign is read,
  - the end of the zone as the gold has it, and as the second annotator has it (each with its own frame viewer),
  - a table: field | gold | second annotator | final. Click the value that is right (gold, second, or type another one).
Fields that agree keep the gold value. Use the lower viewers to look at the ends. Press E on the active end viewer to take its frame as the final end.
Keys: Left/Right = -/+ 3 frames (Shift = 15), Up/Down = +/-1 on the active viewer (click a viewer to select it), Enter = save and next, U = unsure and next.
Output: labels/streetview_v3/iaa/adjudication_<name>.csv (item, final_code, final_applies, final_end_kind, final_end_clip, final_end_frame, gold_changed, status, note).
Applying the result to annotations/ is left to the owner of those files (the gold changes only where gold_changed = yes).
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
FPS, CLIP_FRAMES = 25.0, 4500
ZONE = {"P.130", "P.131a", "P.127"}
FIELDS = ["item", "final_code", "final_applies", "final_end_kind", "final_end_clip", "final_end_frame", "gold_changed", "status", "note"]
CODES = ["P.131a", "P.130", "P.127", "P.102", "P.103a", "P.104", "P.106a", "P.107", "P.107a", "P.111b", "P.117", "P.123a", "P.123b", "P.124a", "P.124b", "P.124c", "R.411", "R.415a"]
ENDK = ["intersection", "DP.135", "stop_area", "same_family", "open", "no zone"]

PAGE = """<!doctype html><meta charset=utf-8><title>IAA adjudication</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:10px}
b{color:#facc15}table{border-collapse:collapse;margin:6px 0}td,th{border:1px solid #444;padding:4px 8px;font-size:14px;text-align:left}
.v{border:3px solid #333;cursor:pointer;display:block}.v.act{border-color:#facc15}
#row{display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap}.pane{font-size:12px}.pane img{height:30vh}
button{font-size:13px;padding:5px 9px;margin:2px 3px 2px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.sel{background:#16a34a}button.un{background:#ca8a04}
input,select{padding:5px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
</style>
<div id=top style="font-size:15px"></div><div id=why style="font-size:13px;opacity:.85;margin:3px 0"></div>
<div id=row></div>
<table id=tab></table>
<div style="margin-top:4px"><input id=note size=60 placeholder="ghi chú (tuỳ chọn)">
<button class=sel onclick="save('ok')">Lưu và tiếp (Enter)</button><button class=un onclick="save('unsure')">Chưa chắc, tiếp (U)</button><button onclick="go(i-1)">&larr; trước</button></div>
<script>
const CODES=__CODES__,ENDK=__ENDK__;let items=[],i=0,act=0,fr=[0,0,0],cur={};
async function init(){items=await (await fetch('/api/items')).json();const k=items.findIndex(x=>!x.status);i=k<0?0:k;show()}
function ends(t){return [[t.gold.end_clip,t.gold.end_frame],[t.second.end_clip,t.second.end_frame]]}
function show(){const t=items[i];if(!t){document.body.innerHTML='<h2>Xong. File: labels/streetview_v3/iaa/adjudication_*.csv. Commit và push file đó.</h2>';return}
 cur={code:t.final_code||'',applies:t.final_applies||'',end_kind:t.final_end_kind||'',end_clip:t.final_end_clip||'',end_frame:t.final_end_frame||''};
 fr=[t.frame,+t.gold.end_frame||t.frame,+t.second.end_frame||+t.gold.end_frame||t.frame];act=0;
 document.getElementById('top').innerHTML=`${i+1}/${items.length} <b>${t.item}</b> · trạng thái <b>${t.status||'-'}</b>`;
 document.getElementById('why').textContent='Khác nhau: '+t.diffs.join('; ');document.getElementById('note').value=t.note||'';
 document.getElementById('row').innerHTML=`<div class=pane><img id=p0 class="v act" onclick="act=0;paint()"><div id=c0></div></div>
 <div class=pane><img id=p1 class=v onclick="act=1;paint()"><div id=c1>Kết thúc theo nhãn vàng: ${t.gold.end_clip||'-'} f${t.gold.end_frame||'-'}</div></div>
 <div class=pane><img id=p2 class=v onclick="act=2;paint()"><div id=c2>Kết thúc theo người thứ hai: ${t.second.end_clip||'-'} f${t.second.end_frame||'-'}</div></div>`;
 table();paint()}
function table(){const t=items[i];const rows=[['code','Mã biển',t.gold.code,t.second.code],['applies','Áp cho đường mình',t.gold.applies,t.second.applies],['end_kind','Loại kết thúc',t.gold.end_kind,t.second.end_kind]];
 let h='<tr><th>Trường</th><th>Nhãn vàng</th><th>Người thứ hai</th><th>Giá trị cuối</th></tr>';
 for(const [k,l,g,s] of rows){const opts=k==='code'?CODES:k==='applies'?['yes','no','unsure']:ENDK;
  h+=`<tr><td>${l}</td><td><button class="${cur[k]===g?'sel':''}" onclick="setv('${k}','${g||''}')">${g||'-'}</button></td><td><button class="${cur[k]===s?'sel':''}" onclick="setv('${k}','${s||''}')">${s||'-'}</button></td>
  <td><select onchange="setv('${k}',this.value)"><option></option>${opts.map(o=>`<option ${cur[k]===o?'selected':''}>${o}</option>`).join('')}</select> <b>${cur[k]||'chưa chọn'}</b></td></tr>`}
 h+=`<tr><td>Điểm kết thúc cuối (clip:frame)</td><td>${t.gold.end_clip||'-'}:${t.gold.end_frame||'-'}</td><td>${t.second.end_clip||'-'}:${t.second.end_frame||'-'}</td>
  <td><input id=ec size=9 value="${cur.end_clip}"> : <input id=ef size=7 value="${cur.end_frame}"> <button onclick="takeEnd()">Lấy khung đang xem (E)</button></td></tr>`;
 document.getElementById('tab').innerHTML=h}
function setv(k,v){cur[k]=v;table()}
function takeEnd(){if(act===0)return;const t=items[i];const c=act===1?t.gold.end_clip:t.second.end_clip;document.getElementById('ec').value=c||t.clip;document.getElementById('ef').value=fr[act]}
function paint(){const t=items[i];for(let k=0;k<3;k++){document.getElementById('p'+k).className='v'+(k===act?' act':'');}
 document.getElementById('p0').src=`/crop/${i}/${fr[0]}.jpg`;
 document.getElementById('p1').src=`/end/${i}/1/${fr[1]}.jpg`;document.getElementById('p2').src=`/end/${i}/2/${fr[2]}.jpg`;
 document.getElementById('c0').textContent='Biển (frame '+fr[0]+', clip '+t.clip+')';}
function mv(d){fr[act]=Math.max(0,fr[act]+d);paint()}
async function save(st){const t=items[i];const g=t.gold;
 t.final_code=cur.code||g.code;t.final_applies=cur.applies||g.applies;t.final_end_kind=cur.end_kind||g.end_kind;
 t.final_end_clip=document.getElementById('ec').value||g.end_clip||'';t.final_end_frame=document.getElementById('ef').value||g.end_frame||'';
 t.gold_changed=(t.final_code!==g.code||t.final_applies!==g.applies||t.final_end_kind!==g.end_kind||(t.final_end_frame&&String(t.final_end_frame)!==String(g.end_frame||'')))?'yes':'no';
 t.status=st;t.note=document.getElementById('note').value;
 await fetch('/api/save',{method:'POST',body:JSON.stringify(t)});go(i+1)}
function go(k){i=Math.min(Math.max(0,k),items.length);show()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT'||e.target.tagName==='SELECT')return;const k=e.key;
 if(k==='ArrowRight')mv(e.shiftKey?15:3);else if(k==='ArrowLeft')mv(e.shiftKey?-15:-3);else if(k==='ArrowUp'){e.preventDefault();mv(1)}else if(k==='ArrowDown'){e.preventDefault();mv(-1)}
 else if(k==='e'||k==='E')takeEnd();else if(k==='Enter')save('ok');else if(k==='u'||k==='U')save('unsure')});
init();
</script>"""


def t_of(clip: str, frame: int) -> float:
    m = re.search(r"(\d+)$", clip)
    return (int(m.group(1)) * CLIP_FRAMES + frame) / FPS


def build(second_csv: Path, sample: Path) -> list[dict]:
    meta = {i["item"]: i for i in json.loads(sample.read_text(encoding="utf-8"))["items"]}
    gold = {}
    for f in (ROOT / "labels/streetview_v3/annotations").glob("*.json"):
        for r in json.loads(f.read_text(encoding="utf-8"))["regulations"]:
            gold[f"{f.stem}|{r['id']}"] = r
    items = []
    for s in csv.DictReader(second_csv.open(encoding="utf-8-sig")):
        if s["status"] != "ok":
            continue
        g = gold[s["item"]]
        ga = g.get("applies_to_ego_road")
        ga = ga.get("value") if isinstance(ga, dict) else ga
        e = g.get("end") if isinstance(g.get("end"), dict) else {}
        zone = g["sign"] in ZONE
        gk = "intersection" if e else "no zone"
        diffs = []
        if s["code"] != g["sign"]:
            diffs.append(f"mã biển: vàng {g['sign']}, người thứ hai {s['code'] or '-'}")
        if s["applies"] != ga:
            diffs.append(f"áp cho đường mình: vàng {ga}, người thứ hai {s['applies'] or '-'}")
        if zone and ga == "yes" and e:
            if s["end_kind"] != "intersection":
                diffs.append(f"loại kết thúc: vàng intersection, người thứ hai {s['end_kind'] or '-'}")
            elif s["end_clip"] and s["end_frame"] and abs(t_of(s["end_clip"], int(s["end_frame"])) - t_of(e["clip"], int(e["frame"]))) > 3.0:
                diffs.append("điểm kết thúc lệch hơn 3 s")
        if not diffs:
            continue
        m = meta[s["item"]]
        items.append({"item": s["item"], "clip": m["clip"], "frame": m["frame"], "box": m["box"], "diffs": diffs,
                      "gold": {"code": g["sign"], "applies": ga, "end_kind": gk, "end_clip": e.get("clip", ""), "end_frame": e.get("frame", "")},
                      "second": {"code": s["code"], "applies": s["applies"], "end_kind": s["end_kind"], "end_clip": s["end_clip"], "end_frame": s["end_frame"], "note": s["note"]}})
    return items


def serve(second: Path, sample: Path, annotator: str, videos: Path, port: int) -> None:
    rows = build(second, sample)
    out = sample.parent / f"adjudication_{annotator}.csv"
    if out.exists():
        old = {r["item"]: r for r in csv.DictReader(out.open(encoding="utf-8-sig"))}
        for r in rows:
            o = old.get(r["item"])
            if o:
                for k in FIELDS:
                    if k != "item":
                        r[k] = o.get(k, "")
    for r in rows:
        r.setdefault("status", "")

    def store() -> None:
        tmp = out.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)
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

    def render(kind: str, i: int, which: int, f: int) -> bytes:
        with lock:
            key = (kind, i, which, f)
            if key in cache:
                return cache[key]
            r = rows[i]
            if kind == "crop":
                fr = read(r["clip"], f)
                if fr is None:
                    return b""
                H, W = fr.shape[:2]
                if r["box"]:
                    x1, y1, x2, y2 = r["box"]
                    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                    half = int(max(x2 - x1, y2 - y1) * 1.3 + 30)
                    fr = fr[int(max(0, cy - half)):int(min(H, cy + half)), int(max(0, cx - half)):int(min(W, cx + half))]
                    s = 520.0 / max(fr.shape[:2])
                    fr = cv2.resize(fr, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
                else:
                    fr = cv2.resize(fr, (640, int(H * 640 / W)))
            else:
                g = r["gold"] if which == 1 else r["second"]
                clip = g["end_clip"] or r["clip"]
                fr = read(clip, f)
                if fr is None:
                    return b""
                fr = cv2.resize(fr, (560, int(fr.shape[0] * 560 / fr.shape[1])))
            data = cv2.imencode(".jpg", fr, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()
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
                self._send(PAGE.replace("__CODES__", json.dumps(CODES)).replace("__ENDK__", json.dumps(ENDK)).encode("utf-8"), "text/html; charset=utf-8")
            elif p == "/api/items":
                self._send(json.dumps(rows, ensure_ascii=False).encode("utf-8"), "application/json")
            elif p.startswith("/crop/"):
                i, f = p[6:-4].split("/")
                self._send(render("crop", int(i), 0, int(f)), "image/jpeg")
            elif p.startswith("/end/"):
                i, w, f = p[5:-4].split("/")
                self._send(render("end", int(i), int(w), int(f)), "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in rows:
                if r["item"] == body["item"]:
                    for k in FIELDS:
                        if k != "item" and k in body:
                            r[k] = body[k]
            store()
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(rows)} items with a disagreement -> http://localhost:{port}  saving to {out}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--annotator", required=True)
    ap.add_argument("--second", type=Path, default=ROOT / "labels/streetview_v3/iaa/second_annotator_nhut.csv")
    ap.add_argument("--sample", type=Path, default=ROOT / "labels/streetview_v3/iaa/sample.json")
    ap.add_argument("--videos", type=Path, default=Path("data"))
    ap.add_argument("--port", type=int, default=8777)
    a = ap.parse_args()
    serve(a.second.resolve(), a.sample.resolve(), a.annotator, a.videos.resolve(), a.port)
