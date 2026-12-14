# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Number checker: every number, date and name in a generated text must come from the computed facts.

A number in the text matches a fact value v when any of these holds:
  rounding        it is v rounded to the decimals it shows (12.3 for 12.34; half-way cases either way)
  significant     a whole number equal to v rounded to 1, 2 or 3 significant figures (5,000 or 4,900 for 4,873)
  percentage      a number followed by % may also equal 100 x v (facts stored as shares)
  direction       the size may be given with the direction in words ("fell by 12%" for -12)
Dates (2026-12), years and month names must come from date facts. Country names, country codes and route
words (the same lists as the name-blinding guard) must be in the allowed names. Anything else is rejected.
"""
from __future__ import annotations

import calendar
import math
import re
from typing import Iterable

from .guards import name_mentions

DATE_RX = re.compile(r"(?<!\d)((?:19|20)\d{2})-(\d{2})(?:-(\d{2}))?(?!\d)")
NUM_RX = re.compile(r"(?<![\w.,])([-+−]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(\s?%)?")
MONTH_NAMES = {m: i for i, m in enumerate(calendar.month_name) if m} | {m: i for i, m in enumerate(calendar.month_abbr) if m}


def _round_sig(x: float, s: int) -> float:
    if x == 0:
        return 0.0
    return round(x, s - 1 - int(math.floor(math.log10(abs(x)))))


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def number_matches(x: float, decimals: int, pct: bool, v: float) -> bool:
    for c in [v] + ([100 * v] if pct else []):
        for val in (c, -c):
            if abs(x - val) <= 0.5 * 10 ** (-decimals) + 1e-9 * max(1.0, abs(val)):
                return True
            if decimals == 0 and abs(x) >= 10 and any(_close(_round_sig(val, s), x) for s in (1, 2, 3)):
                return True
    return False


def _facts(facts: dict) -> tuple[list[float], set[str], set[int], set[str], set[str]]:
    nums, dates, years, months, names = [], set(), set(), set(), set()
    for v in facts.values():
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            if math.isfinite(v):
                nums.append(float(v))
        elif isinstance(v, str):
            m = DATE_RX.fullmatch(v.strip())
            if m:
                dates.add(v.strip())
                years.add(int(m.group(1)))
                mi = int(m.group(2))
                months.update({calendar.month_name[mi], calendar.month_abbr[mi]})
            else:
                names.add(v)
        elif isinstance(v, (list, tuple)):
            sub = _facts({str(i): x for i, x in enumerate(v)})
            nums += sub[0]
            dates |= sub[1]
            years |= sub[2]
            months |= sub[3]
            names |= sub[4]
    return nums, dates, years, months, names


def check(text: str, facts: dict, allowed_names: Iterable[str] = ()) -> dict:
    nums, dates, years, months, fact_names = _facts(facts)
    allowed = {a.lower() for a in list(allowed_names) + list(fact_names)}
    bad_dates = [m.group(0) for m in DATE_RX.finditer(text) if m.group(0) not in dates]
    rest = DATE_RX.sub(" ", text)
    checked, bad_nums = 0, []
    for m in NUM_RX.finditer(rest):
        sign, whole, frac, pct = m.groups()
        x = float(whole.replace(",", "") + (frac or ""))
        if sign in ("-", "−"):
            x = -x
        dec = len(frac) - 1 if frac else 0
        checked += 1
        if not frac and not pct and int(abs(x)) in years and abs(x) >= 1900:
            continue  # a year taken from a date fact
        if not any(number_matches(x, dec, bool(pct), v) for v in nums):
            bad_nums.append(m.group(0).strip())
    bad_months = []
    for m in re.finditer(r"\b([A-Z][a-z]{2,8})\b", rest):
        w = m.group(1)
        if w not in MONTH_NAMES or w in months:
            continue
        if w == "May" and not re.match(r"\s+(?:19|20)\d{2}", rest[m.end():]):
            continue  # "May" as an ordinary word
        bad_months.append(w)
    def ok_name(n: str) -> bool:
        return any(n.lower() == a or re.search(r"(?<![a-z])" + re.escape(n.lower()) + r"(?![a-z])", a) for a in allowed)
    bad_names = [n for n in name_mentions(rest) if not ok_name(n)]
    ok = not (bad_nums or bad_dates or bad_months or bad_names)
    return {"ok": ok, "numbers_checked": checked, "unmatched_numbers": bad_nums, "unknown_dates": bad_dates,
            "unknown_months": sorted(set(bad_months)), "unknown_names": bad_names}


def explain(res: dict) -> str:
    parts = []
    if res["unmatched_numbers"]:
        parts.append("numbers not in the facts: " + ", ".join(res["unmatched_numbers"][:10]))
    if res["unknown_dates"] or res["unknown_months"]:
        parts.append("dates not in the facts: " + ", ".join((res["unknown_dates"] + res["unknown_months"])[:10]))
    if res["unknown_names"]:
        parts.append("names not in the facts: " + ", ".join(res["unknown_names"][:10]))
    return "; ".join(parts)
