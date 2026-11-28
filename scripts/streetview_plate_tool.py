"""Supplementary plates (biển phụ) of the labelled signs: proposals from the round-4 agents plus a quick verification tool.

    python scripts/streetview_plate_tool.py prepare --v3 <labels/streetview_v3> [--videos <dir of <clip>.mp4>]
    python scripts/streetview_plate_tool.py serve   --v3 <labels/streetview_v3> [--port 8772]

prepare: for every regulation whose agent note (supplements_observed) describes a plate, cut a crop of the sign and the area under
  it from the frame-accurate mp4 (sign box: detection of the same code near sign_frame, otherwise the YOLO detector rerun at conf 0.05;
  if no box is found the whole frame is shown). Writes <v3>/plates/items.json and <v3>/plates/crops/.
  A pure geometric / colour rule for finding the plate was tried and dropped: on this footage (plates are 20-60 px wide, same tone as
  gantries and walls) it found 0 of 20 plates the agents had seen. The agents' visual notes are the proposals; a person verifies.
  The proposed type comes from keywords in the note: silhouettes -> S.505a, time text -> S.508, distance -> S.501, arrow -> S.503,
  red board -> S.509, otherwise unknown.
serve: one-key verification. Output <v3>/plates_review.csv.
  Y / Enter = a plate is there and the proposed type is right.   N = no plate.   1 S.505a vehicle  2 S.508 time  3 S.501 distance
  4 S.503 direction  5 S.509 text  6 plate but another type / unreadable.   U = unsure.   S = skip.
  Type what is written on the plate (optional) in the box before pressing the key.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
DETS = ROOT / "data" / "07_streetview_drafts" / "dets"
VIDEOS = ROOT / "data" / "07_streetview_drafts" / "package" / "streetview_subset" / "videos"
FIELDS = ["item", "sign", "proposed", "agent_note", "human_type", "text_read", "status"]
TYPES = {"1": "S.505a", "2": "S.508", "3": "S.501", "4": "S.503", "5": "S.509", "6": "other"}


def note_text(o) -> str:
    items = [o] if isinstance(o, (str, dict)) else (o or [])
    return " | ".join(x if isinstance(x, str) else (x.get("text") or ("plate present, text unreadable" if x.get("present") else "none")) for x in items)


def propose(text: str, raw) -> tuple[bool, str]:
    t = text.lower()
    if isinstance(raw, dict) or (isinstance(raw, list) and any(isinstance(x, dict) and x.get("present") for x in raw)):
        present = True
    else:
        present = not re.match(r"^\s*(none|no )", t)
    if not present:
        return False, ""
    if re.search(r"silhouette|truck|bus|vehicle|car\b|motorbike", t):
        return True, "S.505a"
    if re.search(r"time|\d:\d\d|\bgiờ|hour", t):
        return True, "S.508"
    if re.search(r"\b\d+\s?m\b|distance|metre|meter", t):
        return True, "S.501"
    if re.search(r"arrow", t):
        return True, "S.503"
    if re.search(r"\bred\b", t):
        return True, "S.509"
    return True, "unknown"


def prepare(v3: Path, videos: Path) -> None:
    from ultralytics import YOLO

    out = v3 / "plates"
    (out / "crops").mkdir(parents=True, exist_ok=True)
    model = YOLO(str(ROOT / "checkpoints" / "e1_yolo26m_best.pt"))
    cmap = {r["detector_class"]: r["qcvn_code"] for r in csv.DictReader((ROOT / "ontology" / "build" / "class_map.csv").open(encoding="utf-8-sig"))}
    items = []
    for f in sorted((v3 / "annotations").glob("*.json")):
        clip = f.stem
        dets = json.loads((DETS / f"{clip}.json").read_text(encoding="utf-8")) if (DETS / f"{clip}.json").exists() else []
        cap = cv2.VideoCapture(str(videos / f"{clip}.mp4"))
        for r in json.loads(f.read_text(encoding="utf-8"))["regulations"]:
            raw = r.get("supplements_observed")
            if not raw:
                continue
            text = note_text(raw)
            present, kind = propose(text, raw)
            sf = int(r["sign_frame"])
            near = [d for d in dets if d["code"] == r["sign"] and abs(d["frame"] - sf) <= 30]
            box, fn = None, sf
            if near:
                d = max(near, key=lambda d: (d["bbox"][2] - d["bbox"][0]) * (d["bbox"][3] - d["bbox"][1]))
                fn, box = d["frame"], d["bbox"]
            else:
                best = None
                for g in range(max(0, sf - 12), sf + 13, 4):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, g)
                    ok, im = cap.read()
                    if not ok:
                        continue
                    pr = model.predict(im, conf=0.05, verbose=False)[0]
                    for b in pr.boxes:
                        if cmap.get(pr.names[int(b.cls)]) == r["sign"]:
                            bb = b.xyxy[0].tolist()
                            a = (bb[2] - bb[0]) * (bb[3] - bb[1])
                            if best is None or a > best[0]:
                                best = (a, g, bb)
                if best:
                    _, fn, box = best
            cap.set(cv2.CAP_PROP_POS_FRAMES, fn)
            ok, fr = cap.read()
            if not ok:
                continue
            H, W = fr.shape[:2]
            if box:
                x1, y1, x2, y2 = box
                w, h = x2 - x1, y2 - y1
                crop = fr[int(max(0, y1 - 0.4 * h)):int(min(H, y2 + 2.6 * h)), int(max(0, x1 - 0.9 * w)):int(min(W, x2 + 0.9 * w))].copy()
                cv2.rectangle(crop, (int(min(0.9 * w, x1)) , int(min(0.4 * h, y1))), (int(min(0.9 * w, x1) + w), int(min(0.4 * h, y1) + h)), (0, 0, 255), 1)
                crop = cv2.resize(crop, None, fx=max(1.0, 420.0 / crop.shape[1]), fy=max(1.0, 420.0 / crop.shape[1]), interpolation=cv2.INTER_CUBIC)
            else:
                crop = cv2.resize(fr, (640, 360))
            name = f"{clip}_{r['id']}.jpg"
            cv2.imwrite(str(out / "crops" / name), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
            items.append({"item": f"{clip}|{r['id']}", "clip": clip, "sign": r["sign"], "frame": fn, "has_box": box is not None,
                          "agent_note": text, "agent_present": present, "proposed": kind, "crop": name})
        cap.release()
        print(clip, len(items), flush=True)
    (out / "items.json").write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf-8")
    print("items", len(items), "with box", sum(i["has_box"] for i in items))


PAGE = """<!doctype html><meta charset=utf-8><title>Biển phụ</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:12px}b{color:#facc15}
#img{max-height:68vh;max-width:100%;border:1px solid #444;display:block;margin:8px 0}
button{font-size:15px;padding:8px 12px;margin:3px 4px 3px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.ok{background:#16a34a}button.no{background:#dc2626}button.un{background:#ca8a04}
input{padding:6px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px;width:360px}
</style>
<div id=meta></div><div id=ev style="font-size:14px;opacity:.9;margin:4px 0"></div><img id=img>
<div>Chữ trên biển phụ (nếu đọc được): <input id=txt></div>
<div style="margin-top:6px"><button class=ok id=yes onclick="decide('yes')">Có biển phụ, đúng loại đề xuất (Enter / Y)</button>
<button class=no onclick="decide('no')">Không có biển phụ (N)</button><br>
Loại biển phụ: <button onclick="decide('S.505a')">1 Loại xe</button><button onclick="decide('S.508')">2 Thời gian</button>
<button onclick="decide('S.501')">3 Khoảng cách</button><button onclick="decide('S.503')">4 Hướng</button>
<button onclick="decide('S.509')">5 Chữ thuyết minh</button><button onclick="decide('other')">6 Loại khác / không đọc được</button><br>
<button class=un onclick="decide('unsure')">Chưa chắc (U)</button><button onclick="decide('skip')">Bỏ qua (S)</button><button onclick="go(i-1)">&larr; trước</button></div>
<script>
let items=[],i=0;
async function init(){items=await (await fetch('/api/items')).json();const k=items.findIndex(x=>!x.status);i=k<0?0:k;show()}
function show(){const it=items[i];if(!it){document.body.innerHTML='<h2>Xong. File: plates_review.csv</h2>';return}
 document.getElementById('meta').innerHTML=`${i+1}/${items.length} <b>${it.item}</b> · biển chính <b>${it.sign}</b> · đề xuất: <b>${it.agent_present?(it.proposed||'có biển phụ'):'không có'}</b> · trạng thái <b>${it.status||'-'}</b>`;
 document.getElementById('ev').textContent='Ghi chú agent: '+it.agent_note+(it.has_box?'':'  (không có khung biển, ảnh là cả khung hình)');
 document.getElementById('img').src='/crop/'+it.crop;document.getElementById('txt').value=it.text_read||'';
 document.getElementById('yes').style.display=it.agent_present?'':'none'}
async function decide(k){const it=items[i];it.text_read=document.getElementById('txt').value;
 if(k==='skip')it.status='skip';else if(k==='unsure'){it.status='unsure';it.human_type=''}
 else{it.status='ok';it.human_type=k==='yes'?(it.proposed||'present'):k==='no'?'none':k}
 await fetch('/api/save',{method:'POST',body:JSON.stringify(it)});go(i+1)}
function go(k){i=Math.min(Math.max(0,k),items.length);show()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;const m={'1':'S.505a','2':'S.508','3':'S.501','4':'S.503','5':'S.509','6':'other'};
 if(e.key==='Enter'||e.key==='y'||e.key==='Y'){if(items[i].agent_present)decide('yes')}else if(e.key==='n'||e.key==='N')decide('no');
 else if(m[e.key])decide(m[e.key]);else if(e.key==='u'||e.key==='U')decide('unsure');else if(e.key==='s'||e.key==='S')decide('skip');
 else if(e.key==='ArrowLeft')go(i-1)});
init();
</script>"""


def serve(v3: Path, port: int) -> None:
    out = v3 / "plates_review.csv"
    items = json.loads((v3 / "plates" / "items.json").read_text(encoding="utf-8"))
    old = {r["item"]: r for r in csv.DictReader(out.open(encoding="utf-8-sig"))} if out.exists() else {}
    for it in items:
        o = old.get(it["item"], {})
        it.update(status=o.get("status", ""), human_type=o.get("human_type", ""), text_read=o.get("text_read", ""))

    def store() -> None:
        tmp = out.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows({**i, "agent_note": i["agent_note"]} for i in items)
        tmp.replace(out)

    store()
    lock = threading.Lock()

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
                self._send(json.dumps(items, ensure_ascii=False).encode("utf-8"), "application/json")
            elif self.path.startswith("/crop/"):
                p = v3 / "plates" / "crops" / Path(self.path[6:]).name
                self._send(p.read_bytes() if p.exists() else b"", "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with lock:
                for it in items:
                    if it["item"] == body["item"]:
                        for k in ("status", "human_type", "text_read"):
                            it[k] = body.get(k, it[k])
                store()
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(items)} items -> http://localhost:{port}  saving to {out}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["prepare", "serve"])
    ap.add_argument("--v3", type=Path, required=True)
    ap.add_argument("--videos", type=Path, default=VIDEOS)
    ap.add_argument("--port", type=int, default=8772)
    a = ap.parse_args()
    prepare(a.v3.resolve(), a.videos.resolve()) if a.cmd == "prepare" else serve(a.v3.resolve(), a.port)
