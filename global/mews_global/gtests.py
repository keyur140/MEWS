# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""The five study-2 tests. G1 (main) alone at 5%; the secondary family (G2 to G5 by default) with Holm.

Input: a score table (one row per model, route, forecast month, horizon) as made by mews.evaluate.score
(back-test) or live_global.test_table (registered live test).
Loss for G1 to G4: log(1 + WIS) per route and month, averaged over routes for each forecast month, then a
one-sided Diebold-Mariano test with the Harvey-Leybourne-Newbold correction (study-1 function).
G5 (settings g5_test): 'lower' = one-sided test that the mean share of outcomes inside the published 80% ranges
is above g5_low (the ranges are not overconfident); 'band' = two one-sided tests that it is above g5_low and
below g5_high. The band g5_low..g5_high and a bootstrap interval are always reported.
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


def coverage_test(sc, model, h, routes, lo=0.70, hi=0.90, mode="lower", block=6, B=2000, seed=20261029, aim=0.80) -> dict:
    s = sc[(sc.model == model) & (sc.h == h) & sc.corridor.isin(routes)].dropna(subset=["cov80"])
    c = s.groupby("origin")["cov80"].mean().sort_index().to_numpy()
    n = len(c)
    out = {"n": n, "coverage": float(np.mean(c)) if n else np.nan, "lo": lo, "hi": hi, "mode": mode, "model": model,
           "routes": sorted(routes)}
    if n < 10:
        return {**out, "p": np.nan, "note": "fewer than 10 forecast months"}
    m, se = c.mean(), np.sqrt(st._lrv(c, max(h - 1, 0)) / n)
    if se <= 0:  # no variation at all: decided by where the mean is
        p_lo, p_hi = (0.0 if m > lo else 1.0), (0.0 if m < hi else 1.0)
    else:
        p_lo, p_hi = float(stats.t.sf((m - lo) / se, n - 1)), float(stats.t.cdf((m - hi) / se, n - 1))
    return {**out, "p": p_lo if mode == "lower" else max(p_lo, p_hi), "p_above_lo": p_lo, "p_below_hi": p_hi,
            "inside_band": bool(lo <= m <= hi), "aim": aim, "reached_aim": bool(m >= aim),
            "ci95_coverage": st.bootstrap_mean_ci(c, block, B, seed)}


def run(sc: pd.DataFrame, primary: str, h: int, scored_routes: list[str], g4_routes: list[str],
        alpha: float = 0.05, block: int = 6, B: int = 2000, seed: int = 20261029, loss: str = "log_wis",
        family: tuple = ("G2", "G3", "G4", "G5"), g5_mode: str = "lower", g5_lo: float = 0.70, g5_hi: float = 0.90,
        g5_aim: float = 0.80) -> dict:
    """G1 is the main question, tested alone at alpha. G4 compares the primary model with the own-route model
    (`single`) on `g4_routes`. The tests named in `family` form one Holm family at alpha;
    a test left out of the family is still computed and marked exploratory.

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
    tests = {
        "G2_REGION_LEVEL": dm(f"gr_{sig}", f"g_{sig}", scored_routes),
        "G3_SIGNALS": dm("g_spill", "g_flat", scored_routes),
        "G4_BORROWING": dm(primary, "single", g4_routes),   # worldwide model against the routes' own models
        "G5_HONEST_RANGES": coverage_test(sc, primary, h, scored_routes, g5_lo, g5_hi, g5_mode, block, B, seed, g5_aim),
    }
    infam = [k for k in tests if k.split("_")[0] in family]
    hm = st.holm({k: tests[k].get("p", np.nan) for k in infam}, alpha)
    label = "secondary (Holm, " + ", ".join(k.split("_")[0] for k in infam) + ")"
    for k in tests:
        if k in infam:
            tests[k].update(hm.get(k, {}), family=label)
        else:
            tests[k].update(p_holm=None, reject=None, family="exploratory (not a registered test)")
    return {"G1_BEATS_BENCHMARK": g1, **tests}


def run_registered(sc: pd.DataFrame, st2: dict, scored_routes: list[str], short_routes: list[str], **kw) -> dict:
    """The tests exactly as fixed in global/config/study2.yaml."""
    g4 = scored_routes if st2["g4_routes"] == "scored" else short_routes
    return run(sc, st2["primary_model"], st2["primary_horizon"], scored_routes, g4,
               family=tuple(st2["secondary_family"]), g5_mode=st2["g5_test"], g5_lo=st2["g5_low"], g5_hi=st2["g5_high"],
               g5_aim=st2["g5_aim"], **kw)
