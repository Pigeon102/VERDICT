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

    def event_types(self, terminating_only: bool = False) -> List[str]:
        """Event types on the timeline: generic events + sign codes used in ends_at.

        terminating_only drops generic events that never end a zone (e.g. minor_access, Điều 26.9).
        """
        ev = self.schema.get("event_types", {})
        generic = [t for t, spec in ev.items()
                   if not (terminating_only and (spec or {}).get("terminates") is False)]
        codes = {t for c in self.main_codes() for t in self.ends_at(c) if t not in ev}
        return generic + sorted(codes)

    def extent_kind(self, code: str) -> str:
        e = self.entries.get(code)
        return e.get("extent", {}).get("kind", "segment") if e else "segment"

    def extent_rule(self, code: str) -> str:
        """Vietnamese description of the sign's extent kind (schema.yaml extent_kinds.<kind>.description)."""
        spec = self.schema.get("extent_kinds", {}).get(self.extent_kind(code)) or {}
        return spec.get("description", "")

    def event_description(self, event_type: str) -> str:
        spec = self.schema.get("event_types", {}).get(event_type)
        if spec is not None:
            return (spec or {}).get("description", "")
        e = self.entries.get(event_type)
        return f"Biển {event_type} \"{e['name']}\"" if e else ""

    def terminates(self, code: str) -> List[str]:
        e = self.entries.get(code)
        return list(e.get("terminates", []) or []) if e else []

    def family(self, code: str):
        e = self.entries.get(code)
        return e.get("family") if e else None

    def params_for_class(self, detector_class: str) -> Dict[str, Any]:
        for e in self.entries.values():
            p = (e.get("params_by_class") or {}).get(detector_class)
            if p is not None:
                return dict(p)
        return {}

    def unverified(self) -> List[str]:
        return sorted(c for c, e in self.entries.items() if not e.get("verified"))

    def review_notes(self) -> Dict[str, List[str]]:
        return {c: list(e["review_notes"]) for c, e in sorted(self.entries.items()) if e.get("review_notes")}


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
        ext = entry["extent"] or {}
        kinds = schema.get("extent_kinds", {})
        ek = ext.get("kind", "segment")
        if kinds and ek not in kinds:
            raise OntologyError(f"{path.name}: unknown extent.kind {ek!r} (one of {sorted(kinds)})")
        ends = ext.get("ends_at") or []
        if kinds and (kinds[ek] or {}).get("ends_at_required") and not ends:
            raise OntologyError(f"{path.name}: extent.kind {ek} needs extent.ends_at")
        if ek in ("road_entry", "marker") and ends:
            raise OntologyError(f"{path.name}: extent.kind {ek} takes no ends_at (Điều 26.3), got {ends}")
        levels = schema.get("observability_levels")
        for k, v in (entry.get("observability") or {}).items():
            if levels and v not in levels:
                raise OntologyError(f"{path.name}: observability.{k}={v!r} not in {levels}")
        vt = schema.get("vehicle_types")
        bad = [v for v in entry.get("reserved_for") or [] if vt and v not in vt]
        if bad:
            raise OntologyError(f"{path.name}: reserved_for values {bad} not in vehicle_types {vt}")
        classes = set(entry.get("detector_classes") or [])
        extra = set(entry.get("params_by_class") or {}) - classes
        if extra:
            raise OntologyError(f"{path.name}: params_by_class for classes not in detector_classes: {sorted(extra)}")
    else:
        if entry["modifies"] not in schema["supplement_fields"]:
            raise OntologyError(f"{path.name}: unknown supplement field {entry['modifies']!r}")
        if entry["value"].get("type") not in schema["value_types"]:
            raise OntologyError(f"{path.name}: unknown value type {entry['value'].get('type')!r}")
        if entry["read_by"] not in schema["read_by"]:
            raise OntologyError(f"{path.name}: unknown read_by {entry['read_by']!r}")
    if path.stem != entry["code"]:
        raise OntologyError(f"{path.name}: file name must equal code {entry['code']!r}")
    src = entry.get("source")
    if isinstance(src, dict) and not (src.get("clauses") and src.get("pages")):
        raise OntologyError(f"{path.name}: source needs clauses and pages")
    if entry.get("verified") and not isinstance(src, dict):
        raise OntologyError(f"{path.name}: verified: true needs a structured source (doc, clauses, pages, quote)")


def load_ontology(root: PathLike) -> Ontology:
    root = Path(root)
    schema = yaml.safe_load((root / "schema.yaml").read_text(encoding="utf-8"))
    onto = Ontology(schema=schema)
    for path in sorted((root / "entries").glob("*.yaml")):
        entry = yaml.safe_load(path.read_text(encoding="utf-8"))
        _check_entry(entry, schema, path)
        onto.entries[entry["code"]] = entry
    # cross-references must point to known codes
    events = schema.get("event_types", {})
    for code in onto.main_codes():
        for s in onto.supplements_allowed(code):
            if s not in onto.entries:
                raise OntologyError(f"{code}: supplements_allowed refers to unknown {s!r}")
        for t in onto.ends_at(code):
            if t not in events and t not in onto.entries:
                raise OntologyError(f"{code}: ends_at refers to unknown event or sign {t!r}")
            if (events.get(t) or {}).get("terminates") is False:
                raise OntologyError(f"{code}: {t!r} never ends a zone (schema event_types)")
    # an end sign and the signs it ends must agree in both directions
    for dp in onto.main_codes():
        for target in onto.terminates(dp):
            if target in onto.entries and dp not in onto.ends_at(target):
                raise OntologyError(f"{dp} terminates {target}, but {target}.extent.ends_at lacks {dp}")
    for code in onto.main_codes():
        for t in onto.ends_at(code):
            if t in onto.entries and onto.terminates(t) and code not in onto.terminates(t):
                raise OntologyError(f"{code}.ends_at has {t}, but {t}.terminates does not list {code}")
    return onto
