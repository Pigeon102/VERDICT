"""Load and check the QCVN 41:2024 ontology (ontology/schema.yaml + entries/*.yaml)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Union

import yaml

PathLike = Union[str, Path]


class OntologyError(ValueError):
    """An entry does not follow ontology/schema.yaml."""


@dataclass
class Ontology:
    schema: Dict[str, Any]
    entries: Dict[str, Dict[str, Any]] = field(default_factory=dict)   # code -> entry

    # --- lookups used by the rest of the pipeline -------------------------------
    def main_codes(self) -> List[str]:
        return sorted(c for c, e in self.entries.items() if e["kind"] == "main")

    def supplement_codes(self) -> List[str]:
        return sorted(c for c, e in self.entries.items() if e["kind"] == "supplement")

    def ends_at(self, code: str) -> List[str]:
        e = self.entries.get(code)
        return list(e.get("extent", {}).get("ends_at", [])) if e else []

    def supplements_allowed(self, code: str) -> List[str]:
        e = self.entries.get(code)
        return list(e.get("supplements_allowed", [])) if e else []

    def class_map(self) -> Dict[str, str]:
        """Detector class name -> QCVN code."""
        out: Dict[str, str] = {}
        for code, e in self.entries.items():
            for cls in e.get("detector_classes", []) or []:
                out[cls] = code
        return out

    def event_types(self) -> List[str]:
        """Every type a zone may end at: generic events + sign codes used in ends_at."""
        generic = list(self.schema.get("event_types", {}).keys())
        codes = {t for c in self.main_codes() for t in self.ends_at(c) if t not in generic}
        return generic + sorted(codes)

    def unverified(self) -> List[str]:
        return sorted(c for c, e in self.entries.items() if not e.get("verified"))


def _check_entry(entry: Dict[str, Any], schema: Dict[str, Any], path: Path) -> None:
    kind = entry.get("kind")
    if kind not in schema["required"]:
        raise OntologyError(f"{path.name}: unknown kind {kind!r}")
    missing = [k for k in schema["required"][kind] if k not in entry]
    if missing:
        raise OntologyError(f"{path.name}: missing fields {missing}")
    if entry["group"] not in schema["groups"]:
        raise OntologyError(f"{path.name}: unknown group {entry['group']!r}")
    if kind == "main":
        if entry["norm"].get("deontic") not in schema["deontic"]:
            raise OntologyError(f"{path.name}: unknown deontic {entry['norm'].get('deontic')!r}")
    else:
        if entry["modifies"] not in schema["supplement_fields"]:
            raise OntologyError(f"{path.name}: unknown supplement field {entry['modifies']!r}")
        if entry["value"].get("type") not in schema["value_types"]:
            raise OntologyError(f"{path.name}: unknown value type {entry['value'].get('type')!r}")
        if entry["read_by"] not in schema["read_by"]:
            raise OntologyError(f"{path.name}: unknown read_by {entry['read_by']!r}")
    if path.stem != entry["code"]:
        raise OntologyError(f"{path.name}: file name must equal code {entry['code']!r}")


def load_ontology(root: PathLike) -> Ontology:
    root = Path(root)
    schema = yaml.safe_load((root / "schema.yaml").read_text(encoding="utf-8"))
    onto = Ontology(schema=schema)
    for path in sorted((root / "entries").glob("*.yaml")):
        entry = yaml.safe_load(path.read_text(encoding="utf-8"))
        _check_entry(entry, schema, path)
        onto.entries[entry["code"]] = entry
    # cross-references must point to known codes
    for code in onto.main_codes():
        for s in onto.supplements_allowed(code):
            if s not in onto.entries:
                raise OntologyError(f"{code}: supplements_allowed refers to unknown {s!r}")
    return onto
