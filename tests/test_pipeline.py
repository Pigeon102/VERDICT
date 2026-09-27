import importlib

from verdict.pipeline.run import plan
from verdict.pipeline.stages import STAGES, producers


def test_every_stage_module_imports():
    for st in STAGES:
        importlib.import_module(st.module)


def test_inputs_are_produced_earlier_or_external():
    seen = set()
    external_prefixes = ("clip/", "checkpoints/", "ontology/", "asp/")
    for st in STAGES:
        for i in st.inputs:
            assert i in seen or i.startswith(external_prefixes), f"{st.name}: {i} has no earlier producer"
        seen.update(st.outputs)


def test_stage_configs_exist():
    from verdict.utils.config import pipeline_config
    cfg = pipeline_config()
    for st in STAGES:
        assert st.config in cfg, f"{st.name}: block {st.config!r} missing in configs/pipeline.yaml"


def test_plan_until_presets_and_optional():
    assert [s.name for s in plan("grouping")] == ["detect_track", "supp_candidates", "crop_select", "grouping"]
    assert "ocr" not in [s.name for s in plan()] and "prelabel" not in [s.name for s in plan()]
    assert [s.name for s in plan(preset="prelabel")][-1] == "prelabel"
    assert "ocr" in [s.name for s in plan(preset="packets", with_=["ocr"])]
    assert [s.name for s in plan(only=["reason"])] == ["reason"]
    assert producers()["zones.jsonl"] == "reason"


def test_every_stage_has_an_executor():
    from verdict.pipeline.execute import EXECUTORS
    assert set(EXECUTORS) == {s.name for s in STAGES}
