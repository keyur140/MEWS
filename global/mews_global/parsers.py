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


def parse_mexico_upm(folder: Path, last_year: int | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Returns (month, crossings) rows and a list of problems. last_year: ignore files after this year
    (used to keep the locked period unread in exploratory work)."""
    rows, problems = [], []
    for p in sorted(folder.glob("upm_*")):
        y = int(re.search(r"upm_(\d{4})_", p.name).group(1))
        if last_year is not None and y > last_year:
            continue
        df = list(pd.read_excel(p, sheet_name=None, header=None).values())[0]
        hdr = next((i for i in range(min(len(df), 15))
                    if sum(str(v).strip().lower() in MESES for v in df.iloc[i]) == 12), None)
        if hdr is None:
            problems.append(f"{p.name}: no row with the 12 month names")
            continue
        cols = {str(v).strip().lower(): j for j, v in enumerate(df.iloc[hdr]) if str(v).strip().lower() in MESES}
        lab_col = min(cols.values()) - 1
        tot = next((i for i in range(hdr + 1, len(df))
                    if re.match(r"^total( general)?$", str(df.iat[i, lab_col]).strip().lower())), None)
        if tot is None:
            problems.append(f"{p.name}: no 'Total general' row")
            continue
        vals = [pd.to_numeric(df.iat[tot, cols[m]], errors="coerce") for m in MESES]
        year_total = pd.to_numeric(df.iloc[tot, max(cols.values()) + 1:], errors="coerce").dropna()
        if any(pd.isna(v) for v in vals):
            problems.append(f"{p.name}: a month is missing in the total row")
            continue
        if len(year_total) and abs(sum(vals) - float(year_total.iloc[0])) > 0.5:
            problems.append(f"{p.name}: months add to {sum(vals):.0f}, printed total {float(year_total.iloc[0]):.0f}")
            continue
        rows += [{"month": pd.Timestamp(y, k + 1, 1), "crossings": float(v)} for k, v in enumerate(vals)]
    return pd.DataFrame(rows, columns=["month", "crossings"]), problems
