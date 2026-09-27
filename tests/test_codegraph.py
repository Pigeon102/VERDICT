"""docs/codegraph.* must match the code. If this fails, run: make codegraph"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_codegraph_up_to_date():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_codegraph.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr + "\n-> run `make codegraph` and commit docs/codegraph.*"
