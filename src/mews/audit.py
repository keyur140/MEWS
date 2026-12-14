# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Audit trail: every fallback, failure, rejection and guard result is written down, never hidden.

Each run writes logs/audit.jsonl (one JSON object per line) and a count per kind in its manifest.
Kinds used across MEWS:
  data_manual_fallback   a source came from data/manual instead of the live site
  data_issue             a parsing or coverage problem in a source
  model_fit_failed       a model could not be fitted at a refit origin (its forecasts are missing, not filled)
  model_not_converged    an optimiser or sampler did not meet its convergence rule
  test_not_testable      a preregistered test could not be computed
  leakage_guard          result of a future-data guard (passed or failed)
  blinding_guard         result of the name-blinding scan of an AI prompt
  llm_invalid_output     the AI answer was not a valid ranking (retried once)
  llm_fallback           the AI failed twice, the gradient-boosting order was used instead
  llm_unavailable        no local AI server or model found
  numcheck_rejected      a text contained a number or name not in the facts (retried once)
  numcheck_template      the text was replaced by a template built only from facts
  verification           result of one of the three verification layers
"""
from __future__ import annotations

import datetime as dt
import json
import threading
from collections import Counter
from pathlib import Path

_lock = threading.Lock()
_sink: Path | None = None
_memory: list[dict] = []
_counts: Counter = Counter()


def set_sink(path: Path | None) -> None:
    global _sink
    with _lock:
        _sink = path
        _memory.clear()
        _counts.clear()
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()


def record(kind: str, component: str, detail: str = "", **extra) -> dict:
    entry = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "kind": kind, "component": component,
             "detail": str(detail)[:2000], **{k: _plain(v) for k, v in extra.items()}}
    with _lock:
        _counts[kind] += 1
        _memory.append(entry)
        if _sink is not None:
            with open(_sink, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, default=str) + "\n")
    return entry


def counts() -> dict[str, int]:
    with _lock:
        return dict(_counts)


def entries(kind: str | None = None) -> list[dict]:
    with _lock:
        return [e for e in _memory if kind is None or e["kind"] == kind]


def _plain(v):
    try:
        json.dumps(v)
        return v
    except TypeError:
        return str(v)
