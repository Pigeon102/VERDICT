"""Labeling tool (tools/annotator): built file is fresh, its JS logic passes, and its export imports into the pipeline."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def test_built_tool_matches_ontology():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_annotator.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr + "\n-> run `make annotator` and commit tools/annotator/"


@needs_node
def test_core_js_unit_tests():
    r = subprocess.run([NODE, "--test", str(ROOT / "tests" / "annotator" / "core.test.mjs")],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]


EXPORT_JS = r"""
const fs = require("fs"), vm = require("vm");
const html = fs.readFileSync(process.argv[1], "utf8");
const grab = (id) => html.match(new RegExp(`<script id="${id}"[^>]*>([\\s\\S]*?)</script>`))[1];
const onto = JSON.parse(grab("va-ontology"));
const ctx = vm.createContext({}); vm.runInContext(grab("va-core"), ctx);
const st = { videoFile: "abc123.mp4", fps: 30, duration: 10, numFrames: 300, annotator: "A",
  regulations: [
    { id: "r1", sign: "P.130", sign_frame: 20, frame_start: 30, start_before_clip: false, frame_end: 180, end_open: false,
      end_reason: "intersection", supplements: [{ code: "S.508", text: "6:00-22:00" }], lane_scope: ["ALL"], vehicle_scope: ["all"], note: "" },
    { id: "r2", sign: "P.128", frame_start: 40, start_before_clip: false, frame_end: 250, end_open: false,
      end_reason: "length", supplements: [{ code: "S.501", text: "300 m" }] },
    { id: "r3", sign: "P.102", frame_start: 60, start_before_clip: false, end_open: true } ],
  events: [ { id: "e1", type: "intersection", frame: 182 }, { id: "e2", type: "minor_access", frame: 100 } ] };
for (const r of st.regulations) { const e = ctx.VACore.validateRegulation(onto, r, 300); if (e.length) throw new Error(r.id + ": " + e); }
process.stdout.write(JSON.stringify(ctx.VACore.buildExport(onto, st)));
"""


@needs_node
def test_export_imports_into_pipeline(tmp_path):
    out = subprocess.run([NODE, "-e", EXPORT_JS, str(ROOT / "tools" / "annotator" / "verdict_annotator.html")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    export = tmp_path / "abc123.verdict.json"
    export.write_text(out.stdout, encoding="utf-8")
    clip = tmp_path / "data" / "01_videos" / "rbv_train_abc123"
    clip.mkdir(parents=True)
    (clip / "meta.json").write_text(json.dumps({"video_path": "train/videos/abc123.mp4"}))
    work = tmp_path / "results" / "work" / "rbv_train_abc123"
    work.mkdir(parents=True)
    (work / "ego_s.csv").write_text("frame,s,sigma\n" + "".join(f"{i},{i * 0.5},0\n" for i in range(301)))
    env = {**os.environ, "VERDICT_ROOT": str(tmp_path), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "import_annotations.py"), str(export),
                        "--name", "b1", "--x6-gold"], capture_output=True, text=True, cwd=ROOT, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    d = tmp_path / "data" / "05_silver_zone" / "annotations" / "b1"
    recs = {x["regulation_id"].split(":")[1]: x for x in map(json.loads, (d / "zones.jsonl").read_text(encoding="utf-8").splitlines())}
    assert recs["r1"]["clip_id"] == "rbv_train_abc123" and recs["r1"]["sign"] == "P.130"
    assert recs["r1"]["supplements"][0]["value"]["from"] == "06:00"          # S.508 read by the OCR grammar
    assert recs["r1"]["issues"] == []                                        # e1 marks the junction at 182 (+2 frames)
    assert recs["r2"]["extent_length_m"] == 300.0 and recs["r2"]["end_reason"] == "length"
    assert recs["r3"]["end_open"] and recs["r3"]["end_reason"] is None
    events = [json.loads(x) for x in (d / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [e["type"] for e in events] == ["intersection", "minor_access"]
    gold = {g["regulation"].split(":")[1]: g for g in map(json.loads, (d / "gold.jsonl").read_text(encoding="utf-8").splitlines())}
    assert gold["r1"]["zone"] == [15.0, 90.0] and gold["r3"]["zone"][1] is None
    facts = (d / "facts.lp").read_text(encoding="utf-8")
    assert 'gold_event(' in facts and 'gold_extent_len_m(' in facts


def test_v2_checks_catch_bad_rows(tmp_path):
    doc = {"format": "verdict-annotations/2", "video": {"file": "nope.mp4", "fps": 30},
           "regulations": [{"id": "r1", "sign": "DP.135", "frame_start": 1, "end_open": True},
                           {"id": "r2", "sign": "P.102", "frame_start": 1, "frame_end": 9, "end_reason": "intersection"},
                           {"id": "r3", "sign": "P.130", "frame_start": 1, "frame_end": 90, "end_reason": "intersection"}],
           "events": [{"id": "e1", "type": "intersection", "frame": 300}]}
    f = tmp_path / "x.json"
    f.write_text(json.dumps(doc), encoding="utf-8")
    env = {**os.environ, "VERDICT_ROOT": str(tmp_path), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "import_annotations.py"), str(f), "--name", "b2"],
                       capture_output=True, text=True, cwd=ROOT, env=env)
    assert r.returncode == 1
    recs = [json.loads(x) for x in (tmp_path / "data/05_silver_zone/annotations/b2/zones.jsonl").read_text(encoding="utf-8").splitlines()]
    assert "error:sign_is_marker" in recs[0]["issues"]
    assert "error:road_entry_with_end" in recs[1]["issues"]
    assert "warning:end_event_not_marked" in recs[2]["issues"]              # the junction event is at 300, not ~90
    assert all("error:clip_not_found" in x["issues"] for x in recs)
