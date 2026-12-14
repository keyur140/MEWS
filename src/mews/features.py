# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Leakage-safe features for direct multi-horizon forecasting.

A row describes one (corridor, origin month t, horizon h). Every feature uses only information
that was available at the end of month t. The target is crossings in month t + h.

Publication lags (conservative, preregistered):
  conflict (UCDP GED candidate)  1 month
  food price index (FAO)         1 month
  World Bank annual indicators   value for year Y usable from July of Y + 1
  weather                        observed weather up to t; for the target month only the
                                 climatology (long-run average for that calendar month,
                                 computed from years before evaluation.dev_first_target) is used
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WEATHER_COLS = ["calm_share", "wind_mean", "gust_mean", "tmax_mean", "precip_sum"]
WB_COLS = ["gdp_pc_growth", "unemployment", "inflation", "political_stability", "rule_of_law"]


def _monthly_index(df: pd.DataFrame) -> pd.DatetimeIndex:
    return pd.date_range(df["month"].min(), df["month"].max(), freq="MS")


def corridor_panel(tables: dict, cfg) -> pd.DataFrame:
    """One row per corridor-month with target, deaths and drivers (drivers aligned to month t)."""
    targets = tables["targets"]
    out = []
    first_origin = pd.Timestamp(cfg["evaluation"]["dev_first_target"] + "-01")
    for cname, c in cfg["corridors"].items():
        t = targets[targets["corridor"] == cname][["month", "crossings"]]
        if t.empty:
            continue
        idx = _monthly_index(t)
        p = pd.DataFrame({"month": idx}).merge(t, how="left")
        p["corridor"] = cname
        p["kind"] = c["kind"]
        d = tables.get("deaths")
        if d is not None and not d.empty:
            p = p.merge(d[d["corridor"] == cname][["month", "dead_missing"]], how="left")
        else:
            p["dead_missing"] = np.nan
        w = tables.get("weather")
        if w is not None and not w.empty and cname in set(w["corridor"]):
            wc = w[w["corridor"] == cname].groupby("month", as_index=False)[WEATHER_COLS].mean()
            p = p.merge(wc, how="left")
            # v0.2.1: climatology uses PAST years only (same calendar month, strictly earlier years).
            # The v0.2.0 fixed 2009-2013 average was caught by the future-data guard for 2010-2013 rows.
            for col in WEATHER_COLS:
                p["clim_" + col] = _past_climatology(p, col, lag_years=1)
        for col in WEATHER_COLS:
            p[col] = p.get(col, np.nan)
            p["clim_" + col] = p.get("clim_" + col, np.nan)
        # conflict in origin countries: log1p of summed fatalities, 1-month lag
        cf = tables.get("conflict")
        if cf is not None and not cf.empty:
            s = (cf[cf["iso3"].isin(c["origins"])].groupby("month")["fatalities"].sum()
                 .reindex(idx, fill_value=0))
            p["conflict"] = np.log1p(s.shift(1).to_numpy())
        else:
            p["conflict"] = np.nan
        # World Bank: mean over origins, available from July of the following year
        wb = tables.get("wb")
        if wb is not None and not wb.empty:
            sub = wb[wb["iso3"].isin(c["origins"])]
            yearly = sub.groupby("year")[[x for x in WB_COLS if x in sub]].mean()
            usable_year = np.where(p["month"].dt.month >= 7, p["month"].dt.year - 1, p["month"].dt.year - 2)
            vals = yearly.reindex(usable_year)
            for col in vals.columns:
                p[col] = vals[col].to_numpy()
        for col in WB_COLS:
            p[col] = p.get(col, np.nan)
        food = tables.get("food")
        if food is not None and not food.empty:
            f = food.set_index("month")["food_price_index"].reindex(idx)
            p["food"] = f.shift(1).to_numpy()
        else:
            p["food"] = np.nan
        # policy step indicators
        for ev in cfg.get("policy_events", []):
            if cname in ev["corridors"]:
                on = p["month"] > pd.Timestamp(ev["date"])
                if ev.get("end"):
                    on &= p["month"] <= pd.Timestamp(ev["end"])
                p["policy_" + ev["id"]] = on.astype(float)
        out.append(p)
    if not out:
        raise ValueError("No route has crossing data. Check data/raw/<snapshot>/fetch_log.json and "
                         "tables/data_quality.json, or add files to data/manual/<source>/.")
    panel = pd.concat(out, ignore_index=True)
    policy_cols = [c for c in panel.columns if c.startswith("policy_")]
    panel[policy_cols] = panel[policy_cols].fillna(0.0)
    return panel


def apply_holdout(panel: pd.DataFrame, start: str) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Hide every target value from the confirmatory period start onward (exploratory stage)."""
    cutoff = pd.Timestamp(start + "-01")
    hidden = panel.copy()
    mask = hidden["month"] >= cutoff
    hidden.loc[mask, ["crossings", "dead_missing"]] = np.nan
    return hidden, cutoff


def _past_climatology(p: pd.DataFrame, col: str, lag_years: int) -> pd.Series:
    """Mean of `col` over the same calendar month in earlier years only.

    lag_years=0: includes the current month (value known at that month); lag_years=1: strictly earlier years.
    `p` must be one route's monthly panel sorted by month with no gaps.
    """
    if col not in p or p[col].isna().all():
        return pd.Series(np.nan, index=p.index)
    moy = p["month"].dt.month
    em = p[col].groupby(moy).transform(lambda x: x.expanding(min_periods=1).mean())
    return em.groupby(moy).shift(lag_years) if lag_years else em


def design(panel: pd.DataFrame, h: int, surge_q: float, weather: bool = True) -> pd.DataFrame:
    """Direct-horizon design table. Columns: identifiers, `y` (target), features, surge threshold."""
    rows = []
    for cname, p in panel.groupby("corridor", sort=False):
        p = p.sort_values("month").reset_index(drop=True)
        y = p["crossings"]
        ly = np.log1p(y)
        f = pd.DataFrame({"corridor": cname, "kind": p["kind"], "origin": p["month"]})
        f["target_month"] = p["month"] + pd.DateOffset(months=h)
        f["y"] = y.shift(-h)
        f["lag0"] = ly
        f["lag1"] = ly.shift(1)
        f["lag2"] = ly.shift(2)
        f["mean3"] = ly.rolling(3).mean()
        f["mean12"] = ly.rolling(12).mean()
        f["diff12"] = ly - ly.shift(12)
        k = int(np.ceil(h / 12))
        f["seasonal_ref"] = y.shift(12 * k - h)          # same calendar month, latest observed year
        f["log_seasonal_ref"] = np.log1p(f["seasonal_ref"])
        moy = f["target_month"].dt.month
        f["sin_m"] = np.sin(2 * np.pi * moy / 12)
        f["cos_m"] = np.cos(2 * np.pi * moy / 12)
        f["surge_thr"] = y.expanding(min_periods=24).quantile(surge_q)
        for col in ["conflict", "food"] + WB_COLS:
            f[col] = p[col]
        f["conflict_d12"] = p["conflict"] - p["conflict"].shift(12)
        for col in [c for c in p.columns if c.startswith("policy_")]:
            f[col] = p[col]  # known at t; steps already in force
        if weather:
            moy_t = f["target_month"].dt.month
            for col in WEATHER_COLS:
                f["w_" + col] = p[col]  # observed weather in month t
                # climatology of the TARGET calendar month, from years observed by the origin only
                em = _past_climatology(p, col, lag_years=0)
                f["clim_" + col] = em.shift(12 * k).shift(-h).to_numpy() if col in p else np.nan
        rows.append(f)
    d = pd.concat(rows, ignore_index=True)
    return d.dropna(subset=["lag0", "lag2", "seasonal_ref"])


def feature_columns(d: pd.DataFrame) -> list[str]:
    skip = {"corridor", "kind", "origin", "target_month", "y", "seasonal_ref", "surge_thr"}
    return [c for c in d.columns if c not in skip and not d[c].isna().all()]
