from verdict.schemas.io import EgoState, Event
from verdict.utils.cache import is_cached, mark_done, stage_key
from verdict.utils.config import deep_merge, pipeline_config, project_paths
from verdict.utils.jsonl import read_ego_csv, read_jsonl, write_ego_csv, write_jsonl


def test_deep_merge():
    assert deep_merge({"a": {"x": 1, "y": 2}, "b": 1}, {"a": {"y": 3}}) == {"a": {"x": 1, "y": 3}, "b": 1}


def test_pipeline_config_override(repo_root):
    base = pipeline_config()
    assert base["packet"]["variant"] == "I4"
    for exp in (repo_root / "configs" / "experiments").glob("*.yaml"):
        assert isinstance(pipeline_config(exp), dict)


def test_project_paths_env(monkeypatch, tmp_path):
    monkeypatch.setenv("VERDICT_ROOT", str(tmp_path))
    p = project_paths()
    assert p["root"] == tmp_path and p["data"].parent == tmp_path


def test_cache_key_changes_with_config(tmp_path):
    f = tmp_path / "in.txt"
    f.write_text("x")
    k1 = stage_key("ocr", "0.1", {"a": 1}, [f])
    assert k1 == stage_key("ocr", "0.1", {"a": 1}, [f])
    assert k1 != stage_key("ocr", "0.1", {"a": 2}, [f])
    assert k1 != stage_key("ocr", "0.2", {"a": 1}, [f])
    out = tmp_path / "out"
    assert not is_cached(out, k1)
    mark_done(out, k1)
    assert is_cached(out, k1)
    mark_done(out, "other")
    assert not is_cached(out, k1)


def test_jsonl_and_csv_roundtrip(tmp_path):
    evs = [Event("E1", "intersection", 1, 2.5, 0.9, "x")]
    write_jsonl(tmp_path / "e.jsonl", evs)
    assert read_jsonl(tmp_path / "e.jsonl", Event) == evs
    write_ego_csv(tmp_path / "ego.csv", [EgoState(0, 0.0, 0.0), EgoState(1, 1.25, 0.5)])
    assert read_ego_csv(tmp_path / "ego.csv")[1] == EgoState(1, 1.25, 0.5)


def test_start_run_writes_config_and_commit(tmp_path):
    from verdict.utils.rundir import start_run
    run = start_run("x9_demo", {"a": 1}, run_name="r1", results_root=tmp_path)
    assert run == tmp_path / "x9_demo" / "r1"
    assert (run / "config.yaml").read_text(encoding="utf-8").strip() == "a: 1"
    assert (run / "commit.txt").read_text(encoding="utf-8").strip()


def test_verdict_root_keeps_ontology_in_repo(monkeypatch, tmp_path, repo_root):
    monkeypatch.setenv("VERDICT_ROOT", str(tmp_path))
    p = project_paths()
    assert p["ontology"] == repo_root / "ontology" and p["asp"] == repo_root / "asp"
    assert p["checkpoints"] == tmp_path / "checkpoints"
