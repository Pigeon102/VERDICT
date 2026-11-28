"""Imports inside src/verdict only go to the same or a lower layer (see src/verdict/README.md)."""
import ast
from pathlib import Path

LAYER = {
    "schemas": 0,
    "utils": 1, "ontology": 1,
    "perception": 2, "geometry": 2, "events": 2,
    "scene": 3, "packet": 3,
    "mllm": 4, "validator": 4, "reasoning": 4,
    "pipeline": 5, "eval": 5, "sv": 5,
}
PKG = Path(__file__).resolve().parents[1] / "src" / "verdict"


def _imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("verdict."):
            yield node.module.split(".")[1]
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name.startswith("verdict."):
                    yield a.name.split(".")[1]


def test_every_subpackage_has_a_layer():
    subs = {p.name for p in PKG.iterdir() if p.is_dir() and (p / "__init__.py").exists()}
    assert subs == set(LAYER)


def test_every_subpackage_has_readme():
    for sub in LAYER:
        assert (PKG / sub / "README.md").exists(), sub


def test_no_upward_imports():
    bad = []
    for sub, lvl in LAYER.items():
        for f in (PKG / sub).glob("*.py"):
            for dep in _imports(f):
                if LAYER.get(dep, -1) > lvl:
                    bad.append(f"{sub}/{f.name} -> {dep}")
    assert not bad, bad
