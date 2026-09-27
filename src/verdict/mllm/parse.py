"""MLLM text -> RegulatoryIR. Tolerates code fences and text around the JSON."""
from __future__ import annotations

import json
import re

from verdict.schemas.ir import IRFormatError, RegulatoryIR

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text: str) -> dict:
    m = _FENCE.search(text)
    if m:
        text = m.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise IRFormatError("no JSON object in MLLM output")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise IRFormatError(f"invalid JSON: {e}") from e


def parse_ir(text: str) -> RegulatoryIR:
    return RegulatoryIR.from_dict(extract_json(text))
