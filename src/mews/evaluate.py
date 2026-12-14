# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Rolling-origin (expanding window) evaluation.

At each refit origin T, models are trained only on rows whose TARGET month is <= T, then
forecast every origin o in [T, T + refit_every). Forecasts made from origin o use features
known at o. This is a strict pseudo-out-of-sample design: no future value is ever used.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import audit, metrics
from .features import design
from .models import build_model

# Model ladder (see docs/model_cards): floor -> classic -> simple ML -> second ML family -> strongest -> ensemble
BACKTEST_MODELS = ["climatology", "seasonal_naive", "qrf", "ensemble", "ensemble_no_weather", "lgbm_quantile_single"]
LADDER = [("R", "climatology", "Floor", "Everything must beat it"),
          ("A", "seasonal_naive", "Classic benchmark (confirmatory H1)", "The standard published benchmark"),
          ("A2", "ets", "Classic statistical model", "Robust exponential smoothing"),
          ("B1", "nb_glm", "Simple, explainable", "Count regression with readable coefficients"),
          ("B2", "qrf", "Second machine-learning family", "Checks the result is not one model's luck"),
          ("B", "lgbm_quantile", "Strongest standard baseline", "Gradient boosting with calibrated intervals"),
          ("E", "ensemble", "Primary model (confirmatory)", "Average of A2, B1 and B")]


def backtest(panel: pd.DataFrame, cfg, eval_from: pd.Timestamp, eval_to: pd.Timestamp,
             horizons: list[int], seed: int, log=print) -> pd.DataFrame:
    ev = cfg["evaluation"]
    qs = ev["quantiles"]
    k = ev["refit_every_months"]
    rows = []
    for h in horizons:
        dW = design(panel, h, ev["surge_quantile"], weather=True)
        origins = sorted(o for o in dW["origin"].unique()
                         if pd.Timestamp(o) + pd.DateOffset(months=h) >= eval_from
                         and pd.Timestamp(o) + pd.DateOffset(months=h) <= eval_to)
        if not origins:
            continue
        t0 = time.time()
        for j in range(0, len(origins), k):
            T = pd.Timestamp(origins[j])
            block = origins[j:j + k]
            train = dW[(dW["target_month"] <= T) & dW["y"].notna()]
            test = dW[dW["origin"].isin(block) & dW["y"].notna()]
            if len(train) < 60 or test.empty:
                continue
            # Guard: training targets must be observed by the refit origin; test origins must not precede it.
            if not (train["target_month"] <= T).all() or (test["origin"] < T).any():
                audit.record("leakage_guard", "backtest", f"h={h} T={T:%Y-%m}", passed=False)
                raise RuntimeError(f"leakage guard failed at h={h}, T={T:%Y-%m}")
            preds = {}
            for name in BACKTEST_MODELS:
                m = build_model(name, cfg, seed)
                try:
                    m.fit(train, panel[panel["month"] <= T], T)
                except Exception as exc:  # noqa: BLE001
                    log(f"  [warn] {name} h={h} T={T:%Y-%m}: fit failed: {exc}")
                    audit.record("model_fit_failed", name, f"{type(exc).__name__}: {exc}", h=h, refit_origin=str(T.date()))
                    continue
                if name.startswith("ensemble"):
                    mem = m.predict_members(test)
                    preds[name] = m.predict(test, mem)
                    if name == "ensemble":
                        for mn, q in mem.items():
                            preds[mn] = q
                else:
                    preds[name] = m.predict(test)
            for name, Q in preds.items():
                df = test[["corridor", "kind", "origin", "target_month", "y", "surge_thr"]].copy()
                df["model"], df["h"], df["refit_origin"] = name, h, T
                df[[f"q{q}" for q in qs]] = Q
                rows.append(df)
        log(f"[backtest] h={h:2d}: {len(origins)} origins in {time.time() - t0:.0f}s")
    out = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    return out


def corridor_scales(panel: pd.DataFrame, first_origin: pd.Timestamp, m: int = 12) -> dict[str, float]:
    """MASE scale: mean |y_t - y_{t-12}| using data before the first evaluation origin
    (or the first 36 months when less history exists)."""
    out = {}
    for c, p in panel.groupby("corridor"):
        s = p.sort_values("month")
        pre = s[s["month"] < first_origin]["crossings"].to_numpy()
        if np.sum(~np.isnan(pre)) <= m + 12:
            pre = s["crossings"].to_numpy()[:36]
        out[c] = metrics.mase_scale(pre, m)
    return out


def score(fc: pd.DataFrame, cfg, scales: dict[str, float]) -> pd.DataFrame:
    qs = cfg["evaluation"]["quantiles"]
    Q = fc[[f"q{q}" for q in qs]].to_numpy(float)
    y = fc["y"].to_numpy(float)
    out = fc[["model", "corridor", "kind", "h", "origin", "target_month", "y", "surge_thr"]].copy()
    out["median"] = Q[:, qs.index(0.5)]
    out["wis"] = metrics.wis(y, Q, qs)
    out["ae"] = metrics.abs_error_median(y, Q, qs)
    sc = out["corridor"].map(scales).to_numpy(float)
    out["swis"] = out["wis"] / sc
    out["sae"] = out["ae"] / sc
    out["cov80"] = metrics.coverage(y, Q, qs, 0.8)
    out["cov95"] = metrics.coverage(y, Q, qs, 0.95)
    out["surge_p"] = metrics.exceed_prob(Q, qs, fc["surge_thr"].to_numpy(float))
    out["surge_event"] = (y > fc["surge_thr"].to_numpy(float)).astype(float)
    out["surge_brier"] = (out["surge_p"] - out["surge_event"]) ** 2
    bad = np.isnan(Q).any(axis=1)
    out.loc[bad, ["wis", "ae", "swis", "sae", "cov80", "cov95", "surge_p", "surge_brier"]] = np.nan
    return out


def summary_table(sc: pd.DataFrame) -> pd.DataFrame:
    g = sc.groupby(["corridor", "h", "model"])
    t = g.agg(n=("wis", "count"), wis=("wis", "mean"), mase=("sae", "mean"), cov80=("cov80", "mean"),
              cov95=("cov95", "mean"), surge_brier=("surge_brier", "mean")).reset_index()
    base = t[t["model"] == "seasonal_naive"].set_index(["corridor", "h"])["wis"]
    t["skill_vs_naive"] = 1 - t["wis"] / t.set_index(["corridor", "h"]).index.map(base).to_numpy()
    return t
