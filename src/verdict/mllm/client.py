"""Call an OpenAI-compatible MLLM server (vLLM) with optional guided JSON.

Start the server on the GPU box, e.g.
    vllm serve <model> --port 8000 --max-model-len 8192
Images are sent inline as base64 data URLs. stdlib only (urllib), so the
client runs anywhere; the unit tests never call it.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


def _image_part(path: str) -> Dict[str, Any]:
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}


def to_openai(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for m in messages:
        images = m.get("images") or []
        if not images:
            out.append({"role": m["role"], "content": m["content"]})
            continue
        parts = [_image_part(p) for p in images] + [{"type": "text", "text": m["content"]}]
        out.append({"role": m["role"], "content": parts})
    return out


def schema_fields(json_schema: Dict[str, Any], mode: str) -> Dict[str, Any]:
    """Request fields that constrain decoding to `json_schema`.

    response_format  OpenAI-standard structured output (vLLM >= 0.6, recommended)
    guided_json      older vLLM extension
    none             no constraint (the prompt still asks for JSON)
    """
    if mode == "response_format":
        return {"response_format": {"type": "json_schema",
                                    "json_schema": {"name": "RegulatoryIR", "schema": json_schema}}}
    if mode == "guided_json":
        return {"guided_json": json_schema}
    if mode == "none":
        return {}
    raise ValueError(f"unknown schema_mode {mode!r}")


def chat(messages: List[Dict[str, Any]], endpoint: str, model: str, temperature: float = 0.0,
         json_schema: Optional[Dict[str, Any]] = None, n: int = 1, timeout: float = 300.0,
         schema_mode: str = "response_format", max_tokens: int = 1024) -> List[str]:
    body: Dict[str, Any] = {"model": model, "messages": to_openai(messages), "temperature": temperature,
                            "n": n, "max_tokens": max_tokens}
    if json_schema is not None:
        body.update(schema_fields(json_schema, schema_mode))
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        resp = json.loads(r.read().decode("utf-8"))
    return [c["message"]["content"] for c in resp["choices"]]
