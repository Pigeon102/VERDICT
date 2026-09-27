import importlib

from verdict.pipeline.run import plan
from verdict.pipeline.stages import STAGES, producers


def test_every_stage_module_imports():
    for st in STAGES:
        importlib.import_module(st.module)


def test_inputs_are_produced_earlier_or_external():
    seen = set()
    external_prefixes = ("video.mp4", "checkpoints/", "ontology/", "asp/", "crops/")
    for st in STAGES:
        for i in st.inputs:
            assert i in seen or i.startswith(external_prefixes), f"{st.name}: {i} has no earlier producer"
        seen.update(st.outputs)


def test_stage_configs_exist():
    from verdict.utils.config import pipeline_config
    cfg = pipeline_config()
    for st in STAGES:
        assert st.config in cfg, f"{st.name}: block {st.config!r} missing in configs/pipeline.yaml"


def test_plan_until():
    assert [s.name for s in plan("grouping")] == ["detect_track", "crop_select", "grouping"]
    assert producers()["zones.jsonl"] == "reason"
