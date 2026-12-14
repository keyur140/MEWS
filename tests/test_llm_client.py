# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
import sys
"""The Ollama client against a small local stand-in server that speaks the same HTTP API (no model needed)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from mews.llm import OllamaClient, check_pinned

DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"


class _Handler(BaseHTTPRequestHandler):
    posts = []

    def log_message(self, *a):  # keep test output quiet
        pass

    def _send(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send({"models": [{"name": "qwen2.5:7b", "model": "qwen2.5:7b", "digest": DIGEST}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Handler.posts.append(body)
        self._send({"message": {"role": "assistant", "content": json.dumps({"ranking": ["P02", "P01"]})},
                    "prompt_eval_count": 12, "eval_count": 7, "total_duration": 1000})


def test_client_digest_options_cache_and_log(tmp_path):
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        url = f"http://127.0.0.1:{srv.server_port}"
        log = tmp_path / "llm_calls.jsonl"
        c = OllamaClient("QWEN", "qwen2.5:7b", base_url=url, seed=7, cache_dir=tmp_path / "cache", log_path=log)
        assert c.connect() == "sha256:" + DIGEST
        msgs = [{"role": "user", "content": "rank P01 and P02"}]
        r1 = c.chat(msgs, purpose="rank")
        r2 = c.chat(msgs, purpose="rank")
        assert json.loads(r1["content"])["ranking"] == ["P02", "P01"]
        assert r2["cached"] and len(_Handler.posts) == 1  # the second identical question came from the cache
        sent = _Handler.posts[0]
        assert sent["options"]["temperature"] == 0 and sent["options"]["seed"] == 7 and sent["format"] == "json"
        assert sent["stream"] is False
        recs = [json.loads(x) for x in log.read_text().splitlines()]
        assert len(recs) == 2 and recs[0]["digest"] == "sha256:" + DIGEST and recs[0]["prompt_sha256"] == recs[1]["prompt_sha256"]
        r3 = c.chat(msgs, purpose="verify_reask", read_cache=False)  # verification asks again without the cache
        assert not r3["cached"] and len(_Handler.posts) == 2 and r3["response_sha256"] == r1["response_sha256"]
        status = {"QWEN": {"model": "qwen2.5:7b", "available": True, "digest": "sha256:" + DIGEST}}
        assert check_pinned(status, {"QWEN": "sha256:" + DIGEST}) == []
        assert check_pinned(status, {"QWEN": "sha256:other"})  # a different model file blocks a confirmatory run
    finally:
        srv.shutdown()
