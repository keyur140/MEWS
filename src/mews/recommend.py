# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Root-cause pressure index per origin country, early-warning flags and evidence-ranked options.

Pressure index: for each driver, z = (latest 12-month value - mean of the previous 60 months)
/ SD of the previous 60 months, signed so that higher = more pressure to leave. The composite is
the mean of available z-scores. Options come from config/policy_options.yaml and are shown as
options for governments with their evidence strength. Nothing here concerns individual people.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

EVIDENCE_RANK = {"strong": 0, "moderate": 1, "limited": 2, "to_review": 3}
SIGN = {"conflict": 1, "inflation": 1, "unemployment": 1, "gdp_pc_growth": -1, "political_stability": -1,
        "rule_of_law": -1, "food": 1}
DRIVER_GROUP = {"conflict": "conflict", "inflation": "inflation", "unemployment": "economy", "gdp_pc_growth": "economy",
                "political_stability": "governance", "rule_of_law": "governance", "food": "food"}


def _z(series: pd.Series, recent: int, window: int) -> float:
    s = series.dropna()
    if len(s) < recent + 12:
        return np.nan
    now = s.iloc[-recent:].mean()
    hist = s.iloc[-(recent + window):-recent]
    sd = hist.std()
    return float((now - hist.mean()) / sd) if sd and np.isfinite(sd) else np.nan


def pressure(tables: dict, origins: list[str]) -> pd.DataFrame:
    rows = []
    cf = tables.get("conflict", pd.DataFrame(columns=["iso3", "month", "fatalities"]))
    wb = tables.get("wb", pd.DataFrame(columns=["iso3", "year"]))
    food = tables.get("food", pd.DataFrame(columns=["month", "food_price_index"]))
    zf = _z(food.set_index("month")["food_price_index"], 12, 60) if not food.empty else np.nan
    for o in origins:
        r = {"iso3": o}
        c = cf[cf["iso3"] == o].set_index("month")["fatalities"]
        if not c.empty:
            idx = pd.date_range(c.index.min(), c.index.max(), freq="MS")
            r["conflict"] = _z(np.log1p(c.reindex(idx, fill_value=0)), 12, 60)
        sub = wb[wb["iso3"] == o].sort_values("year").set_index("year")
        for col in ("inflation", "unemployment", "gdp_pc_growth", "political_stability", "rule_of_law"):
            if col in sub:
                r[col] = _z(sub[col], 1, 5)  # annual data: last year vs previous 5 years
        r["food"] = zf
        for k in list(r):
            if k in SIGN and r[k] is not None and np.isfinite(r[k]):
                r[k] = SIGN[k] * r[k]
        vals = [r[k] for k in SIGN if k in r and np.isfinite(r[k])]
        r["pressure_index"] = float(np.mean(vals)) if vals else np.nan
        r["n_drivers"] = len(vals)
        rows.append(r)
    return pd.DataFrame(rows)


def options_for(row: pd.Series, policy_options: dict, rising_z: float = 1.0) -> list[dict]:
    out = []
    for drv, grp in DRIVER_GROUP.items():
        z = row.get(drv)
        if z is not None and np.isfinite(z) and z > rising_z:
            for opt in policy_options.get(grp, {}).get("options", []):
                out.append({"driver": drv, "driver_label": policy_options[grp]["label"], "z": round(float(z), 2),
                            "option": opt["option"], "evidence": opt["evidence"], "refs": opt.get("refs", [])})
    out.sort(key=lambda x: (EVIDENCE_RANK.get(x["evidence"], 9), -x["z"]))
    seen, uniq = set(), []
    for o in out:
        if o["option"] not in seen:
            seen.add(o["option"])
            uniq.append(o)
    return uniq


def early_warning(press: pd.DataFrame, latest_od: pd.DataFrame, pp: pd.DataFrame, z_thr: float,
                  surge_q: float) -> pd.DataFrame:
    if latest_od is None or latest_od.empty:
        return pd.DataFrame()
    thr = pp.groupby("corridor")["crossings"].quantile(surge_q).rename("surge_threshold")
    t = latest_od.join(thr, on="corridor").merge(press[["iso3", "pressure_index"]], left_on="origin_iso3",
                                                 right_on="iso3", how="left")
    t["flag"] = (t["pressure_index"] > z_thr) & (t["q0.9"] > t["surge_threshold"])
    return t[["corridor", "origin_iso3", "destination", "h", "target_month", "q0.1", "q0.5", "q0.9",
              "surge_threshold", "pressure_index", "label", "flag"]]
