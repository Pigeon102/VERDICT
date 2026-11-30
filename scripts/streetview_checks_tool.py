"""Check the remaining street-view label questions in one place. Localhost tool, saves live into CSV files.

    python scripts/streetview_checks_tool.py serve --v3 labels/streetview_v3 --videos data --relations experiments/verdict/relations_check.csv [--port 8775]

Four kinds of task (NHAN_TODO items 3, 4, 5 and 6), shown in this order:
  missing  : a sign the single VLM reported that the gold labels do not have (4 sure + 4 possible). Is a real sign there, is it
             already labelled, or absent? If real: set the pass frame (vehicle level with the pole), the side and "applies to my road".
  pass     : 3 labelled signs the agent disagrees with (MOVI1544 r1, MOVI1555 n3, MOVI1595 r3). Keep the label or give the new
             pass frame / applies value.
  end      : 4 P.130 / P.131a zones whose end is "next sign of the same family". By the ontology (QCVN 26.8, 26.9, B.30 b) the zone runs
             to the first intersection (or DP.135). The two panes show the sign and the current end; find the first intersection
             after the sign (it can be in the next clip: the pane keeps the clip of its frame), press P there, then Y. Enter = keep the
             current end (say why in the note). pass_frame is saved as CLIP:frame.
  relation : 16 sign pairs with an automatic relation (overlap / supplement). Two frames are shown, one per sign. Y = relation right.
Frame keys: Left/Right = -/+ 3 frames (Shift = 15), Up/Down = +/-1, click a pane to make it the active pane (the keys move that one).
  P = the vehicle passes the pole at the frame on the active pane (saved as pass_frame).   R = back to the starting frame.
Decision keys: Y / N / U (+ D "already labelled" for missing) / Enter = keep (pass tasks) / S = skip. Use the boxes for side, applies, note.
Output: <v3>/checks_review.csv (missing + pass tasks) and, for relations, human_ok / note written into the relations CSV.
annotations/ are never edited here.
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

# (id, clip, frame, code, certainty, hint) from experiments/verdict/audit_vlm_unmatched_review.json
MISSING = [
    ("L5", "MOVI1582", 450, "P.102", "sure", "bên phải, cạnh kênh, có biển xanh bên dưới; xem f343-443, đi ngang khoảng f450"),
    ("L9", "MOVI1584", 4430, "P.102", "sure", "bên trái, ở nút giao; xem f4351-4401, đi ngang khoảng f4430"),
    ("L14", "MOVI1586", 900, "P.131a", "sure", "bên phải, vỉa hè; xem f728-1130"),
    ("L21", "MOVI1587", 2820, "P.102", "sure", "góc trái, có biển tên đường bên dưới; xem f2807-2832"),
    ("L15/16", "MOVI1586", 2700, "P.102", "maybe", "P.102 trên dải giữa phía trước (cùng cột biển xanh có vạch); xem f2396-3026; có thể đã có nhãn"),
    ("L19", "MOVI1587", 199, "P.131a", "maybe", "cột ở nút giao, khoảng f199; có thể đã có nhãn"),
    ("L20", "MOVI1587", 1600, "P.102/P.127", "maybe", "agent thấy biển cấm rẽ, không thấy P.102/P.127 như VLM báo; xem f1572-1622"),
]
PASS = [
    ("MOVI1544", "r1", "P.127 trên giàn biển, f504. Đang là f629 (cột P.130+P.104 bên cạnh). Giàn ra khỏi mép trên khoảng f525-530. Với giàn treo, frame đi ngang theo chân giàn hay lúc giàn ra khỏi mép trên?"),
    ("MOVI1555", "n3", "P.127 trên giàn. Đang là f3565 (khớp cột n4). Agent: giàn ra khỏi mép trên khoảng f3515."),
    ("MOVI1595", "r3", "P.131a đang ghi 'không áp' (theo làn). Agent thấy biển quay mặt về xe, trên cột lề phải (f500-700), nghĩ là 'có áp'."),
]
SCAN = {"L9", "L19", "L20"}  # show three frames (-100, 0, +100) so the sign can be found, and reopen until a pass frame is set
END = [("MOVI1572", "m3"), ("MOVI1572", "s14"), ("MOVI1586", "m1"), ("MOVI1592", "m1")]
FIELDS = ["task", "kind", "decision", "pass_frame", "side", "applies", "status", "note"]

PAGE = """<!doctype html><meta charset=utf-8><title>Street-view checks</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:10px}
b{color:#facc15}#q{font-size:14px;max-width:1500px;margin:3px 0 6px;line-height:1.4}
#panes{display:flex;gap:8px;flex-wrap:wrap}.pane{cursor:pointer}.pane img{display:block;border:3px solid #333;max-width:100%}.pane.act img{border-color:#facc15}
.pane span{font-size:12px}
button{font-size:14px;padding:6px 10px;margin:2px 3px 2px 0;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.ok{background:#16a34a}button.no{background:#dc2626}button.un{background:#ca8a04}
input,select{padding:5px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
</style>
<div id=meta></div><div id=q></div><div id=panes></div>
<div><button onclick="mv(-15)">-15</button><button onclick="mv(-3)">-3</button><button onclick="mv(3)">+3</button><button onclick="mv(15)">+15</button>
<button onclick="resetF()">Về frame đầu (R)</button><button onclick="setPass()">Xe ngang cột tại frame này (P)</button> <b id=pp></b></div>
<div id=btns style="margin-top:4px"></div>
<div style="margin-top:4px">Bên: <select id=side><option></option><option>left</option><option>right</option></select>
Áp cho đường mình: <select id=applies><option></option><option>yes</option><option>no</option></select>
frame đi ngang: <input id=pf size=7> <input id=note size=60 placeholder="ghi chú"></div>
<script>
let T=[],i=0,act=0,fr=[];
async function init(){T=await (await fetch('/api/tasks')).json();const k=T.findIndex(t=>!t.status);i=k<0?0:k;show()}
function show(){const t=T[i];if(!t){document.body.innerHTML='<h2>Xong.</h2>';return}
 fr=t.panes.map(p=>p.frame);act=0;
 document.getElementById('meta').innerHTML=`${i+1}/${T.length} · <b>${t.kind}</b> · <b>${t.task}</b> · trạng thái <b>${t.status||'-'}</b>`+(t.decision?` · đã chọn <b>${t.decision}</b>`:'');
 document.getElementById('q').textContent=t.question;
 document.getElementById('side').value=t.side||'';document.getElementById('applies').value=t.applies||'';document.getElementById('pf').value=t.pass_frame||'';document.getElementById('note').value=t.note_h||'';
 const B={missing:[['Có biển thật, chưa có nhãn (Y)','real','ok'],['Đã có nhãn rồi (D)','labelled','ok'],['Không có biển (N)','absent','no']],
  pass:[['Giữ nhãn hiện tại (Enter)','keep','ok'],['Đổi: dùng frame đi ngang + áp ở các ô (Y)','change','ok']],
  end:[['Kết thúc ở nút giao tôi chọn (Y)','intersection','ok'],['Giữ kết thúc hiện tại, ghi lý do (Enter)','keep','ok']],
  relation:[['Quan hệ đúng (Y)','y','ok'],['Quan hệ sai (N)','n','no']]}[t.kind];
 document.getElementById('btns').innerHTML=B.map(b=>`<button class="${b[2]}" onclick="decide('${b[1]}')">${b[0]}</button>`).join('')+'<button class=un onclick="decide(\\'unsure\\')">Chưa chắc (U)</button><button onclick="decide(\\'skip\\')">Bỏ qua (S)</button><button onclick="go(i-1)">&larr; trước</button>';
 drawPanes();window.scrollTo(0,0)}
function drawPanes(){const t=T[i];document.getElementById('panes').innerHTML=t.panes.map((p,k)=>`<div class="pane ${k===act?'act':''}" onclick="act=${k};drawPanes()"><img src="/frame/${i}/${k}/${fr[k]}.jpg"><span>${p.label}: frame ${fr[k]} (${fr[k]-p.frame>=0?'+':''}${fr[k]-p.frame})</span></div>`).join('')}
function mv(d){fr[act]=Math.max(0,fr[act]+d);drawPanes()}
function resetF(){fr[act]=T[i].panes[act].frame;drawPanes()}
function setPass(){const t=T[i],v=t.kind==='end'?t.panes[act].clip+':'+fr[act]:fr[act];document.getElementById('pf').value=v;document.getElementById('pp').textContent='pass_frame = '+v}
async function decide(d){const t=T[i];t.note_h=document.getElementById('note').value;t.side=document.getElementById('side').value;t.applies=document.getElementById('applies').value;t.pass_frame=document.getElementById('pf').value;
 if(d==='skip'){t.status='skip'}else{t.status=d==='unsure'?'unsure':'ok';t.decision=d}
 await fetch('/api/save',{method:'POST',body:JSON.stringify(t)});go(i+1)}
function go(k){i=Math.min(Math.max(0,k),T.length);show()}
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT'||e.target.tagName==='SELECT')return;const k=e.key,t=T[i];if(!t)return;
 if(k==='ArrowRight')mv(e.shiftKey?15:3);else if(k==='ArrowLeft')mv(e.shiftKey?-15:-3);else if(k==='ArrowUp'){e.preventDefault();mv(1)}else if(k==='ArrowDown'){e.preventDefault();mv(-1)}
 else if(k==='p'||k==='P')setPass();else if(k==='r'||k==='R')resetF();else if(k==='u'||k==='U')decide('unsure');else if(k==='s'||k==='S')decide('skip');
 else if(t.kind==='missing'){if(k==='y'||k==='Y')decide('real');else if(k==='d'||k==='D')decide('labelled');else if(k==='n'||k==='N')decide('absent')}
 else if(t.kind==='pass'){if(k==='Enter')decide('keep');else if(k==='y'||k==='Y')decide('change')}
 else if(t.kind==='end'){if(k==='Enter')decide('keep');else if(k==='y'||k==='Y')decide('intersection')}
 else{if(k==='y'||k==='Y')decide('y');else if(k==='n'||k==='N')decide('n')}});
init();
</script>"""


def serve(v3: Path, videos: Path, relations: Path | None, port: int) -> None:
    ann = {f.stem: {r["id"]: r for r in json.loads(f.read_text(encoding="utf-8"))["regulations"]} for f in (v3 / "annotations").glob("*.json")}
    out = v3 / "checks_review.csv"
    old = {r["task"]: r for r in csv.DictReader(out.open(encoding="utf-8-sig"))} if out.exists() else {}
    tasks: list[dict] = []
    for tid, clip, fr, code, cert, hint in MISSING:
        tasks.append({"task": f"{tid} {clip}", "kind": "missing", "question": f"VLM đơn báo {code} ({cert}) quanh f{fr}. Gợi ý của agent: {hint}. Có biển thật mà đáp án chưa có không?",
                      "panes": [{"clip": clip, "frame": fr + d, "label": f"{clip} {code} ({d:+d})"} for d in ((-100, 0, 100) if tid in SCAN else (0,))]})
    for clip, rid, q in PASS:
        r = ann[clip][rid]
        tasks.append({"task": f"{clip} {rid}", "kind": "pass", "question": q + f" [hiện tại: sign_frame {r.get('sign_frame')}, frame_start {r.get('frame_start')}, applies {json.dumps(r.get('applies_to_ego_road'), ensure_ascii=False)[:120]}]",
                      "panes": [{"clip": clip, "frame": int(r.get("frame_start") or r["sign_frame"]), "label": f"{clip} {rid} {r['sign']} (frame_start)"},
                                {"clip": clip, "frame": int(r["sign_frame"]), "label": f"{clip} {rid} (sign_frame)"}]})
    for clip, rid in END:
        r = ann[clip][rid]
        e = r["end"]
        tasks.append({"task": f"{clip} {rid} end", "kind": "end",
                      "question": f"{r['sign']}: vùng đang kết thúc ở biển cùng họ ({e['clip']} f{e['frame']}, {e['reason']}). Ontology: kết thúc ở nút giao đầu tiên hoặc DP.135. Tìm nút giao đầu tiên sau biển (có thể ở clip kế), bấm P ở frame xe tới nút giao, rồi Y. Bằng chứng agent: {e.get('evidence', '')[:300]}",
                      "panes": [{"clip": clip, "frame": int(r.get("frame_start") or r["sign_frame"]), "label": f"{clip} {rid} frame_start"},
                                {"clip": e["clip"], "frame": int(e["frame"]), "label": f"{e['clip']} end hiện tại"}]})
    rel_rows: list[dict] = []
    fields_rel: list[str] = []
    if relations and relations.exists():
        with relations.open(encoding="utf-8-sig", newline="") as fh:
            rd = csv.DictReader(fh)
            fields_rel = rd.fieldnames
            rel_rows = list(rd)
        for r in rel_rows:
            panes = []
            for key in ("first", "second"):
                clip, rid = r[key].split("|")
                a = ann[clip][rid]
                panes.append({"clip": clip, "frame": int(a["sign_frame"]), "label": f"{r[key]} {a['sign']}"})
            tasks.append({"task": f"{r['first']} -> {r['second']}", "kind": "relation", "rel": r["first"] + ">" + r["second"],
                          "question": f"Quan hệ tự động: {r['relation']}, cách nhau {r['gap_s']} s ({r['first_sign']} rồi {r['second_sign']}, tập {r['split']}). Đúng không?", "panes": panes,
                          "status": "ok" if r["human_ok"] else "", "decision": r["human_ok"], "note_h": r["note"]})
    for t in tasks:
        o = old.get(t["task"])
        if o and t["kind"] != "relation":
            t.update({"status": o["status"], "decision": o["decision"], "pass_frame": o["pass_frame"], "side": o["side"], "applies": o["applies"], "note_h": o["note"]})
            if t["kind"] == "missing" and t["task"].split()[0] in SCAN and (o["status"] == "unsure" or (o["decision"] == "real" and o["applies"] != "no" and not o["pass_frame"])):
                t["status"] = ""  # not finished: no pass frame yet

    def store() -> None:
        tmp = out.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows({**t, "note": t.get("note_h", "")} for t in tasks if t["kind"] != "relation")
        tmp.replace(out)
        if rel_rows:
            tmp = relations.with_suffix(".tmp")
            with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=fields_rel)
                w.writeheader()
                w.writerows(rel_rows)
            tmp.replace(relations)

    store()
    caps: dict[str, cv2.VideoCapture] = {}
    lock = threading.Lock()
    cache: dict[tuple, bytes] = {}

    def video_path(clip: str) -> str:
        for p in glob.glob(str(videos / "**" / f"{clip}.mp4"), recursive=True):
            if cv2.VideoCapture(p).get(cv2.CAP_PROP_FRAME_COUNT) > 100:
                return p
        raise FileNotFoundError(clip)

    def frame(i: int, k: int, f: int) -> bytes:
        clip = tasks[i]["panes"][k]["clip"]
        with lock:
            key = (clip, f)
            if key in cache:
                return cache[key]
            if clip not in caps:
                caps[clip] = cv2.VideoCapture(video_path(clip))
            caps[clip].set(cv2.CAP_PROP_POS_FRAMES, max(0, f))
            ok, fr = caps[clip].read()
            if not ok:
                return b""
            w = {1: 1100, 2: 760}.get(len(tasks[i]["panes"]), 600)
            fr = cv2.resize(fr, (w, int(fr.shape[0] * w / fr.shape[1])))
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
                self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif p == "/api/tasks":
                self._send(json.dumps(tasks, ensure_ascii=False).encode("utf-8"), "application/json")
            elif p.startswith("/frame/"):
                i, k, f = p[7:-4].split("/")
                self._send(frame(int(i), int(k), int(f)), "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for t in tasks:
                if t["task"] == body["task"]:
                    for k in ("status", "decision", "pass_frame", "side", "applies", "note_h"):
                        t[k] = body.get(k, t.get(k, ""))
                    if t["kind"] == "relation":
                        for r in rel_rows:
                            if r["first"] + ">" + r["second"] == t["rel"]:
                                r["human_ok"] = t["decision"] if t["decision"] in ("y", "n") else ""
                                r["note"] = t["note_h"]
            store()
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    print(f"{len(tasks)} tasks -> http://localhost:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--v3", type=Path, default=Path("labels/streetview_v3"))
    ap.add_argument("--videos", type=Path, default=Path("data"))
    ap.add_argument("--relations", type=Path, default=Path("experiments/verdict/relations_check.csv"))
    ap.add_argument("--port", type=int, default=8775)
    a = ap.parse_args()
    serve(a.v3.resolve(), a.videos.resolve(), a.relations.resolve() if a.relations else None, a.port)
