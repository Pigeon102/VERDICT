"""Read/write JSON Lines and the small CSV used for ego_s."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Type, TypeVar, Union

from verdict.schemas.io import EgoState, from_dict, to_dict

T = TypeVar("T")
PathLike = Union[str, Path]


def write_jsonl(path: PathLike, records: Iterable[Any]) -> int:
    """Write dataclasses or dicts, one JSON object per line. Returns the count."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            obj = r if isinstance(r, dict) else to_dict(r)
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            n += 1
    return n


def iter_jsonl(path: PathLike) -> Iterator[Dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def read_jsonl(path: PathLike, cls: Type[T] = None) -> List[Any]:  # type: ignore[assignment]
    """Read all records; convert to `cls` (a dataclass) when given."""
    rows = list(iter_jsonl(path))
    return [from_dict(cls, r) for r in rows] if cls is not None else rows


def write_ego_csv(path: PathLike, states: Iterable[EgoState]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame", "s", "sigma"])
        for st in states:
            w.writerow([st.frame, f"{st.s:.3f}", f"{st.sigma:.3f}"])


def read_ego_csv(path: PathLike) -> List[EgoState]:
    with Path(path).open(encoding="utf-8") as f:
        return [EgoState(int(r["frame"]), float(r["s"]), float(r["sigma"])) for r in csv.DictReader(f)]
