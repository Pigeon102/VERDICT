"""The ontology graphs in docs/assets/ontology_graph are generated from the ontology and must match it."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ontology_graph  # noqa: E402


def test_committed_graphs_match_ontology():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "ontology_graph.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_compress_ranges():
    assert ontology_graph.compress(["P.124a", "P.124b", "P.124c"]) == "P.124a-c"
    assert ontology_graph.compress(["P.131a", "P.131b"]) == "P.131a, P.131b"
    assert ontology_graph.compress(["P.101", "P.102", "P.103a"]) == "P.101, P.102, P.103a"
