import numpy as np

from verdict.perception.crop_select import laplacian_var, select_top_k
from verdict.perception.grouping import group_signs
from verdict.perception.ocr import split_lines
from verdict.perception.ocr_grammar import parse
from verdict.schemas.io import BBox, Track


def test_sharp_crop_beats_blurry():
    rng = np.random.default_rng(0)
    sharp = (rng.random((40, 40)) * 255).astype(np.uint8)
    flat = np.full((40, 40), 128, np.uint8)
    assert laplacian_var(sharp) > laplacian_var(flat) == 0
    assert select_top_k([(flat, 0.9), (sharp, 0.5)], k=1) == [1]


def _track(tid, box, supp=False, frames=(1, 2, 3)):
    return Track(tid, [("x", 0.9)], list(frames), [box] * len(frames), is_supplement=supp)


def test_grouping_pairs_supplement_below_main():
    main = _track(1, BBox(100, 100, 140, 140))
    below = _track(2, BBox(102, 145, 138, 160), supp=True)
    far = _track(3, BBox(300, 145, 340, 160), supp=True)
    groups = group_signs([main, below, far])
    assert len(groups) == 1 and groups[0].supp_tracks == [2]


def test_grouping_needs_shared_frames():
    main = _track(1, BBox(100, 100, 140, 140), frames=(1, 2))
    supp = _track(2, BBox(102, 145, 138, 160), supp=True, frames=(10, 11))
    assert group_signs([main, supp])[0].supp_tracks == []


def test_split_lines_two_rows():
    img = np.full((40, 60), 255, np.uint8)
    img[5:12, 5:55] = 0
    img[25:33, 5:55] = 0
    assert split_lines(img) == [(5, 12), (25, 33)]


def test_grammar():
    assert parse("S.508", ["6h-22h"]) == {"status": "ok", "from": "06:00", "to": "22:00",
                                          "ranges": [{"from": "06:00", "to": "22:00"}]}
    assert parse("S.508", ["6:30 - 8:00", "16h30-18h"])["ranges"][1] == {"from": "16:30", "to": "18:00"}
    assert parse("S.502", ["150 m"]) == {"status": "ok", "distance_m": 150.0}
    assert parse("S.501", ["1,5 km"]) == {"status": "ok", "distance_m": 1500.0}
    assert parse("S.508", ["???"]) == {"status": "unknown"}
    assert parse("S.502", [""]) == {"status": "unknown"}
    assert parse("S.509", ["Trừ xe buýt"]) == {"status": "ok", "text": "Trừ xe buýt"}
