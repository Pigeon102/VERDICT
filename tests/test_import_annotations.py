"""scripts/import_annotations.py on an export shaped exactly like the Verdict Zone Annotator's addFactBtn."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def fact(fid, rtype, value, video, t0, t1, f0, f1, start_open=False, end_open=False, **extra):
    f = {
        "id": fid,
        "regulation": {"type": rtype, "value": value, "supplementary_info": ""},
        "zone": {"unit": "meter", "s_start": 0, "s_end": None if end_open else 40, "end_open": end_open,
                 "video_id": video, "source_clip": None, "capture_time": 1.2, "canvas_w": 1280, "canvas_h": 960,
                 "sign_bbox": {"x": 10, "y": 20, "w": 30, "h": 30}, "lane_boundaries": []},
        "lane_scope": ["ALL"],
        "temporal": {"unit": "timestamp", "fps": 30, "t_start": t0, "t_end": t1, "frame_start": f0,
                     "frame_end": f1, "start_open": start_open, "end_open": end_open},
        "vehicle_scope": ["all"], "condition": None, "schedule_note": "6h-22h", "lane_note": None, "linked_qa": [],
    }
    f.update(extra)
    return f


def run(tmp_path, *args):
    env = {**os.environ, "VERDICT_ROOT": str(tmp_path), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "import_annotations.py"), *args],
                          capture_output=True, text=True, cwd=ROOT, env=env)


@pytest.fixture()
def setup(tmp_path):
    clip = tmp_path / "data" / "01_videos" / "rbv_train_abc123"
    clip.mkdir(parents=True)
    (clip / "meta.json").write_text(json.dumps({"video_path": "train/videos/abc123.mp4"}))
    work = tmp_path / "results" / "work" / "rbv_train_abc123"
    work.mkdir(parents=True)
    (work / "ego_s.csv").write_text("frame,s,sigma\n" + "".join(f"{i},{i * 0.5},0\n" for i in range(301)))
    export = {"generated_at": "2026-09-27T10:00:00Z", "fact_count": 3, "facts": [
        fact("r1", "no_parking", "cấm đỗ", "abc123.mp4", "00:01.0", "00:06.0", 30, 180, end_reason="intersection"),
        fact("r2", "custom", "biển lạ", "missing.mp4", "00:02.0", "00:03.0", 60, 90),
        fact("r3", "speed_limit", "P.127 50", "abc123", None, None, None, None, start_open=True, end_open=True),
    ]}
    f = tmp_path / "verdict_dataset.json"
    f.write_text(json.dumps(export, ensure_ascii=False), encoding="utf-8")
    return tmp_path, f


def test_import_normalises_and_reports(setup):
    tmp, f = setup
    r = run(tmp, str(f), "--name", "b1", "--x6-gold")
    assert r.returncode == 1, r.stdout + r.stderr          # r2 has errors
    out = tmp / "data" / "05_silver_zone" / "annotations" / "b1"
    recs = [json.loads(line) for line in (out / "zones.jsonl").read_text(encoding="utf-8").splitlines()]
    r1, r2, r3 = recs
    assert r1["sign"] == "P.131a" and r1["clip_id"] == "rbv_train_abc123" and (r1["frame_start"], r1["frame_end"]) == (30, 180)
    assert "warning:meters_are_hint" in r1["issues"] and not any(i.startswith("error") for i in r1["issues"])
    assert {"error:unmapped_type", "error:clip_not_found"} <= set(r2["issues"])
    assert r3["sign"] == "P.127" and r3["start_before_clip"] and r3["end_open"] and r3["frame_start"] == 0
    gold = [json.loads(line) for line in (out / "gold.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [g["regulation"] for g in gold] == ["verdict_dataset:r1", "verdict_dataset:r3"]
    assert gold[0]["zone"] == [15.0, 90.0] and gold[0]["clip_end"] == 150.0 and gold[1]["zone"][1] is None
    assert "clip_not_found" in (out / "report.md").read_text(encoding="utf-8")


def test_generated_facts_parse_in_clingo(setup):
    clingo = pytest.importorskip("clingo")
    tmp, f = setup
    run(tmp, str(f), "--name", "b2")
    lp = (tmp / "data" / "05_silver_zone" / "annotations" / "b2" / "facts.lp").read_text(encoding="utf-8")
    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], lp)
    ctl.ground([("base", [])])
    atoms = []
    ctl.solve(on_model=lambda m: atoms.extend(str(s) for s in m.symbols(atoms=True)))
    assert 'gold_zone_frames(verdict_dataset_r1,30,180)' in atoms
    assert 'gold_zone_open(verdict_dataset_r3,0)' in atoms
    assert 'gold_end_reason(verdict_dataset_r1,"intersection")' in atoms
