# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Health check: does every open source answer right now? Writes source_status.json (UTC time, HTTP
status, size, SHA-256 of the answer) so a failing source is seen before a run depends on it."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from .registry import load

UA = {"User-Agent": "MEWS-global/0.1 (open research; aggregate statistics only)"}


def probe(out: Path, timeout: int = 40, get=None, only: set[str] | None = None) -> dict:
    import requests
    get = get or (lambda u: requests.get(u, headers=UA, timeout=timeout))
    res = {}
    for sid, s in load("sources")["sources"].items():
        if only and sid not in only:
            continue
        url = s.get("probe_url") or s.get("url", "")
        if s.get("access") != "open" or "<" in url or not url.startswith("http"):
            res[sid] = {"checked": False, "why": f"access {s.get('access')}" if s.get("access") != "open" else "url is a template"}
            continue
        try:
            r = get(url)
            if r.status_code in (429, 500, 502, 503, 504):  # busy: one polite retry
                import time
                time.sleep(15)
                r = get(url)
            res[sid] = {"checked": True, "ok": 200 <= r.status_code < 300, "http": r.status_code,
                        "bytes": len(r.content), "sha256": hashlib.sha256(r.content).hexdigest()}
        except Exception as exc:  # noqa: BLE001
            res[sid] = {"checked": True, "ok": False, "error": f"{type(exc).__name__}: {exc}"[:200]}
    doc = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "sources": res,
           "ok": sum(1 for v in res.values() if v.get("ok")), "failed": [k for k, v in res.items() if v.get("checked") and not v.get("ok")]}
    out.write_text(json.dumps(doc, indent=1))
    return doc
