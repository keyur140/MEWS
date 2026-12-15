# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""The five study-2 tests. G1 (main) alone at 5%; G2 to G5 one Holm family. Uses the study-1 test functions.

Input: a score table (one row per model, route, forecast month, horizon) as made by mews.evaluate.score
(back-test) or live_global.test_table (registered live test).
Loss for G1 to G4: log(1 + WIS) per route and month, averaged over routes for each forecast month, then a
one-sided Diebold-Mariano test with the Harvey-Leybourne-Newbold correction.
G5: the share of outcomes inside the published 80% range, tested for being inside 70% to 90% (two one-sided tests).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from mews import stats_tests as st


def _panel(sc, model, bench, h, routes, col="swis"):
    key = ["corridor", "origin"]
    a = sc[(sc.model == model) & (sc.h == h) & sc.corridor.isin(routes)][key + [col]]
    b = sc[(sc.model == bench) & (sc.h == h) & sc.corridor.isin(routes)][key + [col]]
    m = a.merge(b, on=key, suffixes=("_m", "_b")).dropna()
    frames = [(g["origin"].to_numpy(), g[col + "_m"].to_numpy(), g[col + "_b"].to_numpy()) for _, g in m.groupby("corridor")]
    return st.panel_diff(frames) if frames else (np.array([]), np.array([]), np.array([]))


def _dm(sc, model, bench, h, routes, block, B, seed):
    lm, lb, _ = _panel(sc, model, bench, h, routes)
    r = st.dm_hln(lm, lb, h, "less")
    if len(lm) >= 10:
        r["ci95_mean_diff"] = st.bootstrap_mean_ci(lm - lb, block, B, seed)
    r.update(model=model, benchmark=bench, routes=sorted(routes))
    return r


def coverage_test(sc, model, h, routes, lo=0.70, hi=0.90) -> dict:
    s = sc[(sc.model == model) & (sc.h == h) & sc.corridor.isin(routes)].dropna(subset=["cov80"])
    c = s.groupby("origin")["cov80"].mean().sort_index().to_numpy()
    n = len(c)
    if n < 10:
        return {"n": n, "p": np.nan, "coverage": float(np.mean(c)) if n else np.nan, "note": "fewer than 10 forecast months"}
    se = np.sqrt(st._lrv(c, max(h - 1, 0)) / n)
    if se <= 0:  # no variation at all: decided by where the mean is
        p = 0.0 if lo < c.mean() < hi else 1.0
    else:
        p = max(stats.t.sf((c.mean() - lo) / se, n - 1), stats.t.cdf((c.mean() - hi) / se, n - 1))
    return {"n": n, "p": float(p), "coverage": float(c.mean()), "lo": lo, "hi": hi, "model": model, "routes": sorted(routes)}


def run(sc: pd.DataFrame, primary: str, h: int, scored_routes: list[str], short_routes: list[str],
        alpha: float = 0.05, block: int = 6, B: int = 2000, seed: int = 20261029, loss: str = "log_wis") -> dict:
    """G1 is the main question, tested alone at alpha. G2 to G5 form one Holm family at alpha.

    loss 'log_wis': log(1 + WIS) per route and month, averaged over routes for each forecast month (a typical
    forecast-error ratio; robust to the very different sizes of routes). 'swis': scaled WIS (as study 1)."""
    sc = sc.copy()
    if loss == "log_wis":
        sc["log_wis"] = np.log1p(sc["wis"])
    col = loss

    def dm(model, bench, routes):
        lm, lb, _ = _panel(sc, model, bench, h, routes, col)
        r = st.dm_hln(lm, lb, h, "less")
        if len(lm) >= 10:
            r["ci95_mean_diff"] = st.bootstrap_mean_ci(lm - lb, block, B, seed)
            if loss == "log_wis":
                r["typical_ratio_minus_1"] = float(np.exp(np.mean(lm - lb)) - 1)
        r.update(model=model, benchmark=bench, routes=sorted(routes), loss=loss)
        return r

    sig = "spill" if primary.endswith("spill") else "flat"
    g1 = dm(primary, "seasonal_naive", scored_routes)
    g1.update(p_holm=g1.get("p"), reject=bool(g1.get("p") is not None and not np.isnan(g1["p"]) and g1["p"] <= alpha),
              family="main (alone)")
    fam = {
        "G2_REGION_LEVEL": dm(f"gr_{sig}", f"g_{sig}", scored_routes),
        "G3_SIGNALS": dm("g_spill", "g_flat", scored_routes),
        "G4_BORROWING": dm(primary, "single", short_routes),
        "G5_HONEST_RANGES": coverage_test(sc, primary, h, scored_routes),
    }
    hm = st.holm({k: v.get("p", np.nan) for k, v in fam.items()}, alpha)
    for k in fam:
        fam[k].update(hm.get(k, {}), family="secondary (Holm, G2 to G5)")
    return {"G1_BEATS_BENCHMARK": g1, **fam}
