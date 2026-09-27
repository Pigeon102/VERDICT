"""Parse OCR text of a supplementary sign into a typed value.

Each supplement type has a small grammar (see the `value.grammar` field of the
ontology entry). Anything that does not match returns {"status": "unknown"}
instead of a guess, so the MLLM and ASP see the uncertainty.

    parse("S.508", ["6h-22h"])   -> {"status": "ok", "from": "06:00", "to": "22:00"}
    parse("S.502", ["150 m"])    -> {"status": "ok", "distance_m": 150.0}
    parse("S.501", ["1,5 km"])   -> {"status": "ok", "distance_m": 1500.0}
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

_TIME = r"(\d{1,2})\s*(?:h|giờ|:)\s*(\d{2})?"
_TIME_RANGE = re.compile(_TIME + r"\s*(?:-|–|đến|den)\s*" + _TIME, re.IGNORECASE)
_DISTANCE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(km|m)\b", re.IGNORECASE)
_WEIGHT = re.compile(r"(\d+(?:[.,]\d+)?)\s*t\b", re.IGNORECASE)

UNKNOWN: Dict[str, Any] = {"status": "unknown"}


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _hhmm(h: str, m: str) -> str:
    return f"{int(h):02d}:{int(m or 0):02d}"


def parse_time_ranges(text: str) -> List[Dict[str, str]]:
    out = []
    for h1, m1, h2, m2 in _TIME_RANGE.findall(text):
        if int(h1) <= 24 and int(h2) <= 24:
            out.append({"from": _hhmm(h1, m1), "to": _hhmm(h2, m2)})
    return out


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
        ranges = parse_time_ranges(text)
        if not ranges:
            return dict(UNKNOWN)
        out: Dict[str, Any] = {"status": "ok", **ranges[0]}
        if len(ranges) > 1:
            out["ranges"] = ranges
        return out
    if supp_code in ("S.501", "S.502"):
        try:
            return {"status": "ok", "distance_m": parse_distance(text)}
        except ValueError:
            return dict(UNKNOWN)
    m = _WEIGHT.search(text)
    if m:
        return {"status": "ok", "weight_t": _num(m.group(1))}
    return {"status": "ok", "text": text}   # free text (e.g. S.509 explanation)
