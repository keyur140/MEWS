# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Local language models through Ollama (https://ollama.com): free, open source, run on your own computer.

Rules enforced here:
- temperature 0, top_k 1 and a fixed seed, so the same prompt and the same model file give the same answer;
- the model file is identified by its SHA-256 digest, saved in every run and pinned for confirmatory runs;
- every prompt and answer is saved in logs/llm_calls.jsonl together with their SHA-256 hashes;
- answers are cached by (model digest, prompt, options), so re-running a run never asks twice;
- nothing leaves your computer: the only address used is the local Ollama server (no proxy, no cloud).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time
from pathlib import Path

import requests

from . import audit
from .config import ROOT


class LLMUnavailable(RuntimeError):
    pass


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class OllamaClient:
    def __init__(self, label: str, model: str, *, base_url: str, seed: int, temperature: float = 0.0,
                 num_ctx: int = 8192, timeout: int = 900, cache_dir: Path | None = None, log_path: Path | None = None):
        import requests
        self.label, self.model, self.base_url = label, model, base_url.rstrip("/")
        self.options = {"temperature": float(temperature), "seed": int(seed), "num_ctx": int(num_ctx),
                        "top_k": 1, "top_p": 1.0}
        self.timeout, self.cache_dir, self.log_path = timeout, cache_dir, log_path
        self.session = requests.Session()
        self.session.trust_env = False  # a local server: never route through a proxy
        self.digest: str | None = None
        self.calls = 0
        self.cached_calls = 0

    def connect(self) -> str:
        """Return the digest of the model file. Raise LLMUnavailable if the server or the model is missing."""
        try:
            r = self.session.get(f"{self.base_url}/api/tags", timeout=10)
            r.raise_for_status()
            models = r.json().get("models", [])
        except Exception as exc:  # noqa: BLE001
            raise LLMUnavailable(f"no Ollama server at {self.base_url} ({type(exc).__name__})") from exc
        for m in models:
            if self.model in (m.get("name"), m.get("model")):
                d = m.get("digest") or ""
                self.digest = d if d.startswith("sha256:") else f"sha256:{d}"
                return self.digest
        raise LLMUnavailable(f"model {self.model} is not installed (run: ollama pull {self.model})")

    def _post(self, payload: dict) -> dict:
        # v0.2.2: a server error or dropped connection (for example the model runner being restarted after
        # running out of memory) is retried up to 3 times. The answer does not change, because temperature 0,
        # top_k 1 and a fixed seed make it deterministic. Every retry is written to the audit log.
        last = None
        for attempt in range(1, 4):
            try:
                r = self.session.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout)
                if r.status_code >= 500 and attempt < 3:
                    raise requests.HTTPError(f"{r.status_code} server error", response=r)
                r.raise_for_status()
                return r.json()
            except (requests.ConnectionError, requests.HTTPError) as exc:
                last = exc
                code = getattr(getattr(exc, "response", None), "status_code", None)
                if (code is not None and code < 500) or attempt == 3:
                    break

                audit.record("llm_retry", self.label, f"attempt {attempt} failed ({type(exc).__name__}: {exc}); retrying")
                time.sleep(10 * attempt)
            except Exception as exc:  # noqa: BLE001
                last = exc
                break
        raise LLMUnavailable(f"{self.label}: call failed ({type(last).__name__}: {last})") from last

    def chat(self, messages: list[dict], *, purpose: str, json_mode: bool = True, read_cache: bool = True,
             meta: dict | None = None) -> dict:
        payload = {"model": self.model, "messages": messages, "stream": False, "options": self.options}
        if json_mode:
            payload["format"] = "json"
        prompt_sha = sha256_text(json.dumps(messages, sort_keys=True, ensure_ascii=False))
        key = sha256_text(json.dumps({"digest": self.digest, "messages": messages, "options": self.options,
                                      "format": payload.get("format")}, sort_keys=True, ensure_ascii=False))
        cpath = self.cache_dir / f"{key}.json" if self.cache_dir else None
        t0 = time.time()
        hit = None
        if cpath is not None and read_cache and cpath.exists():
            hit = json.loads(cpath.read_text(encoding="utf-8"))
        if hit is not None:
            content, stats = hit["content"], hit.get("stats", {})
            self.cached_calls += 1
        else:
            js = self._post(payload)
            content = js.get("message", {}).get("content", "")
            stats = {k: js.get(k) for k in ("prompt_eval_count", "eval_count", "total_duration", "load_duration")}
            self.calls += 1
            if cpath is not None and read_cache:
                cpath.parent.mkdir(parents=True, exist_ok=True)
                cpath.write_text(json.dumps({"content": content, "stats": stats, "digest": self.digest,
                                             "model": self.model}, ensure_ascii=False), encoding="utf-8")
        out = {"content": content, "cached": hit is not None, "prompt_sha256": prompt_sha,
               "response_sha256": sha256_text(content), "cache_key": key}
        if self.log_path is not None:
            rec = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "purpose": purpose, "model_label": self.label,
                   "model": self.model, "digest": self.digest, "options": self.options, **out,
                   "seconds": round(time.time() - t0, 3), "stats": stats, "messages": messages, "response": content,
                   **(meta or {})}
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return out


class FakeClient:
    """Scripted stand-in used by the tests (and never by a real run)."""

    def __init__(self, label: str, answers: list[str] | None = None, fn=None):
        self.label, self.model, self.digest = label, f"fake-{label}", "sha256:fake"
        self.answers, self.fn, self.calls, self.cached_calls, self.seen = list(answers or []), fn, 0, 0, []

    def connect(self) -> str:
        return self.digest

    def chat(self, messages, *, purpose, json_mode=True, read_cache=True, meta=None):
        self.calls += 1
        self.seen.append(messages)
        content = self.fn(messages) if self.fn else (self.answers.pop(0) if self.answers else "")
        return {"content": content, "cached": False, "prompt_sha256": sha256_text(json.dumps(messages, sort_keys=True)),
                "response_sha256": sha256_text(content), "cache_key": ""}


def enabled_mode(cfg) -> str:
    v = cfg.get("llm", {}).get("enabled", "auto")
    if v is True or str(v).lower() == "true":
        return "required"
    if v is False or str(v).lower() == "false":
        return "off"
    return "auto"


def make_clients(cfg, run_dir: Path | None) -> tuple[dict, dict]:
    """Connect every configured model. Returns ({label: client}, {label: status}). Never raises."""
    lc = cfg.get("llm", {})
    clients, status = {}, {}
    if enabled_mode(cfg) == "off":
        for label, model in lc.get("models", {}).items():
            status[label] = {"model": model, "available": False, "reason": "switched off in config (llm.enabled: false)"}
        return clients, status
    cache = ROOT / "data" / "llm_cache" if lc.get("cache", True) else None
    for label, model in lc.get("models", {}).items():
        url = os.environ.get("MEWS_OLLAMA_URL") or lc.get("base_url", "http://localhost:11434")  # Docker: host address
        c = OllamaClient(label, model, base_url=url, seed=lc.get("seed", 0),
                         temperature=lc.get("temperature", 0), num_ctx=lc.get("num_ctx", 8192),
                         timeout=lc.get("timeout_seconds", 900), cache_dir=cache,
                         log_path=(run_dir / "logs" / "llm_calls.jsonl") if run_dir else None)
        try:
            digest = c.connect()
            clients[label] = c
            status[label] = {"model": model, "available": True, "digest": digest}
        except LLMUnavailable as exc:
            status[label] = {"model": model, "available": False, "reason": str(exc)}
            audit.record("llm_unavailable", label, str(exc), model=model)
    return clients, status


def check_pinned(status: dict, pinned: dict) -> list[str]:
    """Problems that block a confirmatory run: missing models or digests that differ from prereg_lock.yaml."""
    problems = []
    if not pinned:
        problems.append("llm_model_digests is empty in config/prereg_lock.yaml (run `python -m mews llm-check`)")
    for label, s in status.items():
        if not s.get("available"):
            problems.append(f"{label} ({s['model']}) not available: {s.get('reason')}")
        elif pinned and pinned.get(label) != s.get("digest"):
            problems.append(f"{label}: model file digest {s.get('digest')} differs from the pinned {pinned.get(label)}")
    return problems
