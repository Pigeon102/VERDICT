"""Quick review tool for labels/streetview_v3/checklist.csv (localhost, saves live into the CSV).

    python scripts/streetview_review_tool.py serve [--csv labels/streetview_v3/checklist.csv] [--port 8767]

Keys: y = đúng, n = sai, / (or ?) = không quyết được; each key fills the highlighted column and moves to the next.
Backspace = back one column, Enter / Right = next item, Left = previous item.
Type in the fix_note box when a column is n, e.g. "end = MOVI1544 f2780". The JSON files in annotations/ are never touched.
Rows with group "blurry_code" only ask code_ok (is the sign really P.130 / P.131a / ...).
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

COLS = ["code_ok", "pass_ok", "end_ok", "applies_ok"]
ASK = {
    "code_ok": "Mã biển ĐÚNG? (y = đúng, n = sai)",
    "pass_ok": "Frame pass ĐÚNG (lệch không quá 25 frame ~1 s so với lúc xe ngang biển, biển vừa ra khỏi ảnh)? y = đúng, n = lệch quá",
    "end_ok": "Điểm end ĐÚNG (nút giao đầu tiên trên đường mình đi, hoặc biển hết hiệu lực)? y = đúng, n = sai",
    "applies_ok": "Nhãn applies (có / không áp cho đường mình) ĐÚNG? y = nhãn đúng, n = nhãn sai",
}

PAGE = """<!doctype html><meta charset=utf-8><title>Duyệt streetview v3</title>
<style>
body{font-family:system-ui;background:#111;color:#eee;margin:0;padding:14px}
#top{display:flex;gap:16px;align-items:baseline;flex-wrap:wrap;margin-bottom:8px}
#meta{font-size:15px;opacity:.9} b{color:#facc15}
#img{max-width:100%;max-height:62vh;border:1px solid #444;display:block}
.row{display:flex;align-items:center;gap:8px;margin:7px 0;padding:6px;border-radius:6px}
.row.focus{background:#1f2937;outline:2px solid #facc15}.row.off{opacity:.35}
.q{flex:1;font-size:14px}
button{font-size:17px;padding:8px 18px;border:0;border-radius:6px;cursor:pointer;background:#374151;color:#fff}
button.sel.y{background:#16a34a}button.sel.n{background:#dc2626}button.sel.q{background:#ca8a04}
input{width:100%;box-sizing:border-box;padding:8px;font-size:15px;background:#1f2937;color:#eee;border:1px solid #555;border-radius:6px}
#nav button{margin-right:8px}
</style>
<div id=top><b id=t></b><span id=meta></span></div>
<img id=img>
<div id=rows></div>
<input id=note placeholder="fix_note (khi có n): ghi giá trị đúng, ví dụ end = MOVI1544 f2780">
<div id=nav style="margin-top:8px"><button onclick="go(i-1)">&larr; trước</button><button onclick="go(i+1)">tiếp &rarr;</button>
<span style="opacity:.6;font-size:13px">y đúng · n sai · / không chắc · Backspace lùi cột · Enter tiếp mục</span></div>
<script>
const COLS=%COLS%, ASK=%ASK%;
let items=[], i=0, f=0;
const cols=()=>items[i].group==='blurry_code'?['code_ok']:(items[i].sign==='P.102'?['code_ok','pass_ok','applies_ok']:COLS);
async function init(){items=await (await fetch('/api/items')).json();
 const k=items.findIndex(x=>cols().length&&!COLS.every(c=>x[c]));i=Math.max(0,k);show()}
function show(){
 if(!items[i]){document.body.innerHTML='<h2>Xong tất cả. Kết quả đã lưu trong CSV.</h2>';return}
 const it=items[i];f=cols().findIndex(c=>!it[c]);if(f<0)f=0;
 document.getElementById('t').textContent=`${i+1}/${items.length}  ${it.item}`;
 document.getElementById('meta').innerHTML=`nhóm <b>${it.group}</b> · mã <b>${it.sign}</b> · sign ${it.sign_frame} · pass <b>${it.pass_frame||'-'}</b> · end <b>${it.end||'-'}</b> · applies <b>${it.applies||'-'}</b>`;
 document.getElementById('img').src='/sheet/'+i+'?'+Date.now();
 document.getElementById('note').value=it.fix_note||'';
 render()}
function render(){const it=items[i],cs=cols();
 document.getElementById('rows').innerHTML=COLS.map(c=>{const on=cs.includes(c);
  const b=['y','n','?'].map(v=>`<button class="${it[c]===v?'sel '+(v==='?'?'q':v):''}" onclick="set('${c}','${v}')">${v}</button>`).join('');
  return `<div class="row ${on?'':'off'} ${on&&cs[f]===c?'focus':''}"><span class=q>${c}: ${ASK[c]}</span>${on?b:'(bỏ trống)'}</div>`}).join('')}
async function save(){const it=items[i];it.fix_note=document.getElementById('note').value;
 await fetch('/api/save',{method:'POST',body:JSON.stringify(it)})}
async function set(c,v){items[i][c]=v;await save();const cs=cols();
 const nx=cs.findIndex(x=>!items[i][x]);if(nx>=0){f=nx;render()}else{go(i+1)}}
async function go(k){await save();i=Math.min(Math.max(0,k),items.length);show()}
addEventListener('keydown',e=>{if(e.target.id==='note'){if(e.key==='Enter'){e.preventDefault();go(i+1)}return}
 const c=cols()[f];
 if(e.key==='y')set(c,'y');else if(e.key==='n'){set(c,'n');setTimeout(()=>document.getElementById('note').focus(),50)}
 else if(e.key==='/'||e.key==='?'){e.preventDefault();set(c,'?')}
 else if(e.key==='Backspace'){e.preventDefault();f=Math.max(0,f-1);render()}
 else if(e.key==='Enter'||e.key==='ArrowRight')go(i+1);else if(e.key==='ArrowLeft')go(i-1)});
init();
</script>"""


def load(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        return rd.fieldnames, list(rd)


def store(path: Path, fields: list[str], rows: list[dict]) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def serve(csv_path: Path, port: int) -> None:
    fields, rows = load(csv_path)
    bak = csv_path.with_name(csv_path.stem + ".orig.csv")
    if not bak.exists():
        shutil.copy(csv_path, bak)
    root = csv_path.parent
    page = PAGE.replace("%COLS%", json.dumps(COLS)).replace("%ASK%", json.dumps(ASK, ensure_ascii=False))

    class H(BaseHTTPRequestHandler):
        def _send(self, body: bytes, ctype: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self._send(page.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/items":
                self._send(json.dumps(rows, ensure_ascii=False).encode("utf-8"), "application/json")
            elif self.path.startswith("/sheet/"):
                r = rows[int(self.path[7:].split("?")[0])]
                p = root / r["sheet"]
                self._send(p.read_bytes() if p.exists() else b"", "image/jpeg" if p.suffix == ".jpg" else "image/png")
            else:
                self.send_error(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in rows:
                if r["item"] == body["item"]:
                    for c in COLS + ["fix_note"]:
                        r[c] = body.get(c, "")
            store(csv_path, fields, rows)
            self._send(b"{}", "application/json")

        def log_message(self, *a):
            pass

    done = sum(1 for r in rows if all(r[c] for c in COLS[:1]))
    print(f"{len(rows)} items ({done} with code_ok filled) -> http://localhost:{port}  (saving live into {csv_path}; backup {bak.name})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--csv", type=Path, default=Path("labels/streetview_v3/checklist.csv"))
    ap.add_argument("--port", type=int, default=8767)
    a = ap.parse_args()
    serve(a.csv.resolve(), a.port)
