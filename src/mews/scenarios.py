# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Transparent policy 'what-if' scenarios. These are model-based scenarios, NOT predictions.

Two mechanisms, each with every assumption printed in the output:
1. Driver shock: change an origin driver (e.g. conflict deaths x0.5, GDP growth +2 points) and
   re-run the fitted NB-GLM from the latest origin.
2. Legal-route substitution: add L legal places per month; a share s of them replaces irregular
   crossings. s is an AUTHOR ASSUMPTION with no settled estimate in the literature, so results are
   shown across a range of s. Deaths follow the H4 elasticity: deaths x (new/old crossings)^e.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features import design
from .models import build_model

SHOCKABLE = {"conflict": "log", "gdp_pc_growth": "add", "inflation": "add", "unemployment": "add",
             "political_stability": "add", "food": "mult"}


def fit_scenario_models(panel: pd.DataFrame, cfg, seed: int, horizons=(1, 3, 6, 12)) -> dict:
    out = {}
    for h in horizons:
        d = design(panel, h, cfg["evaluation"]["surge_quantile"])
        obs = d[d["y"].notna()]
        m = build_model("nb_glm", cfg, seed).fit(obs)
        latest = d.sort_values("origin").groupby("corridor").tail(1)
        out[h] = {"model": m, "latest": latest}
    return out


def driver_shock(models: dict, corridor: str, driver: str, value: float, horizons=(1, 3, 6, 12)) -> pd.DataFrame:
    rows = []
    for h in horizons:
        m, latest = models[h]["model"], models[h]["latest"]
        base = latest[latest["corridor"] == corridor]
        if base.empty:
            continue
        shocked = base.copy()
        cols = [driver] + ([driver + "_d12"] if driver + "_d12" in shocked else [])
        for c in cols:
            if SHOCKABLE.get(driver) == "log":
                shocked[c] = shocked[c] + np.log(max(value, 1e-6))  # x value on fatalities = +log(value) on log scale
            elif SHOCKABLE.get(driver) == "mult":
                shocked[c] = shocked[c] * value
            else:
                shocked[c] = shocked[c] + value
        b, s = float(m.mean(base)[0]), float(m.mean(shocked)[0])
        rows.append({"corridor": corridor, "h": h, "driver": driver, "shock": value,
                     "baseline_mean": b, "scenario_mean": s, "change_pct": 100 * (s / b - 1)})
    return pd.DataFrame(rows)


def legal_routes(baseline_monthly: float, deaths_monthly: float, places_per_month: float,
                 elasticity: float, elasticity_ci: tuple[float, float],
                 substitution_grid=(0.0, 0.1, 0.25, 0.5)) -> pd.DataFrame:
    rows = []
    for s in substitution_grid:
        new = max(baseline_monthly - s * places_per_month, 0.0)
        ratio = new / baseline_monthly if baseline_monthly > 0 else 1.0
        rows.append({
            "substitution_share_ASSUMED": s, "legal_places_per_month": places_per_month,
            "irregular_baseline": baseline_monthly, "irregular_scenario": new,
            "deaths_baseline": deaths_monthly,
            "deaths_scenario": deaths_monthly * ratio ** elasticity,
            "deaths_scenario_low": deaths_monthly * ratio ** max(elasticity_ci),
            "deaths_scenario_high": deaths_monthly * ratio ** min(elasticity_ci),
        })
    return pd.DataFrame(rows)


def default_scenarios(models: dict, panel: pd.DataFrame, h4: dict) -> dict:
    """Scenario set written into every report (same settings every run, so runs are comparable)."""
    shocks = []
    for c in panel["corridor"].unique():
        for drv, val in (("conflict", 0.5), ("conflict", 2.0), ("gdp_pc_growth", 2.0), ("inflation", -10.0)):
            shocks.append(driver_shock(models, c, drv, val))
    shocks = pd.concat(shocks, ignore_index=True) if shocks else pd.DataFrame()
    legal = []
    e = h4.get("elasticity", np.nan)
    ci = tuple(h4.get("ci95", [np.nan, np.nan]))
    if np.isfinite(e):
        for c, p in panel.groupby("corridor"):
            recent = p.dropna(subset=["crossings"]).tail(12)
            if recent.empty:
                continue
            base, deaths = recent["crossings"].mean(), recent["dead_missing"].mean()
            if not np.isfinite(deaths):
                continue
            t = legal_routes(base, deaths, 0.2 * base, e, ci)  # legal places = 20% of recent monthly flow
            t.insert(0, "corridor", c)
            legal.append(t)
    return {"driver_shocks": shocks, "legal_routes": pd.concat(legal, ignore_index=True) if legal else pd.DataFrame()}
