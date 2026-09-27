"""scripts/ontology_report.py runs and renders every section."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_report_renders(tmp_path):
    out = tmp_path / "report.md"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "ontology_report.py"), "--out", str(out)],
                       capture_output=True, text=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert r.returncode == 0, r.stderr
    text = out.read_text(encoding="utf-8")
    for h in ["## 1. Tóm tắt", "## 4. Danh mục biển chính", "## 5. Ma trận kết thúc zone",
              "## 7. Khả năng kiểm chứng", "## 11. Câu hỏi mở cho Người A"]:
        assert h in text
    assert "| P.130 |" in text and "26.8" in text
