# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Parsers for the new global crossing sources.

Mexico (Unidad de Política Migratoria, table 3.1.1): monthly events of foreigners presented to the
migration authority (before 2013 the same table was called 'housed in migration stations'), national
total. One file per year. The 12 months must add up to the printed yearly total, or the year is rejected.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def _month_of(v) -> int | None:
    """1-12 for a Spanish month name, tolerating the misspellings found in the files (e.g. 'Dciembre')."""
    s = re.sub(r"[^a-z]", "", str(v).strip().lower())
    if len(s) < 4:
        return None
    for k, m in enumerate(MESES):
        if s == m or (s[0] == m[0] and s[-4:] == m[-4:] and abs(len(s) - len(m)) <= 1):
            return k + 1
    return None


def parse_mexico_upm(folder: Path, last_year: int | None = None, first_year: int | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Returns (month, crossings) rows and a list of problems. last_year / first_year: ignore files outside
    these years (used to keep a locked period unread).

    Two layouts exist. Up to 2020: one column per month (people presented). From 2021: three columns per
    month, Presentados (adults presented), Canalizados (children referred to child protection, DIF, under the
    2020 law reform) and Subtotal. Before 2021 children were presented too, so the comparable series is the
    single column up to 2020 and the Subtotal column from 2021. The printed yearly total must equal the sum of
    the months found (a year still in progress has fewer than 12 months)."""
    rows, problems = [], []
    for p in sorted(folder.glob("upm_*")):
        y = int(re.search(r"upm_(\d{4})_", p.name).group(1))
        if (last_year is not None and y > last_year) or (first_year is not None and y < first_year):
            continue
        df = list(pd.read_excel(p, sheet_name=None, header=None).values())[0]
        hdr = next((i for i in range(min(len(df), 15)) if sum(_month_of(v) is not None for v in df.iloc[i]) >= 1
                    and _month_of(df.iloc[i].dropna().iloc[1] if df.iloc[i].notna().sum() > 1 else None) == 1), None)
        if hdr is None:
            problems.append(f"{p.name}: no header row with month names")
            continue
        months = {j: _month_of(v) for j, v in enumerate(df.iloc[hdr]) if _month_of(v)}
        sub = [str(v).strip().lower() for v in df.iloc[hdr + 1]] if hdr + 1 < len(df) else []
        three = any(s == "canalizados" for s in sub)
        if three:
            cols = {}
            for j, m in months.items():
                k = next((c for c in range(j, j + 4) if c < len(sub) and sub[c] == "subtotal"), None)
                if k is None:
                    break
                cols[m] = k
            if len(cols) != len(months):
                problems.append(f"{p.name}: a month has no Subtotal column")
                continue
        else:
            cols = {m: j for j, m in months.items()}
        if sorted(cols) != list(range(1, len(cols) + 1)):
            problems.append(f"{p.name}: months are not January to {MESES[len(cols) - 1]} in order")
            continue
        lab_col = min(months) - 1
        tot = next((i for i in range(hdr + 1, len(df))
                    if re.match(r"^total( general)?$", str(df.iat[i, lab_col]).strip().lower())), None)
        if tot is None:
            problems.append(f"{p.name}: no 'Total general' row")
            continue
        vals = [pd.to_numeric(df.iat[tot, cols[m]], errors="coerce") for m in sorted(cols)]
        if any(pd.isna(v) for v in vals):
            problems.append(f"{p.name}: a month is missing in the total row")
            continue
        tcol = next((j for j, v in enumerate(df.iloc[hdr]) if str(v).strip().lower() == "total"), None)
        printed = pd.to_numeric(df.iat[tot, tcol], errors="coerce") if tcol is not None else \
            pd.to_numeric(df.iloc[tot, max(cols.values()) + 1:], errors="coerce").dropna().iloc[0]
        if pd.isna(printed) or abs(sum(vals) - float(printed)) > 0.5:
            problems.append(f"{p.name}: months add to {sum(vals):.0f}, printed total {printed}")
            continue
        rows += [{"month": pd.Timestamp(y, m, 1), "crossings": float(v)} for m, v in zip(sorted(cols), vals)]
    return pd.DataFrame(rows, columns=["month", "crossings"]), problems


_ABR = ["Ene.", "Feb.", "Mar.", "Abr.", "May.", "Jun.", "Jul.", "Ago.", "Sep.", "Oct.", "Nov.", "Dic."]


def _darien_file(path: Path) -> tuple[int, list[float | None], int | None]:
    """One SNM 'Tránsito irregular ... por la frontera con Colombia' PDF: (year, 12 monthly values, printed total).

    The PDF text layer splits digits ('3 02,203'), so values are rebuilt from single characters placed in
    the column of the nearest month heading of table 001. '-' inside the reported months is 0; months after
    the 'actualización al <day> de <month> de <year>' date are not published yet (None)."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        pg = pdf.pages[0]
        text = pg.extract_text() or ""
        words = pg.extract_words()
    y = re.search(r"AÑO\s*(20\d\d)\b", text)
    if not y or "FRONTERA CON COLOMBIA" not in text.upper():
        raise ValueError("not a Darién monthly table")
    year = int(y.group(1))
    hdr = [w for w in words if w["text"] in _ABR]
    if not hdr:
        raise ValueError("no month headings")
    top = min(w["top"] for w in hdr)
    hdr = sorted((w for w in hdr if abs(w["top"] - top) < 2), key=lambda w: w["x0"])
    tot_h = [w for w in words if w["text"] == "Total" and abs(w["top"] - top) < 2]
    if len(hdr) != 12 or len(tot_h) != 1:
        raise ValueError("month headings incomplete")
    centers = [(w["x0"] + w["x1"]) / 2 for w in tot_h + hdr]
    bounds = [(a + b) / 2 for a, b in zip(centers, centers[1:])]
    row = min((w for w in words if w["text"] == "Total" and w["top"] > top + 3), key=lambda w: w["top"])
    cols = [""] * 13
    for c in sorted((c for c in pg.chars if abs(c["top"] - row["top"]) < 2.5 and c["x0"] > row["x1"] + 1), key=lambda c: c["x0"]):
        cols[sum((c["x0"] + c["x1"]) / 2 > b for b in bounds)] += c["text"]
    cols = [s.replace(",", "").replace(" ", "").strip() for s in cols]
    last = 12
    m = re.search(r"al\s+\d{1,2}\s+de\s+([a-záéíóú]+)\s+(?:de|del)?\s*(20\d\d)", text.lower())
    if m and int(m.group(2)) == year and _month_of(m.group(1)):
        last = _month_of(m.group(1))
    vals = []
    for k, s in enumerate(cols[1:], start=1):
        if k > last:
            vals.append(None)
        elif s in ("-", ""):
            vals.append(0.0)
        elif s.isdigit():
            vals.append(float(s))
        else:
            raise ValueError(f"unreadable value '{s}' for month {k}")
    total = int(cols[0]) if cols[0].isdigit() else None
    return year, vals, total


def parse_panama_darien(folder: Path, last_year: int | None = None, first_year: int | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Monthly irregular transit through the Darién (Panama SNM), from 2020. The months must add up to the
    printed total. If two files cover the same year, the one with more published months is kept; a year
    published both ways with different numbers is reported as a problem and the newer file is used."""
    best, problems = {}, []
    for p in sorted(folder.glob("*.pdf")):
        try:
            y, vals, total = _darien_file(p)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{p.name}: skipped ({exc})")
            continue
        if (last_year is not None and y > last_year) or (first_year is not None and y < first_year):
            continue
        got = [v for v in vals if v is not None]
        if total is None or abs(sum(got) - total) > 0.5:
            problems.append(f"{p.name}: months add to {sum(got):.0f}, printed total {total}")
            continue
        if y in best and len(got) <= best[y][1]:
            continue
        best[y] = (vals, len(got), p.name)
    rows = [{"month": pd.Timestamp(y, k + 1, 1), "crossings": v} for y, (vals, _, _) in sorted(best.items())
            for k, v in enumerate(vals) if v is not None]
    return pd.DataFrame(rows, columns=["month", "crossings"]), problems
