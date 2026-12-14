# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""SYNTHETIC test data with a known structure, used ONLY to test that the pipeline works.

Nothing produced from synthetic data is a research result. Every run that uses it is labelled
SYNTHETIC in its folder name, manifest and every report page.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def make_tables(cfg, seed: int = 1, start="2009-01-01", end="2025-09-01") -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    months = pd.date_range(start, end, freq="MS")
    n = len(months)
    origins = sorted({o for c in cfg["corridors"].values() for o in c["origins"]} | set(cfg["origin_destination"]["origins"]))
    conflict = []
    lat = {}
    for o in origins:
        x = np.cumsum(rng.normal(0, 0.15, n)) + rng.normal(4, 1)
        lat[o] = x
        conflict.append(pd.DataFrame({"iso3": o, "month": months, "fatalities": np.round(np.expm1(np.clip(x, 0, 9)))}))
    conflict = pd.concat(conflict)
    years = np.arange(2000, 2026)
    wb = pd.DataFrame([{"iso3": o, "year": y, "gdp_pc_growth": rng.normal(2, 3), "unemployment": rng.uniform(3, 20),
                        "inflation": abs(rng.normal(8, 6)), "population": 1e7, "political_stability": rng.normal(-0.8, 0.5),
                        "rule_of_law": rng.normal(-0.6, 0.4)} for o in origins for y in years])
    food = pd.DataFrame({"month": months, "food_price_index": 100 + np.cumsum(rng.normal(0, 2, n))})
    targets, deaths, weather = [], [], []
    for cname, c in cfg["corridors"].items():
        moy = months.month.to_numpy()
        calm = np.clip(0.5 + 0.3 * np.sin(2 * np.pi * (moy - 3) / 12) + rng.normal(0, 0.1, n), 0, 1)
        wind = 35 - 20 * calm + rng.normal(0, 2, n)
        tmax = 15 + 10 * np.sin(2 * np.pi * (moy - 4) / 12) + rng.normal(0, 1.5, n)
        weather.append(pd.DataFrame({"corridor": cname, "month": months, "wind_mean": wind, "calm_share": calm,
                                     "gust_mean": wind * 1.5, "tmax_mean": tmax, "precip_sum": rng.gamma(2, 20, n)}))
        drive = np.mean([lat[o] for o in c["origins"]], axis=0)
        level = rng.uniform(6, 9) + 0.3 * (drive - drive.mean()) + 0.4 * np.sin(2 * np.pi * (moy - 5) / 12)
        if c["kind"] == "sea":
            level = level + 0.8 * (calm - 0.5)
        ar = np.zeros(n)
        for t in range(1, n):
            ar[t] = 0.8 * ar[t - 1] + rng.normal(0, 0.15)
        mu = np.exp(level + ar)
        y = rng.negative_binomial(20, 20 / (20 + mu))
        targets.append(pd.DataFrame({"corridor": cname, "month": months, "crossings": y}))
        dm = np.exp(-6.5 + 0.8 * np.log1p(y) + (0.3 * (0.5 - calm) if c["kind"] == "sea" else 0))
        deaths.append(pd.DataFrame({"corridor": cname, "month": months,
                                    "dead_missing": rng.negative_binomial(2, 2 / (2 + dm))}))
    od = []
    for o in cfg["origin_destination"]["origins"]:
        for dst in [d for d in cfg["origin_destination"]["destinations"] if d != "UK"][:5]:
            base = rng.uniform(3, 7) + 0.3 * (lat[o] - lat[o].mean())
            mu = np.exp(base + 0.2 * np.sin(2 * np.pi * months.month.to_numpy() / 12))
            od.append(pd.DataFrame({"origin": o, "destination": dst, "month": months,
                                    "applications": rng.negative_binomial(10, 10 / (10 + mu))}))
    permits = pd.DataFrame([{"origin": o, "destination": d, "year": y, "first_permits": int(rng.uniform(200, 20000))}
                            for o in cfg["origin_destination"]["origins"] for d in ("DE", "FR", "IT") for y in range(2010, 2025)])
    overstay = pd.DataFrame([{"fiscal_year": fy, "country": o, "visa_group": "B-1/B-2", "expected_departures": 10000,
                              "in_country_overstays": 0, "in_country_rate_pct": float(np.clip(rng.normal(2 + i % 5, 0.5), 0.1, 30))}
                             for i, o in enumerate(origins) for fy in range(2016, 2025)])
    return {"targets": pd.concat(targets), "deaths": pd.concat(deaths), "weather": pd.concat(weather),
            "conflict": conflict, "wb": wb, "food": food, "od_asylum": pd.concat(od), "permits": permits,
            "uk_asylum_year": pd.DataFrame(columns=["origin", "year", "applications"]), "overstay": overstay}
