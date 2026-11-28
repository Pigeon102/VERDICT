"""Compile the ontology into the 4 build artefacts used by the pipeline.

    ontology/build/class_map.csv                detector class -> QCVN code
    ontology/build/output_schema.json           Regulatory IR JSON schema (MLLM guided decoding)
    ontology/build/evidence_packet.schema.json  evidence packet JSON schema
    ontology/build/facts.lp                     ASP facts: ends_at/2, extent_kind/2, terminates/2, family/2,
                                                supp_allowed/2, modifies/2, code_group/2, norm_action/2,
                                                action_includes/2

Usage:
    python -m verdict.ontology.compiler --ontology ontology --out ontology/build
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, Union

from verdict.ontology.loader import Ontology, load_ontology

PathLike = Union[str, Path]


def _q(s: str) -> str:
    return '"' + s.replace('"', '\\"') + '"'


def asp_facts(onto: Ontology) -> str:
    lines = [f"% Generated from ontology (version {onto.schema.get('version')}). Do not edit."]
    for code, e in sorted(onto.entries.items()):
        lines.append(f"code_group({_q(code)},{e['group']}).")
        if e["kind"] == "main":
            lines.append(f"extent_kind({_q(code)},{onto.extent_kind(code)}).")
            act = (e.get("norm") or {}).get("action")
            if act:
                lines.append(f"norm_action({_q(code)},{_q(act)}).")
            for t in onto.ends_at(code):
                lines.append(f"ends_at({_q(code)},{_q(t)}).")
            for t in onto.terminates(code):
                lines.append(f"terminates({_q(code)},{_q(t)}).")
            if onto.family(code):
                lines.append(f"family({_q(code)},{_q(onto.family(code))}).")
            for s in onto.supplements_allowed(code):
                lines.append(f"supp_allowed({_q(code)},{_q(s)}).")
        else:
            lines.append(f"modifies({_q(code)},{e['modifies']}).")
    for outer, inner in sorted((onto.schema.get("action_includes") or {}).items()):
        for a in inner:
            lines.append(f"action_includes({_q(outer)},{_q(a)}).")
    return "\n".join(lines) + "\n"


def output_schema(onto: Ontology) -> Dict[str, Any]:
    """JSON schema of the Regulatory IR, enums filled from the ontology."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "RegulatoryIR",
        "type": "object",
        "required": ["regulation_id", "semantic", "termination", "evidence"],
        "properties": {
            "regulation_id": {"type": "string"},
            "semantic": {
                "type": "object",
                "required": ["sign"],
                "properties": {"sign": {"enum": onto.main_codes() + ["unknown"]}, "type": {"type": "string"},
                               "param": {"type": "object", "description": "sign parameters, e.g. {\"speed_kmh\": 50}"}},
            },
            "scope": {
                "type": "object",
                "properties": {
                    "lane": {"type": "array", "items": {"type": "string"}},
                    "vehicle": {"type": "array", "items": {"type": "string"}},
                },
            },
            "condition": {"type": "object"},
            "start": {"type": "object", "properties": {"event": {"type": "string"}, "offset_m": {"type": "number"}}},
            "extent": {"type": "object", "properties": {"length_m": {"type": "number", "minimum": 0}}},
            "termination": {
                "type": "object",
                "required": ["type", "event"],
                "properties": {
                    "type": {"enum": onto.event_types(terminating_only=True) + ["open", "unknown", "length"]},
                    "event": {"type": "string",
                              "description": "event id from the packet timeline, 'open', 'unknown', or 'length' "
                                             "(ends after extent.length_m, from S.501)"},
                },
            },
            "evidence": {"type": "array", "items": {"type": "string"}},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        },
    }


def packet_schema(onto: Ontology) -> Dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "EvidencePacket",
        "type": "object",
        "required": ["candidate_id", "variant"],
        "properties": {
            "candidate_id": {"type": "string"},
            "variant": {"enum": ["I0", "I1", "I2", "I3", "I4", "I4-oracle"]},
            "frames": {"type": "array", "items": {"type": "string"}},
            "sign_group": {"type": ["object", "null"]},
            "s_sign": {"type": ["number", "null"]},
            "timeline": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "type"],
                    "properties": {
                        "id": {"type": "string"},
                        "type": {"enum": onto.event_types()},
                        "s": {"type": ["number", "null"]},
                        "conf": {"type": "number"},
                        "crop": {"type": ["string", "null"]},
                    },
                },
            },
            "ontology": {"type": "object"},
            "constrained_output": {"type": "boolean"},
        },
    }


def build(ontology_dir: PathLike, out_dir: PathLike) -> Dict[str, Path]:
    onto = load_ontology(ontology_dir)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {
        "class_map": out / "class_map.csv",
        "output_schema": out / "output_schema.json",
        "packet_schema": out / "evidence_packet.schema.json",
        "facts": out / "facts.lp",
    }
    with paths["class_map"].open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["detector_class", "qcvn_code"])
        for cls, code in sorted(onto.class_map().items()):
            w.writerow([cls, code])
    paths["output_schema"].write_text(json.dumps(output_schema(onto), ensure_ascii=False, indent=2), encoding="utf-8")
    paths["packet_schema"].write_text(json.dumps(packet_schema(onto), ensure_ascii=False, indent=2), encoding="utf-8")
    paths["facts"].write_text(asp_facts(onto), encoding="utf-8")
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ontology", default="ontology")
    ap.add_argument("--out", default="ontology/build")
    args = ap.parse_args()
    paths = build(args.ontology, args.out)
    onto = load_ontology(args.ontology)
    for name, p in paths.items():
        print(f"{name:14s} -> {p}")
    if onto.unverified():
        print(f"WARNING: {len(onto.unverified())} entries not verified against QCVN 41:2024: {onto.unverified()}")


if __name__ == "__main__":
    main()
