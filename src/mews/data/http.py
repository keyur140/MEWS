# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Polite HTTP helper with retries and exponential backoff."""
from __future__ import annotations

import random
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests

USER_AGENT = "MEWS-research/0.1 (open science; aggregate statistics only)"


class FetchError(RuntimeError):
    pass


def _wait(attempt: int, r: requests.Response | None, max_wait: float) -> float:
    """Exponential backoff with jitter; honours a server's Retry-After header when it sends one."""
    if r is not None:
        ra = r.headers.get("Retry-After", "")
        if ra.isdigit():
            return min(float(ra), max_wait)
    return min(2 ** (attempt + 1), max_wait) * (0.75 + 0.5 * random.random())


def get(url: str, *, params: dict | None = None, timeout: int = 120, retries: int = 4,
        max_wait: float = 120.0, ok_json_error: bool = False) -> requests.Response:
    """GET with retries on 429/5xx and network errors.

    Some APIs (Open-Meteo) answer 200 or 503 with {"error": true, "reason": ...} when overloaded;
    that is treated as a retryable failure unless ok_json_error is set.
    """
    last: Exception | None = None
    for attempt in range(retries + 1):
        r = None
        try:
            r = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": USER_AGENT})
            if r.status_code == 200 and not (not ok_json_error and r.text[:200].lstrip().startswith("{")
                                             and '"error":true' in r.text[:200].replace(" ", "")):
                return r
            if r.status_code in (200, 429, 500, 502, 503, 504):
                last = FetchError(f"HTTP {r.status_code} for {r.url}: {r.text[:120]}")
            else:
                raise FetchError(f"HTTP {r.status_code} for {r.url}")
        except requests.RequestException as exc:
            last = exc
        if attempt < retries:
            time.sleep(_wait(attempt, r, max_wait))
    raise FetchError(str(last))


def download(url: str, dest: Path, **kw) -> Path:
    r = get(url, **kw)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    return dest


def find_links(page_url: str, pattern: str) -> list[str]:
    """Return absolute links on a page whose href matches the regex `pattern` (case-insensitive)."""
    html = get(page_url).text
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html)
    rx = re.compile(pattern, re.I)
    seen, out = set(), []
    for h in hrefs:
        if rx.search(h):
            full = urljoin(page_url, h)
            if full not in seen:
                seen.add(full)
                out.append(full)
    return out
