"""MLLM client and smoke script against a stub OpenAI-compatible server (no GPU, no vLLM)."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from verdict.mllm.client import chat, schema_fields

ROOT = Path(__file__).resolve().parents[1]
ANSWER = {"regulation_id": "S1", "semantic": {"sign": "P.123a"},
          "termination": {"type": "intersection", "event": "E1"}, "evidence": ["S1", "E1"],
          "condition": {"time": {"from": "06:00", "to": "22:00"}}}


@pytest.fixture()
def server():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            out = {"choices": [{"message": {"content": json.dumps(ANSWER)}}] * body.get("n", 1)}
            data = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}/v1", seen
    httpd.shutdown()


def test_schema_modes():
    assert "response_format" in schema_fields({}, "response_format")
    assert schema_fields({"a": 1}, "guided_json") == {"guided_json": {"a": 1}}
    assert schema_fields({}, "none") == {}
    with pytest.raises(ValueError):
        schema_fields({}, "xml")


def test_chat_sends_schema(server):
    url, seen = server
    out = chat([{"role": "user", "content": "hi"}], url, "m", json_schema={"type": "object"}, n=2)
    assert len(out) == 2 and json.loads(out[0])["semantic"]["sign"] == "P.123a"
    assert seen[0]["response_format"]["json_schema"]["schema"] == {"type": "object"}


def test_smoke_script_synthetic(server, tmp_path):
    url, _ = server
    r = subprocess.run([sys.executable, str(ROOT / "experiments/x3_mllm/smoke.py"), "--model", "stub",
                        "--endpoint", url, "--synthetic", "--results-root", str(tmp_path)],
                       capture_output=True, text=True, cwd=ROOT,
                       env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    assert r.returncode == 0, r.stderr
    m = json.loads((tmp_path / "x3_mllm" / "smoke_stub" / "metrics.json").read_text(encoding="utf-8"))
    assert m["I4"]["n"] == 3 and m["I4"]["json_ok"] == 1.0
    assert (tmp_path / "x3_mllm" / "smoke_stub" / "report.md").exists()
