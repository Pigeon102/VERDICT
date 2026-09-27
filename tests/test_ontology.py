import csv
import json
import shutil

import pytest
import yaml

from verdict.ontology.compiler import build
from verdict.ontology.loader import OntologyError, load_ontology
from verdict.ontology.query import subgraph


def test_entries_load(onto):
    assert "P.123a" in onto.main_codes()
    assert "S.508" in onto.supplement_codes()
    assert "intersection" in onto.ends_at("P.123a")
    assert "DP.135" in onto.event_types()


def test_build_artefacts(repo_root, tmp_path):
    paths = build(repo_root / "ontology", tmp_path)
    facts = paths["facts"].read_text(encoding="utf-8")
    assert 'ends_at("P.123a","intersection").' in facts
    assert 'supp_allowed("P.123a","S.508").' in facts
    assert 'modifies("S.508",time_window).' in facts
    schema = json.loads(paths["output_schema"].read_text(encoding="utf-8"))
    assert "P.123a" in schema["properties"]["semantic"]["properties"]["sign"]["enum"]
    assert schema["properties"]["termination"]["required"] == ["type", "event"]
    rows = list(csv.DictReader(paths["class_map"].open(encoding="utf-8")))
    assert all(r["qcvn_code"] for r in rows)


def test_subgraph_only_requested_codes(onto):
    sg = subgraph(onto, ["P.123a", "S.508", "NOPE"])
    assert list(sg) == ["P.123a"]
    assert "S.508" in sg["P.123a"]["supplements_allowed"]


def _copy(repo_root, tmp_path):
    dst = tmp_path / "ontology"
    shutil.copytree(repo_root / "ontology", dst, ignore=shutil.ignore_patterns("build"))
    return dst


def test_rejects_bad_deontic(repo_root, tmp_path):
    root = _copy(repo_root, tmp_path)
    p = root / "entries" / "P.123a.yaml"
    e = yaml.safe_load(p.read_text(encoding="utf-8"))
    e["norm"]["deontic"] = "maybe"
    p.write_text(yaml.safe_dump(e, allow_unicode=True), encoding="utf-8")
    with pytest.raises(OntologyError):
        load_ontology(root)


def test_rejects_unknown_supplement_reference(repo_root, tmp_path):
    root = _copy(repo_root, tmp_path)
    p = root / "entries" / "P.123a.yaml"
    e = yaml.safe_load(p.read_text(encoding="utf-8"))
    e["supplements_allowed"].append("S.999")
    p.write_text(yaml.safe_dump(e, allow_unicode=True), encoding="utf-8")
    with pytest.raises(OntologyError):
        load_ontology(root)
