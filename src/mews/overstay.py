# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Overstay strand: parse published DHS Entry/Exit Overstay Report tables (country level) and
nowcast next year's suspected in-country overstay rate by country of citizenship.

Inputs are published aggregate tables only. A manual CSV can be supplied at
data/manual/overstay/overstay_rates.csv with columns:
  fiscal_year, country, visa_group, expected_departures, in_country_overstays, in_country_rate_pct
(UK exit-check statistics have not been published since 2020, so UK rows are manual-only.)
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

# A row is "Country[footnote] expected out-of-country in-country total total% in-country%"; a dash means zero.
N = r"([\d,]+|-)"
ROW = re.compile(r"^(\D[^%]*?[^\d\s])\d{0,2}\s+" + r"\s+".join([N] * 4) + r"\s+([\d.]+)%\s+([\d.]+)%\s*$")
# A table title looks like "FY 2018 Overstay rates for nonimmigrant students and exchange visitors (F, M, J) ...".
# Reports also reprint the previous year's tables in an appendix (for example Table C-2 in the FY 2018
# report holds FY 2017), so the fiscal year is read from each table title, not from the file.
TITLE = re.compile(r"FY\s?(20\d\d)\s+Overstay\s+rates\s+for", re.I)


def _num(x: str) -> int:
    return 0 if x == "-" else int(x.replace(",", ""))


def _group(desc: str) -> str:
    d = desc.lower()
    if "canadian and mexican" in d or "canada and mexico nonimmigrant" in d:
        return "Canada/Mexico"
    if "other in-scope" in d:
        return "Other in-scope"
    if "non-vwp" in d:  # checked before "student": FY 2016 says "non-VWP Countries (excluding ... Students)"
        return "B1/B2 non-VWP"
    if "student" in d or "f, m, j" in d or "(f, m" in d:
        return "F/M/J students and exchange"
    if "vwp" in d:
        return "WB/WT/B1/B2 VWP"
    return "unknown"


JUNK = re.compile(r"total|excluding|visitors|table", re.I)


def _clean_names(d: pd.DataFrame) -> pd.DataFrame:
    """Drop total and heading rows; split "Canada (F, M, J)" into country and sub-group; and repair
    country names that the PDF wraps over two lines ("Antigua and" + "Barbuda"). A wrapped name is
    replaced only when exactly one full name seen elsewhere starts with it; otherwise the row is dropped."""
    if "country" not in d or d.empty:
        return d
    d = d[~d["country"].astype(str).str.contains(JUNK)].copy()
    sub = d["country"].str.extract(r"^(Canada|Mexico)\s*\((.+)\)$")
    plain = d["visa_group"].eq("Canada/Mexico") & d["country"].isin(["Canada", "Mexico"])
    d.loc[plain, "visa_group"] = "Canada/Mexico B1/B2"  # FY 2014-2015 tables cover business or pleasure only
    has = sub[0].notna()
    d.loc[has, "visa_group"] = d.loc[has, "visa_group"] + " " + sub.loc[has, 1]
    d.loc[has, "country"] = sub.loc[has, 0]
    counts = d["country"].value_counts()
    full = [c for c in counts.index if counts[c] >= 3 and not c.endswith((" and", ","))]
    fix, drop = {}, set()
    alias = {"Saint Vincent and": "Saint Vincent and the Grenadines", "Micronesia,": "Micronesia",
             "Federated States": "Micronesia", "Federated": "Micronesia"}
    for c in counts.index:
        if c in full:
            continue
        stem = c.rstrip(",").strip()
        cand = [f for f in full if f != c and (f.startswith(stem + " ") or f.startswith(stem + ",")
                                                or (" " + stem + " ") in (" " + f + " "))]
        if c in alias:
            fix[c] = alias[c]
        elif len(cand) == 1:
            fix[c] = cand[0]
        elif c.endswith((" and", ",")) or c[:1].islower():
            drop.add(c)  # a fragment of a wrapped name that cannot be matched safely
    d["country"] = d["country"].replace(fix)
    d = d[~d["country"].isin(drop)]
    d.attrs["name_fixes"], d.attrs["dropped_names"] = fix, sorted(drop)
    return d


def parse_pdfs(folder: Path) -> pd.DataFrame:
    """Read every country row of every overstay table. One row per (fiscal year, country, table).
    When the same table appears in two reports (main text and the next year's appendix), the copy
    from the report of that fiscal year is kept; the appendix copy is used only if that report
    cannot be read (for example the FY 2017 report, which is a scanned image without text)."""
    rows, totals = [], []
    for p in sorted(folder.glob("*")):
        if p.suffix.lower() == ".csv":
            rows.append(pd.read_csv(p))
            continue
        if p.suffix.lower() != ".pdf":
            continue
        import pdfplumber
        fy, group, out = None, "unknown", []
        with pdfplumber.open(p) as pdf:
            for page in pdf.pages:
                lines = (page.extract_text() or "").splitlines()
                for i, line in enumerate(lines):
                    t = TITLE.search(line)
                    if t:
                        fy, group = int(t.group(1)), _group(" ".join(lines[i:i + 4]))
                        continue
                    r = ROW.match(line.strip())
                    if r and fy is not None and r.group(1).strip().lower() == "total":
                        totals.append({"fiscal_year": fy, "visa_group": group, "source_file": p.name,
                                       "printed_expected_departures": _num(r.group(2)),
                                       "printed_in_country_overstays": _num(r.group(4))})
                    if r and fy is not None and not r.group(1).strip().lower().startswith("total"):
                        out.append({"fiscal_year": fy, "country": r.group(1).strip(), "visa_group": group,
                                    "expected_departures": _num(r.group(2)),
                                    "in_country_overstays": _num(r.group(4)),
                                    "in_country_rate_pct": float(r.group(7)), "source_file": p.name})
        if out:
            d = pd.DataFrame(out)
            d["report_fy"] = d["fiscal_year"].max()  # a report's own year is the newest year it tabulates
            rows.append(d)
    if not rows:
        return pd.DataFrame()
    d = _clean_names(pd.concat(rows, ignore_index=True))
    if "report_fy" in d:
        d["_appendix"] = (d["report_fy"] != d["fiscal_year"]).astype(int)
        d = (d.sort_values(["_appendix", "source_file"]).drop_duplicates(["fiscal_year", "country", "visa_group"])
             .drop(columns=["_appendix", "report_fy"]).sort_values(["fiscal_year", "visa_group", "country"]))
    d = d.reset_index(drop=True)
    d.attrs["coverage"] = table_coverage(d, pd.DataFrame(totals))
    return d


def table_coverage(d: pd.DataFrame, totals: pd.DataFrame) -> list[dict]:
    """Check each parsed table against the TOTAL row that DHS printed under it: the share of the printed
    expected departures and in-country overstays that the parsed country rows add up to."""
    if totals.empty or d.empty:
        return []
    t = totals.drop_duplicates(["fiscal_year", "visa_group"])
    s = d.groupby(["fiscal_year", "visa_group"])[["expected_departures", "in_country_overstays"]].sum().reset_index()
    m = t.merge(s, on=["fiscal_year", "visa_group"], how="inner")
    m["share_departures"] = (m["expected_departures"] / m["printed_expected_departures"]).round(4)
    m["share_overstays"] = (m["in_country_overstays"] / m["printed_in_country_overstays"]).round(4)
    return m.drop(columns=["source_file"]).to_dict("records")


def nowcast(df: pd.DataFrame) -> dict:
    """Leave-one-year-out comparison of persistence vs a shrinkage model on the logit scale.

    Shrinkage: next-year logit rate = w * last logit rate + (1 - w) * country mean logit rate,
    with w chosen by leave-one-year-out error. Returns scores and next-year nowcasts.
    """
    if df.empty or df["fiscal_year"].nunique() < 3:
        return {"note": "need at least 3 fiscal years of overstay tables", "scores": {}, "nowcast": pd.DataFrame()}
    d = df.copy()
    d["rate"] = d["in_country_rate_pct"].clip(0.01, 99.99) / 100
    d["logit"] = np.log(d["rate"] / (1 - d["rate"]))
    d = d.sort_values("fiscal_year")
    d["prev"] = d.groupby(["country", "visa_group"])["logit"].shift(1)
    years = sorted(d["fiscal_year"].unique())[1:]
    best = None
    for w in np.linspace(0, 1, 21):
        errs_p, errs_s = [], []
        for y in years:
            train = d[d["fiscal_year"] < y]
            test = d[(d["fiscal_year"] == y) & d["prev"].notna()]
            cm = train.groupby(["country", "visa_group"])["logit"].mean()
            mean_ = test.set_index(["country", "visa_group"]).index.map(cm).to_numpy(float)
            mean_ = np.where(np.isnan(mean_), test["prev"], mean_)
            pred_s = w * test["prev"] + (1 - w) * mean_
            inv = lambda x: 100 / (1 + np.exp(-x))  # noqa: E731
            errs_p += list(np.abs(inv(test["prev"]) - test["in_country_rate_pct"]))
            errs_s += list(np.abs(inv(pred_s) - test["in_country_rate_pct"]))
        mae_s = float(np.mean(errs_s)) if errs_s else np.nan
        if best is None or mae_s < best[1]:
            best = (float(w), mae_s, float(np.mean(errs_p)) if errs_p else np.nan, np.array(errs_s))
    w, mae_s, mae_p, errs = best
    last_y = d["fiscal_year"].max()
    last = d[d["fiscal_year"] == last_y]
    cm = d.groupby(["country", "visa_group"])["logit"].mean()
    pred = w * last["logit"].to_numpy() + (1 - w) * last.set_index(["country", "visa_group"]).index.map(cm).to_numpy(float)
    nc = last[["country", "visa_group"]].copy()
    nc["fiscal_year"] = last_y + 1
    nc["nowcast_rate_pct"] = 100 / (1 + np.exp(-pred))
    q90 = float(np.quantile(errs, 0.9)) if len(errs) else np.nan
    nc["low_pct"] = (nc["nowcast_rate_pct"] - q90).clip(lower=0)
    nc["high_pct"] = nc["nowcast_rate_pct"] + q90
    return {"scores": {"weight_on_last_year": w, "mae_pct_points_model": mae_s, "mae_pct_points_persistence": mae_p,
                       "years": [int(y) for y in years]}, "nowcast": nc}
