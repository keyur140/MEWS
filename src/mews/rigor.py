# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Extra empirical checks reported in every run (secondary, never used for confirmatory claims).

- Model Confidence Set (Hansen, Lunde & Nason 2011, Econometrica 79(2)): the set of models that
  cannot be beaten at the 10% level, using the T_max statistic and a moving-block bootstrap.
- PIT calibration: probability integral transform values from the predictive quantiles; a
  well-calibrated forecaster gives a flat histogram. Chi-square on 10 bins is descriptive only
  (PIT values from overlapping horizons are dependent).
- Robustness: hypothesis tests re-computed (a) without COVID-19 months (Mar 2020 to Jun 2021),
  (b) dropping the first 12 evaluation months, (c) with the mean absolute error loss.
- Seed stability: the pooled LightGBM backtest at the primary horizon re-run with extra seeds.
"""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd
from scipy import stats

from . import evaluate, hypotheses
from .stats_tests import block_bootstrap_indices

COVID = (pd.Timestamp("2020-03-01"), pd.Timestamp("2021-06-01"))


def model_confidence_set(L: pd.DataFrame, alpha: float, B: int, block: int, seed: int) -> dict:
    """L: rows = time, columns = models (losses). Returns surviving models and elimination order."""
    L = L.dropna()
    models = list(L.columns)
    if len(L) < 20 or len(models) < 2:
        return {"mcs": models, "eliminated": [], "note": "too few observations"}
    rng = np.random.default_rng(seed)
    n = len(L)
    boot_idx = [block_bootstrap_indices(n, block, rng) for _ in range(B)]
    X = L.to_numpy(float)
    eliminated = []
    alive = list(range(len(models)))
    while len(alive) > 1:
        Xa = X[:, alive]
        dbar = Xa.mean(0) - Xa.mean()  # each model vs the average of alive models
        boots = np.array([Xa[ix].mean(0) - Xa[ix].mean() for ix in boot_idx])
        se = np.sqrt(((boots - dbar) ** 2).mean(0))
        t = dbar / np.where(se > 0, se, np.inf)
        tmax = t.max()
        tb = ((boots - dbar) / np.where(se > 0, se, np.inf)).max(1)
        p = float((tb >= tmax).mean())
        if p >= alpha:
            break
        worst = alive[int(np.argmax(t))]
        eliminated.append({"model": models[worst], "p": p})
        alive.remove(worst)
    return {"mcs": [models[i] for i in alive], "eliminated": eliminated, "alpha": alpha, "n": n}


def mcs_all(sc: pd.DataFrame, cfg) -> dict:
    h = cfg["evaluation"]["primary_horizon"]
    st = cfg["statistics"]
    out = {}
    s = sc[sc["h"] == h]
    for c, g in s.groupby("corridor"):
        L = g.pivot_table(index="origin", columns="model", values="swis")
        out[c] = model_confidence_set(L, 0.10, min(st["bootstrap_resamples"], 1000), st["bootstrap_block_length"],
                                      cfg["project"]["seed"])
    return out


def pit(fc: pd.DataFrame, cfg) -> pd.DataFrame:
    qs = np.asarray(cfg["evaluation"]["quantiles"])
    Q = fc[[f"q{q}" for q in cfg["evaluation"]["quantiles"]]].to_numpy(float)
    y = fc["y"].to_numpy(float)
    left, right = qs[0] / 2, 1 - (1 - qs[-1]) / 2
    vals = np.full(len(y), np.nan)
    for i in range(len(y)):
        if np.isnan(Q[i]).any():
            continue
        if y[i] < Q[i, 0]:
            vals[i] = left
        elif y[i] >= Q[i, -1]:
            vals[i] = right
        else:
            vals[i] = float(np.interp(y[i], Q[i], qs))
    out = fc[["model", "corridor", "h"]].copy()
    out["pit"] = vals
    return out


def pit_summary(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (m, h), g in p.dropna().groupby(["model", "h"]):
        counts, _ = np.histogram(g["pit"], bins=10, range=(0, 1))
        chi = stats.chisquare(counts) if counts.sum() >= 50 else None
        rows.append({"model": m, "h": h, "n": int(counts.sum()), **{f"bin{i}": int(c) for i, c in enumerate(counts)},
                     "chi2_descriptive": float(chi.statistic) if chi else np.nan,
                     "share_below_0.1": float((g["pit"] < 0.1).mean()), "share_above_0.9": float((g["pit"] > 0.9).mean())})
    return pd.DataFrame(rows)


def _rank_subset(rank: dict | None, keep) -> dict | None:
    if not rank or rank.get("scores") is None or rank["scores"].empty:
        return rank
    s = rank["scores"]
    return {**rank, "scores": s[keep(pd.to_datetime(s["origin"]))]}


def robustness(sc: pd.DataFrame, panel: pd.DataFrame, cfg, rank: dict | None = None) -> dict:
    """The whole 12-test family re-run under three variants (H5 uses the same month filters on decision months)."""
    out = {}
    tm = sc["target_month"]
    first_rank = None
    if rank and rank.get("scores") is not None and not rank["scores"].empty:
        first_rank = pd.to_datetime(rank["scores"]["origin"]).min()
    variants = {
        "without_covid_months": (sc[~tm.between(*COVID)],
                                 _rank_subset(rank, lambda o: ~((o + pd.DateOffset(months=6) >= COVID[0]) & (o <= COVID[1])))),
        "drop_first_12_eval_months": (sc[tm >= tm.min() + pd.DateOffset(months=12)],
                                      _rank_subset(rank, lambda o: o >= first_rank + pd.DateOffset(months=12))
                                      if first_rank is not None else rank),
    }
    for name, (sub, rsub) in variants.items():
        r = hypotheses.run_tests(sub, panel, _no_h4_boot(cfg), rank=rsub)
        out[name] = {"verdicts": {k: v["supported"] for k, v in r["verdicts"].items()},
                     "p_holm": {k: v.get("p_holm") for k, v in r["tests"].items()}}
    mae = sc.copy()
    mae["wis"], mae["swis"] = mae["ae"], mae["sae"]
    r = hypotheses.run_tests(mae, panel, _no_h4_boot(cfg), rank=rank)
    out["absolute_error_loss"] = {"verdicts": {k: v["supported"] for k, v in r["verdicts"].items()},
                                  "p_holm": {k: v.get("p_holm") for k, v in r["tests"].items()}}
    return out


def _no_h4_boot(cfg):
    c = copy.deepcopy(cfg)
    c["statistics"]["bootstrap_resamples"] = min(200, c["statistics"]["bootstrap_resamples"])
    return c


def seed_stability(panel, cfg, eval_from, eval_to, seed: int, reps: int, log=print) -> pd.DataFrame:
    """Re-run the backtest of the pooled LightGBM at the primary horizon with `reps` extra seeds."""
    h = cfg["evaluation"]["primary_horizon"]
    rows = []
    saved = evaluate.BACKTEST_MODELS
    try:
        evaluate.BACKTEST_MODELS = ["lgbm_quantile_pooled"]
        scales = evaluate.corridor_scales(panel, pd.Timestamp(cfg["evaluation"]["dev_first_target"] + "-01"))
        for k in range(1, reps + 1):
            fc = evaluate.backtest(panel, cfg, eval_from, eval_to, [h], seed + k, log)
            if fc.empty:
                continue
            s = evaluate.score(fc, cfg, scales)
            g = s.groupby("corridor")["wis"].mean().rename("wis").reset_index()
            g["seed"] = seed + k
            rows.append(g)
    finally:
        evaluate.BACKTEST_MODELS = saved
    if not rows:
        return pd.DataFrame()
    t = pd.concat(rows)
    return t.groupby("corridor")["wis"].agg(["mean", "std", "min", "max"]).assign(
        cv_pct=lambda x: 100 * x["std"] / x["mean"]).reset_index()


def forecastable_horizon(sc: pd.DataFrame, cfg, model: str = "ensemble", bench: str = "seasonal_naive") -> pd.DataFrame:
    """How far ahead does each route have proven skill?

    For every route and horizon: skill = 1 - sum(WIS model) / sum(WIS seasonal naive) over paired forecasts,
    with a moving-block bootstrap 95% interval (blocks of forecast origins). The forecastable horizon is the
    longest horizon h whose lower bound is above 0 at h and at every shorter horizon (0 = none proven).
    """
    stc = cfg["statistics"]
    B = min(stc["bootstrap_resamples"], 1000)
    rng = np.random.default_rng(cfg["project"]["seed"])
    rows = []
    for (c, h), g in sc[sc["model"].isin([model, bench])].groupby(["corridor", "h"]):
        w = g.pivot_table(index="origin", columns="model", values="wis").dropna()
        if model not in w or bench not in w or len(w) < 12:
            continue
        a, b = w[model].to_numpy(), w[bench].to_numpy()
        skill = 1 - a.sum() / b.sum()
        bs = []
        for _ in range(B):
            ix = block_bootstrap_indices(len(a), stc["bootstrap_block_length"], rng)
            bs.append(1 - a[ix].sum() / b[ix].sum())
        rows.append({"corridor": c, "h": int(h), "n": int(len(a)), "skill": float(skill),
                     "skill_lo95": float(np.quantile(bs, 0.025)), "skill_hi95": float(np.quantile(bs, 0.975))})
    t = pd.DataFrame(rows)
    if t.empty:
        return t
    fh = {}
    for c, g in t.sort_values("h").groupby("corridor"):
        best = 0
        for _, r in g.iterrows():
            if r["skill_lo95"] > 0:
                best = int(r["h"])
            else:
                break
        fh[c] = best
    t["forecastable_horizon"] = t["corridor"].map(fh)
    return t.sort_values(["corridor", "h"]).reset_index(drop=True)
