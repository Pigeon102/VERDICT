from verdict.events.collect import from_tracks, merge, video_end
from verdict.events.intersection import from_scores, peaks
from verdict.geometry.ego_s import constant_speed, s_at
from verdict.geometry.sign_position import sign_s
from verdict.schemas.io import BBox, Track


def test_constant_speed_and_lookup():
    st = constant_speed(31, fps=30, speed_mps=9.0)
    assert st[30].s == 9.0 and st[30].sigma > st[1].sigma
    assert s_at(st, 15).frame == 15


def test_sign_s_is_last_frame():
    st = constant_speed(100, fps=10, speed_mps=10)
    t = Track(1, [("a", 1.0)], [10, 20, 30], [BBox(0, 0, 1, 1)] * 3)
    assert sign_s(t, st).s == 30.0


def test_events_from_tracks_same_family_and_merge():
    st = constant_speed(200, fps=10, speed_mps=10)
    t1 = Track(1, [("Speed limit 50hm/h", 0.9)], [10], [BBox(0, 0, 1, 1)])
    t2 = Track(2, [("Speed limit 70hm/h", 0.8)], [50], [BBox(0, 0, 1, 1)])
    cmap = {"Speed limit 50hm/h": "P.127", "Speed limit 70hm/h": "P.127"}
    evs = from_tracks([t1, t2], cmap, st, family={"P.127": "speed_limit"}, min_gap_frames=30)
    assert [e.type for e in evs] == ["P.127", "P.127", "same_family_sign"]
    merged = merge(evs, [video_end(st)])
    assert [e.event_id for e in merged] == ["E1", "E2", "E3", "E4"]
    assert merged[-1].type == "video_end"
    assert [e.s for e in merged] == sorted(e.s for e in merged)


def test_same_family_needs_a_different_sign():
    st = constant_speed(400, fps=10, speed_mps=10)
    cmap = {"Speed limit 60hm/h": "P.127"}
    fam = {"P.127": "speed_limit"}
    # one sign split by the tracker into adjacent tracks: no replacement
    a = Track(1, [("Speed limit 60hm/h", 0.9)], [10, 11, 12], [BBox(0, 0, 1, 1)] * 3)
    b = Track(2, [("Speed limit 60hm/h", 0.9)], [14, 15], [BBox(0, 0, 1, 1)] * 2)
    assert [e.type for e in from_tracks([a, b], cmap, st, fam, min_gap_frames=30)] == ["P.127", "P.127"]
    # a later sign with the same value read from the crop repeats the rule: no replacement
    c = Track(3, [("Speed limit 60hm/h", 0.9)], [200], [BBox(0, 0, 1, 1)])
    evs = from_tracks([a, c], cmap, st, fam, values={1: 60, 3: 60}, min_gap_frames=30)
    assert "same_family_sign" not in [e.type for e in evs]
    # a later sign with another value replaces the old one
    evs = from_tracks([a, c], cmap, st, fam, values={1: 60, 3: 80}, min_gap_frames=30)
    assert [e.type for e in evs][-1] == "same_family_sign"


def test_intersection_peaks():
    scores = [0.1, 0.5, 0.2, 0.1, 0.1, 0.1, 0.8, 0.9, 0.3]
    assert peaks(scores, 0.3) == [1, 7]
    evs = from_scores(scores, frame_step=6, states=constant_speed(100))
    assert [e.frame for e in evs] == [6, 42] and evs[1].conf == 0.9
