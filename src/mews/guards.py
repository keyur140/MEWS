# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Guards against cheating and mistakes. Each guard is enforced in code, recorded in the audit
trail, and checked by a unit test.

1. Future-data guard: change every value after a cut-off month (by a factor of 50) and confirm that no
   feature at or before that month changes. Run on the real data at the start of every run; the run
   stops if it fails, because a leak would make any method look brilliant.
2. Name-blinding guard: an AI prompt must not contain any country name, country code, route name,
   year or month name. The AI has read about real history; without blinding it could "remember" the
   answer instead of reasoning from the facts.
"""
from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
import pandas as pd

from . import audit
from .features import corridor_panel, design, feature_columns

ROUTE_WORDS = ["Mediterranean", "Channel", "Balkan", "Aegean", "Libya", "Calais", "Dover", "Lampedusa", "Rio Grande",
               "Frontex", "Schengen", "Europe", "European", "Africa", "African", "Asia", "Middle East", "Sahel",
               "Taliban", "Assad", "Brexit", "Covid", "COVID", "pandemic", "Title 42"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December", "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Sept", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------- future-data guard
def _perturb(tables: dict, t0: pd.Timestamp) -> dict:
    t2 = {k: (v.copy() if isinstance(v, pd.DataFrame) else v) for k, v in tables.items()}
    for name, col in (("targets", "crossings"), ("deaths", "dead_missing"), ("conflict", "fatalities"),
                      ("food", "food_price_index"), ("od_asylum", "applications")):
        df = t2.get(name)
        if isinstance(df, pd.DataFrame) and not df.empty and "month" in df:
            m = pd.to_datetime(df["month"]) > t0
            df.loc[m, col] = df.loc[m, col] * 50 + 7
    w = t2.get("weather")
    if isinstance(w, pd.DataFrame) and not w.empty:
        m = pd.to_datetime(w["month"]) > t0
        for c in ("calm_share", "wind_mean", "gust_mean", "tmax_mean", "precip_sum"):
            if c in w:
                w.loc[m, c] = -w.loc[m, c] - 99
    wb = t2.get("wb")
    if isinstance(wb, pd.DataFrame) and not wb.empty:
        m = wb["year"] >= t0.year  # year Y is usable only from July of Y + 1, so it is still in the future at t0
        for c in wb.columns:
            if c not in ("iso3", "year"):
                wb.loc[m, c] = wb.loc[m, c] * 50 + 7
    return t2


def leakage_audit(tables: dict, cfg, seed: int, n_points: int = 3, extra_feature_fns=()) -> dict:
    """Return {'passed': bool, 'points': [...]} and record the result in the audit trail.

    extra_feature_fns: callables (tables) -> DataFrame with columns ['key', 'origin', <features>] for other
    feature builders (for example the early-warning ranking), checked the same way.
    """
    p1 = corridor_panel(tables, cfg)
    months = np.sort(p1["month"].unique())
    rng = np.random.default_rng(seed)
    lo, hi = int(len(months) * 0.3), int(len(months) * 0.8)
    picks = sorted(pd.Timestamp(months[i]) for i in rng.choice(np.arange(lo, hi), size=n_points, replace=False))
    points, ok_all = [], True
    for t0 in picks:
        t2 = _perturb(tables, t0)
        p2 = corridor_panel(t2, cfg)
        bad = []
        for h in cfg["evaluation"]["horizons"]:
            d1 = design(p1, h, cfg["evaluation"]["surge_quantile"])
            d2 = design(p2, h, cfg["evaluation"]["surge_quantile"])
            cols = feature_columns(d1) + ["surge_thr"]
            a = d1[d1["origin"] <= t0].set_index(["corridor", "origin"])[cols].sort_index()
            b = d2[d2["origin"] <= t0].set_index(["corridor", "origin"])[cols].sort_index()
            if not a.equals(b):
                diff = (a.fillna(-1e300) != b.fillna(-1e300)).any()
                bad.append({"h": h, "columns": diff[diff].index.tolist()[:10]})
        for fn in extra_feature_fns:
            f1, f2 = fn(tables), fn(t2)
            if f1 is None or f1.empty:
                continue
            a = f1[f1["origin"] <= t0].set_index(["key", "origin"]).sort_index()
            b = f2[f2["origin"] <= t0].set_index(["key", "origin"]).sort_index()
            keep = [c for c in a.columns if not c.startswith("label")]  # labels are future by definition
            a, b = a[keep], b[[c for c in b.columns if not c.startswith("label")]]
            if not a.equals(b):
                diff = (a.fillna(-1e300) != b.fillna(-1e300)).any()
                bad.append({"builder": getattr(fn, "__name__", "extra"), "columns": diff[diff].index.tolist()[:10]})
        ok = not bad
        ok_all &= ok
        points.append({"cutoff": str(t0.date()), "passed": ok, "problems": bad})
    audit.record("leakage_guard", "features", f"{len(picks)} cut-off months checked", passed=ok_all, points=points)
    return {"passed": ok_all, "points": points}


# --------------------------------------------------------------------------- name-blinding guard
@lru_cache(maxsize=1)
def _country_terms() -> tuple[list[str], set[str]]:
    names: set[str] = set()
    codes: set[str] = set()
    try:
        import pycountry
        for c in pycountry.countries:
            for attr in ("name", "official_name", "common_name"):
                v = getattr(c, attr, None)
                if v:
                    names.add(v)
                    names.add(re.sub(r",.*", "", v))
            codes.add(c.alpha_2)
            codes.add(c.alpha_3)
    except ImportError:  # pragma: no cover - pycountry is in requirements
        pass
    names.update(["Syria", "Iran", "Turkey", "Turkiye", "Russia", "Vietnam", "Venezuela", "Bolivia", "Tanzania",
                  "Congo", "Ivory Coast", "Palestine", "Gaza", "Kosovo", "UK", "Britain", "England", "USA", "America",
                  "Korea", "Laos", "Moldova", "Macedonia", "Czechia"])
    return sorted(names, key=len, reverse=True), codes


def name_mentions(text: str, extra_terms=()) -> list[str]:
    """Country names, country codes and route words found in a text (used by the number checker)."""
    names, codes = _country_terms()
    found = []
    for n in list(names) + list(ROUTE_WORDS) + list(extra_terms):
        if len(n) >= 3 and re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", text, re.I):
            found.append(n)
    for tok in re.findall(r"(?<![A-Za-z0-9_])[A-Z]{2,3}(?![A-Za-z0-9_])", text):
        if tok in codes:
            found.append(tok)
    return sorted(set(found))


def blinding_violations(text: str, extra_terms=()) -> list[str]:
    names, codes = _country_terms()
    found = []
    for n in list(names) + list(ROUTE_WORDS) + list(extra_terms):
        if len(n) >= 3 and re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", text, re.I):
            found.append(n)
    for n in extra_terms:  # short extra terms (for example destination codes such as EL) must match exactly
        if 0 < len(n) < 3 and re.search(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_])", text):
            found.append(n)
    for tok in re.findall(r"(?<![A-Za-z0-9_])[A-Z]{2,3}(?![A-Za-z0-9_])", text):
        if tok in codes:
            found.append(tok)
    found += re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", text)
    for m in MONTHS:
        if re.search(r"(?<![A-Za-z])" + m + r"(?![A-Za-z])", text):
            found.append(m)
    return sorted(set(found))
