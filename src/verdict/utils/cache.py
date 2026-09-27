"""Per-stage cache keys.

A stage's output is reused when the key is unchanged:
    key = hash(stage name + stage version + config + input fingerprints)
Changing the MLLM prompt (config) therefore re-runs only the MLLM stage and
what comes after it, never the detector.

Input fingerprints use path + size + mtime instead of hashing file content,
so large videos do not have to be read to compute the key.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Iterable, Union

PathLike = Union[str, Path]


def fingerprint(path: PathLike) -> str:
    p = Path(path)
    if not p.exists():
        return f"{p}:missing"
    st = p.stat()
    return f"{p.resolve()}:{st.st_size}:{int(st.st_mtime)}"


def stage_key(stage: str, version: str, config: Dict[str, Any], inputs: Iterable[PathLike]) -> str:
    payload = {
        "stage": stage,
        "version": version,
        "config": config,
        "inputs": sorted(fingerprint(p) for p in inputs),
    }
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def is_cached(out_dir: PathLike, key: str) -> bool:
    marker = Path(out_dir) / f".done-{key}"
    return marker.exists()


def mark_done(out_dir: PathLike, key: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob(".done-*"):
        old.unlink()
    (out / f".done-{key}").touch()
