"""S.508 grammar (QCVN 41:2024 Phụ lục F.10): time of day, weekdays, odd/even days, minimum duration.
Every expected value below was worked out by hand from the plate text, not copied from the parser."""
import pytest

from verdict.perception.ocr_grammar import fold, parse

R = lambda a, b, **kw: {"from": a, "to": b, **kw}            # noqa: E731


@pytest.mark.parametrize("text,ranges", [
    ("6h-22h", [R("06:00", "22:00")]),
    ("6:00-22:00", [R("06:00", "22:00")]),
    ("06h00 - 22h00", [R("06:00", "22:00")]),
    ("Từ 6h đến 22h", [R("06:00", "22:00")]),
    ("6 giờ - 22 giờ", [R("06:00", "22:00")]),
    ("6-22h", [R("06:00", "22:00")]),                        # unit on one side is enough
    ("600-2200", [R("06:00", "22:00")]),                     # OCR dropped the colons
    ("6:00 - 9:00 16:00-19:00", [R("06:00", "09:00"), R("16:00", "19:00")]),
    ("22h-6h", [R("22:00", "06:00", overnight=True)]),
    ("0h-24h", [R("00:00", "24:00")]),
])
def test_time_ranges(text, ranges):
    out = parse("S.508", [text])
    assert out["status"] == "ok" and out["ranges"] == ranges
    assert (out["from"], out["to"]) == (ranges[0]["from"], ranges[0]["to"])


@pytest.mark.parametrize("text", ["6:75-7:00", "24h30-6h", "25h-26h", "6h-6h",   # invalid -> not clamped
                                  "6-22",                                        # no unit: could be anything
                                  "TẠM THỜI", "???", ""])
def test_rejected(text):
    assert parse("S.508", [text]) == {"status": "unknown"}


@pytest.mark.parametrize("text,days", [
    ("T2-T6", [1, 2, 3, 4, 5]),
    ("Thứ 2 - Thứ 6", [1, 2, 3, 4, 5]),
    ("Từ thứ hai đến thứ sáu", [1, 2, 3, 4, 5]),
    ("Thứ bảy, Chủ nhật", [6, 7]),
    ("T7-CN", [6, 7]),
    ("CN-T2", [7, 1]),                                        # wraps past Sunday
    ("T2, T4, T6", [1, 3, 5]),
    ("Mon-Fri", [1, 2, 3, 4, 5]),
])
def test_weekdays(text, days):
    assert parse("S.508", [text]) == {"status": "ok", "weekdays": days}


def test_digit_after_thu_is_a_time_not_a_weekday():
    assert parse("S.508", ["Thứ 7 7:00-9:00"])["weekdays"] == [6]          # Saturday, 7 o'clock
    out = parse("S.508", ["Thu 7:00-9:00"])                                 # "Thu" = Thursday, 7 is the hour
    assert out["weekdays"] == [4] and out["ranges"] == [R("07:00", "09:00")]
    assert "weekdays" not in parse("S.508", ["T7h-9h"])


@pytest.mark.parametrize("text,parity", [("Ngày chẵn", "even"), ("NGÀY LẺ", "odd"), ("Ngày lẽ", "odd"),
                                         ("ngay chan", "even")])
def test_day_parity(text, parity):
    assert parse("S.508", [text]) == {"status": "ok", "day_parity": parity}


@pytest.mark.parametrize("text,minutes", [("> 5 phút", 5), ("Dừng quá 5 phút", 5), ("> 10'", 10), ("trên 15 phút", 15)])
def test_min_duration(text, minutes):
    assert parse("S.508", [text]) == {"status": "ok", "min_duration_min": minutes}


def test_combined_two_lines():
    out = parse("S.508", ["T2-T6", "6:00-9:00 16:00-19:00"])
    assert out["weekdays"] == [1, 2, 3, 4, 5] and len(out["ranges"]) == 2


def test_fold():
    assert fold("Đường Ngày LẺ") == "duong ngay le"
