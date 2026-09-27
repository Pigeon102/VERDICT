"""Frame reading, supplementary-sign candidates and pre-label export (the parts that run before a detector exists)."""
import numpy as np
import pytest

from verdict.perception.frames import resolve_source
from verdict.perception.prelabel import pick_frames, yolo_line
from verdict.perception.supp_candidates import SUPP_ID_OFFSET, panel_score, propose, region_below
from verdict.schemas.io import BBox, Track


def plate(h=30, w=60):
    img = np.full((h, w, 3), 235, np.uint8)
    img[10:14, 8:52] = 20          # a line of "text"
    return img


def scene(with_plate=True):
    img = np.full((200, 300, 3), (60, 110, 60), np.uint8)   # green-ish background
    img[40:80, 120:160] = (0, 0, 200)                       # red sign
    if with_plate:
        img[84:112, 118:162] = plate(28, 44)
    return img


def test_panel_score():
    assert panel_score(plate()) > 0.3
    assert panel_score(np.full((30, 60, 3), 235, np.uint8)) == 0          # blank white, no text
    assert panel_score(np.full((30, 60, 3), (60, 110, 60), np.uint8)) == 0


def test_region_below():
    r = region_below(BBox(100, 100, 140, 140), height_ratio=0.5)
    assert r.y1 > 140 and r.height == pytest.approx(20) and r.width == pytest.approx(44)


def test_propose_streams_frames():
    main = Track(7, [("No Left Turn", 0.9)], [0, 1], [BBox(120, 40, 160, 80)] * 2)
    frames = iter([(0, scene(True)), (1, scene(False))])
    cands = propose([main], frames, min_score=0.15)
    assert len(cands) == 1
    c = cands[0]
    assert c.track_id == SUPP_ID_OFFSET + 7 and c.is_supplement and c.frames == [0]


def test_prelabel_helpers():
    assert yolo_line(2, BBox(0, 0, 50, 100), 100, 200) == "2 0.250000 0.250000 0.500000 0.500000"
    t = Track(1, [("x", 1.0)], list(range(100)), [BBox(0, 0, 1, 1)] * 100)
    assert len(pick_frames([t], 10)) == 10 and len(pick_frames([t], 0)) == 100


def test_resolve_source(tmp_path):
    clip = tmp_path / "rb_1"
    (clip / "frames").mkdir(parents=True)
    assert resolve_source(clip) == clip / "frames"
    vid = tmp_path / "d7"
    vid.mkdir()
    (vid / "video.mp4").write_bytes(b"")
    assert resolve_source(vid) == vid / "video.mp4"
    with pytest.raises(FileNotFoundError):
        resolve_source(tmp_path / "missing_dir_is_empty")


def test_relink_joins_split_tracks():
    from verdict.perception.detect_track import relink
    a = Track(1, [("Speed limit 50hm/h", 0.8)], [1], [BBox(1000, 500, 1040, 540)])
    b = Track(2, [("Speed limit 50hm/h", 0.6)], [2], [BBox(1100, 480, 1160, 540)])
    c = Track(3, [("Speed limit 50hm/h", 0.7)], [3], [BBox(1250, 450, 1340, 540)])
    other = Track(4, [("No Entry", 0.9)], [2], [BBox(1100, 480, 1160, 540)])
    far = Track(5, [("Speed limit 50hm/h", 0.9)], [2], [BBox(10, 10, 50, 50)])
    out = relink([a, b, c, other, far], frame_width=2592)
    merged = [t for t in out if t.track_id == 1][0]
    assert merged.frames == [1, 2, 3] and merged.cls_topk[0][1] == pytest.approx(0.7)
    assert {t.track_id for t in out} == {1, 4, 5}
    assert relink([a, b], 2592, max_gap=0) == [a, b]
