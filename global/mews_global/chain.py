# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Run a chain of sources with automatic fallback (no single point of failure).

Each link is a function that returns a DataFrame or raises. A result must also pass the checks
(not empty, required columns present, plausible values). The first link that passes is used; every
attempt is recorded. Where a backup is used, the result is marked with source_used and series_break,
and if an earlier saved series from another source is given, the overlap is compared.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd


class ChainFailed(RuntimeError):
    pass


@dataclass
class ChainResult:
    strand: str
    data: pd.DataFrame
    source_used: str
    series_break: bool
    attempts: list[dict] = field(default_factory=list)
    overlap_check: dict | None = None


def check_frame(df, required: list[str], value_col: str | None = None, min_rows: int = 1) -> str | None:
    """Return a reason string if df is not usable, else None."""
    if df is None or not isinstance(df, pd.DataFrame):
        return "no table returned"
    if len(df) < min_rows:
        return f"only {len(df)} rows"
    miss = [c for c in required if c not in df.columns]
    if miss:
        return f"missing columns {miss}"
    if value_col is not None:
        v = pd.to_numeric(df[value_col], errors="coerce")
        if v.isna().all():
            return f"column {value_col} has no numbers"
        if (v < 0).any():
            return f"column {value_col} has negative values"
    return None


def compare_overlap(a: pd.DataFrame, b: pd.DataFrame, key: list[str], value_col: str) -> dict:
    """Compare two sources on the rows they share: median and largest relative difference."""
    m = a[key + [value_col]].merge(b[key + [value_col]], on=key, suffixes=("_a", "_b"))
    if m.empty:
        return {"rows_shared": 0}
    x, y = m[f"{value_col}_a"].astype(float), m[f"{value_col}_b"].astype(float)
    rel = (y - x).abs() / np.maximum(x.abs(), 1.0)
    return {"rows_shared": int(len(m)), "median_rel_diff": round(float(rel.median()), 4),
            "max_rel_diff": round(float(rel.max()), 4)}


def run_chain(strand: str, links: list[tuple[str, Callable[[], pd.DataFrame]]], required: list[str],
              value_col: str | None = None, preferred: str | None = None, key: list[str] | None = None,
              audit: Callable[..., object] | None = None) -> ChainResult:
    """Try each (source id, fetch function) in order. preferred is the source the analysis is designed
    on (normally the first); using any other one sets series_break."""
    preferred = preferred or (links[0][0] if links else None)
    attempts, first_ok = [], None
    for sid, fn in links:
        t0 = dt.datetime.now(dt.timezone.utc)
        try:
            df = fn()
            why = check_frame(df, required, value_col)
        except Exception as exc:  # noqa: BLE001 - any failure moves to the next source
            df, why = None, f"{type(exc).__name__}: {exc}"[:300]
        attempts.append({"source": sid, "ok": why is None, "reason": why, "utc": t0.isoformat()})
        if audit:
            audit("source_attempt" if why is None else "source_failed", strand, f"{sid}: {why or 'ok'}")
        if why is None:
            first_ok = (sid, df)
            break
    if first_ok is None:
        raise ChainFailed(f"{strand}: every source failed: " + "; ".join(f"{a['source']} ({a['reason']})" for a in attempts))
    sid, df = first_ok
    res = ChainResult(strand, df.assign(source_used=sid), sid, sid != preferred, attempts)
    if res.series_break and audit:
        audit("source_fallback", strand, f"used backup {sid} instead of {preferred}; new series segment")
    return res
