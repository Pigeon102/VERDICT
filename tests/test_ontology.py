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


def _edit(root, code, fn):
    p = root / "entries" / f"{code}.yaml"
    e = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(e)
    p.write_text(yaml.safe_dump(e, allow_unicode=True), encoding="utf-8")


@pytest.mark.parametrize("code,fn,msg", [
    ("P.102", lambda e: e["extent"].update(ends_at=["intersection"]), "takes no ends_at"),        # Điều 26.3
    ("P.130", lambda e: e["extent"].update(kind="forever"), "unknown extent.kind"),
    ("P.130", lambda e: e["extent"].update(ends_at=["minor_access"]), "never ends a zone"),        # Điều 26.9
    ("P.130", lambda e: e["extent"].update(ends_at=["DP.999"]), "unknown event or sign"),
    ("P.127", lambda e: e["extent"].update(ends_at=["intersection", "DP.135"]), "lacks DP.134"),   # DP.134 terminates P.127
    ("P.127", lambda e: e["params_by_class"].update({"Speed limit 5": {"speed_kmh": 5}}), "not in detector_classes"),
    ("P.130", lambda e: e.update(verified=True, source="TODO"), "structured source"),
])
def test_rejects_inconsistent_entries(repo_root, tmp_path, code, fn, msg):
    root = _copy(repo_root, tmp_path)
    _edit(root, code, fn)
    with pytest.raises(OntologyError, match=msg):
        load_ontology(root)


def test_every_detector_class_is_mapped_or_explained(onto, repo_root):
    """Doc thiết kế, bước 5: lớp detector nào cũng có ánh xạ (hoặc lý do trong ontology/unmapped.yaml)."""
    from verdict.utils.config import load_yaml
    names = set(load_yaml(repo_root / "traffic-sign-dath-backup" / "configs" / "vn_bbox_data.yaml")["names"].values())
    u = load_yaml(repo_root / "ontology" / "unmapped.yaml")
    explained = set(u["needs_code"]) | set(u["out_of_scope_m1"]) | set(u["not_a_sign"])
    mapped = set(onto.class_map())
    assert not (names - mapped - explained), sorted(names - mapped - explained)
    assert not (explained & mapped), sorted(explained & mapped)


def test_extent_semantics_follow_article_26(onto):
    assert onto.extent_kind("P.102") == "road_entry" and onto.ends_at("P.102") == []     # 26.3
    assert onto.extent_kind("P.123a") == "at_junction"                                   # 26.6
    assert set(onto.ends_at("P.125")) >= {"intersection", "DP.133", "DP.135"}            # 26.8, B.25
    assert "P.127" in onto.terminates("DP.134") and "P.125" in onto.terminates("DP.133")
    assert onto.params_for_class("Speed limit 50hm/h") == {"speed_kmh": 50}
    assert "minor_access" not in onto.event_types(terminating_only=True)
