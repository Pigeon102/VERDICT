"""End-to-end run of the pipeline executor on a tiny synthetic clip (frames folder).

The detector stage is replaced by a hand-written tracks.jsonl; everything after
it runs for real. Needs OpenCV (train env); the reason stage also needs clingo.
"""
import json

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

from verdict.pipeline.run import plan, run_clip  # noqa: E402
from verdict.schemas.io import BBox, Track  # noqa: E402
from verdict.utils.config import pipeline_config, project_paths  # noqa: E402
from verdict.utils.jsonl import read_jsonl, write_jsonl  # noqa: E402


def make_clip(tmp_path):
    clip = tmp_path / "clips" / "rb_demo"
    (clip / "frames").mkdir(parents=True)
    rng = np.random.default_rng(0)
    for i in range(7):
        img = np.full((360, 640, 3), (60, 110, 60), np.uint8)
        img[100:160, 300:360] = rng.integers(0, 255, (60, 60, 3), dtype=np.uint8)   # textured "sign"
        img[164:204, 297:363] = 235
        img[178:184, 305:355] = 15                                                    # plate text
        cv2.imwrite(str(clip / "frames" / f"{i:03d}.jpg"), img)
    return clip


def fake_detector(work):
    t = Track(1, [("No Left Turn", 0.92), ("No Right Turn", 0.03)], list(range(7)), [BBox(300, 100, 360, 160)] * 7)
    write_jsonl(work / "tracks.jsonl", [t])
    (work / "source.json").write_text(json.dumps({"clip_id": "rb_demo", "num_frames": 7, "fps": 0.6}))


def test_pipeline_until_packets_and_prelabel(tmp_path):
    clip = make_clip(tmp_path)
    work_root = tmp_path / "work"
    (work_root / "rb_demo").mkdir(parents=True)
    fake_detector(work_root / "rb_demo")
    cfg = pipeline_config()
    cfg["ego_s"].update(method="constant_speed", fps=0.6)
    paths = project_paths()
    stages = [s for s in plan(preset="packets", with_=["prelabel"]) if s.name != "detect_track"]
    rep = run_clip(clip, cfg, paths, stages, prelabel_dir=tmp_path / "prelabel", work_root=work_root)
    assert all(v.startswith("ok") for v in rep["stages"].values()), rep
    w = work_root / "rb_demo"

    cands = read_jsonl(w / "supp_candidates.jsonl")
    assert len(cands) == 1 and cands[0]["is_supplement"]
    groups = read_jsonl(w / "sign_groups.jsonl")
    assert groups[0]["supp_tracks"] == [cands[0]["track_id"]]
    crops = {r["track_id"]: r["crops"] for r in read_jsonl(w / "crops.jsonl")}
    assert len(crops[1]) == 3 and (w / crops[1][0]).exists()

    packets = read_jsonl(w / "packets" / "I4.jsonl")
    assert len(packets) == 1
    p = packets[0]
    assert p["sign_group"]["main"]["codes"][0]["code"] == "P.123a"
    assert p["sign_group"]["supplements"][0]["id"] == f"SUB{cands[0]['track_id']}"
    assert [e["type"] for e in p["timeline"]] == ["video_end"]

    assert (tmp_path / "prelabel" / "labels").is_dir()
    classes = (tmp_path / "prelabel" / "classes.txt").read_text().splitlines()
    assert classes == ["No Left Turn", "supplement_candidate"]
    assert len(list((tmp_path / "prelabel" / "labels").glob("*.txt"))) == 7

    rep2 = run_clip(clip, cfg, paths, stages, prelabel_dir=tmp_path / "prelabel", work_root=work_root)
    assert set(rep2["stages"].values()) == {"cached"}

    # MLLM stage replaced by a canned answer; validator + ASP run for real
    ir = {"regulation_id": "x", "semantic": {"sign": "P.123a"}, "termination": {"type": "open", "event": "open"},
          "evidence": [p["candidate_id"]]}
    write_jsonl(w / "ir_raw.jsonl", [{"candidate_id": p["candidate_id"], "raw": json.dumps(ir)}])
    run_clip(clip, cfg, paths, plan(only=["validate"]), work_root=work_root)
    assert read_jsonl(w / "validation.jsonl")[0]["ok"]
    pytest.importorskip("clingo")
    run_clip(clip, cfg, paths, plan(only=["reason"]), work_root=work_root)
    z = read_jsonl(w / "zones.jsonl")[0]
    assert z["abstain"] == [] and z["zone"][1] is None     # open zone from the sign position
