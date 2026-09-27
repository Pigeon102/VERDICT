"""Parse OCR text of a supplementary sign into a typed value.

Each supplement type has a small grammar (see the `value.grammar` field of the
ontology entry). Anything that does not match returns {"status": "unknown"}
instead of a guess, so the MLLM and ASP see the uncertainty. A wrong value is
worse than "unknown": invalid times (6:75, 25h) are rejected, not clamped.

S.508 "Biểu thị thời gian" (QCVN 41:2024, Phụ lục F.10) has four forms, which can be combined:
    time of day      "6h-22h", "06:00 - 22:00", "Từ 6h đến 22h", "6-22h", "600-2200" (OCR lost the colon)
                     -> ranges [{"from": "06:00", "to": "22:00"}]; "22h-6h" -> overnight: true
    days of week     "T2-T6", "Thứ 2 - Thứ 6", "Thứ bảy, Chủ nhật", "Mon-Fri"
                     -> weekdays [1..7], ISO numbering: 1 = Thứ 2 (Monday) ... 7 = Chủ nhật
    odd / even days  "Ngày chẵn", "Ngày lẻ" -> day_parity "even" | "odd"
    duration         "> 5 phút", "Quá 5 phút" -> min_duration_min 5

    parse("S.508", ["6h-22h"])  -> {"status": "ok", "from": "06:00", "to": "22:00",
                                    "ranges": [{"from": "06:00", "to": "22:00"}]}
    parse("S.502", ["150 m"])   -> {"status": "ok", "distance_m": 150.0}
    parse("S.501", ["1,5 km"])  -> {"status": "ok", "distance_m": 1500.0}
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

UNKNOWN: Dict[str, Any] = {"status": "unknown"}

_DISTANCE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(km|m)\b", re.IGNORECASE)
_WEIGHT = re.compile(r"(\d+(?:[.,]\d+)?)\s*t\b", re.IGNORECASE)


def fold(text: str) -> str:
    """Lower-case, drop Vietnamese diacritics (đ -> d), so OCR with or without accents matches alike."""
    t = unicodedata.normalize("NFD", text.lower().replace("đ", "d").replace("Đ", "d"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _num(s: str) -> float:
    return float(s.replace(",", "."))


# ---- time of day -------------------------------------------------------------------------------
# one time: "6", "6h", "6h30", "06:00", "6 gio 30", "6g"; `mark` tells whether it had a unit
_T = r"(\d{1,2})(?:\s*(h|g|gio|:)\s*(\d{2})?)?"
_SEP = r"\s*(?:-|–|—|~|den|to|->)\s*"
_RANGE = re.compile(r"(?<![\d:])" + _T + _SEP + _T + r"(?![\d:])")
_RANGE_4DIGIT = re.compile(r"(?<!\d)(\d{3,4})" + _SEP + r"(\d{3,4})(?!\d)")


def _valid(h: int, m: int) -> bool:
    return 0 <= m < 60 and (0 <= h < 24 or (h == 24 and m == 0))


def _hhmm(h: int, m: int) -> str:
    return f"{h:02d}:{m:02d}"


def _range(h1: int, m1: int, h2: int, m2: int) -> Optional[Dict[str, Any]]:
    if not (_valid(h1, m1) and _valid(h2, m2)) or (h1, m1) == (h2, m2):
        return None
    r: Dict[str, Any] = {"from": _hhmm(h1, m1), "to": _hhmm(h2, m2)}
    if (h2, m2) < (h1, m1):
        r["overnight"] = True
    return r


def parse_time_ranges(text: str) -> List[Dict[str, Any]]:
    """Time-of-day ranges. A range needs a unit on at least one side ("6-22h"), except the
    4-digit form "0600-2200" that OCR produces when it drops the colon."""
    t = fold(text)
    out: List[Dict[str, Any]] = []
    spans: List[Tuple[int, int]] = []
    for m in _RANGE.finditer(t):
        h1, u1, m1, h2, u2, m2 = m.groups()
        if not (u1 or u2):
            continue
        r = _range(int(h1), int(m1 or 0), int(h2), int(m2 or 0))
        if r:
            out.append(r)
            spans.append(m.span())
    for m in _RANGE_4DIGIT.finditer(t):
        if any(a <= m.start() < b for a, b in spans):
            continue
        a, b = m.group(1).zfill(4), m.group(2).zfill(4)
        r = _range(int(a[:2]), int(a[2:]), int(b[:2]), int(b[2:]))
        if r:
            out.append(r)
    return out


# ---- days of week ------------------------------------------------------------------------------
_DAY_WORDS = {"hai": 1, "ba": 2, "tu": 3, "nam": 4, "sau": 5, "bay": 6}
_EN = {"mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6, "sun": 7}
# "thứ 7" / "T7": the digit must not start a time ("Thu 7:00" is 7 o'clock, "T7h" too)
_DAY = (r"(?:(?:thu|t)\s*([2-7])(?![\d:h])|thu\s+(hai|ba|tu|nam|sau|bay)|(chu\s*nhat|cn)"
        r"|\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*)")
_DAY_RE = re.compile(r"(?<![a-z0-9])" + _DAY + r"(?![a-z0-9])")


def _day_value(groups: Tuple[Optional[str], ...]) -> int:
    num, word, sun, en = groups
    if num:
        return int(num) - 1           # "Thứ 2" = Monday = ISO 1
    if word:
        return _DAY_WORDS[word]
    if sun:
        return 7
    return _EN[en[:3]]


def parse_weekdays(text: str) -> List[int]:
    """ISO weekdays mentioned on the plate; "A - B" / "A đến B" is an inclusive range (wraps past Sunday)."""
    t = fold(text)
    # English "thu" (Thursday) vs Vietnamese "thu" (thứ): only read English days on an English-looking plate
    days = [(m.start(), m.end(), m.groups()) for m in _DAY_RE.finditer(t)
            if not (m.group(4) == "thu" and re.search(r"thu\s*[2-7](?![\d:h])|thu\s+(hai|ba|tu|nam|sau|bay)", t))]
    out: List[int] = []
    i = 0
    while i < len(days):
        a = _day_value(days[i][2])
        if i + 1 < len(days) and re.fullmatch(_SEP + r"|\s*(?:tu\s*)?", t[days[i][1]:days[i + 1][0]]) \
                and re.search(r"-|–|—|~|den|to", t[days[i][1]:days[i + 1][0]]):
            b = _day_value(days[i + 1][2])
            span = [(a - 1 + k) % 7 + 1 for k in range(((b - a) % 7) + 1)]
            out += span
            i += 2
        else:
            out.append(a)
            i += 1
    seen: List[int] = []
    for d in out:
        if d not in seen:
            seen.append(d)
    return seen


# ---- odd / even days, minimum duration -------------------------------------------------------------
def parse_day_parity(text: str) -> Optional[str]:
    t = fold(text)
    if re.search(r"ngay\s*chan", t):
        return "even"
    if re.search(r"ngay\s*le\b", t):      # also the common typo "lẽ" (fold -> "le")
        return "odd"
    return None


_DURATION = re.compile(r"(?:>|qua|tren|hon)\s*(\d{1,3})\s*(?:phut|p\b|')")


def parse_min_duration(text: str) -> Optional[int]:
    m = _DURATION.search(fold(text))
    return int(m.group(1)) if m else None


def parse_s508(text: str) -> Dict[str, Any]:
    ranges = parse_time_ranges(text)
    weekdays = parse_weekdays(text)
    parity = parse_day_parity(text)
    duration = parse_min_duration(text)
    if not (ranges or weekdays or parity or duration is not None):
        return dict(UNKNOWN)
    out: Dict[str, Any] = {"status": "ok"}
    if ranges:
        out["from"], out["to"] = ranges[0]["from"], ranges[0]["to"]      # first range, kept for older readers
        out["ranges"] = ranges
    if weekdays:
        out["weekdays"] = weekdays
    if parity:
        out["day_parity"] = parity
    if duration is not None:
        out["min_duration_min"] = duration
    return out


# ---- distance, weight --------------------------------------------------------------------------------
def parse_distance(text: str) -> float:
    m = _DISTANCE.search(text)
    if not m:
        raise ValueError(text)
    v = _num(m.group(1))
    return v * 1000 if m.group(2).lower() == "km" else v


def parse(supp_code: str, lines: List[str]) -> Dict[str, Any]:
    text = " ".join(lines).strip()
    if not text:
        return dict(UNKNOWN)
    if supp_code == "S.508":
        return parse_s508(text)
    if supp_code in ("S.501", "S.502"):
        try:
            return {"status": "ok", "distance_m": parse_distance(text)}
        except ValueError:
            return dict(UNKNOWN)
    m = _WEIGHT.search(text)
    if m:
        return {"status": "ok", "weight_t": _num(m.group(1))}
    return {"status": "ok", "text": text}   # free text (e.g. S.509 explanation)
