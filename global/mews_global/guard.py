# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Safety guard for published forecasts. Two rules, both using ONLY forecasts whose target month
was already observed when the new forecast is made (no look-ahead):

1. Skill gate. For each route and horizon: if the main model's past error (mean WIS) was worse than
   the simple seasonal benchmark's, publish the benchmark instead.
2. Range widening. If past 80% ranges of the published forecast were too narrow, stretch all
   quantiles around the median by the factor that would have covered 80% of past outcomes
   (split-conformal style; widen only, never narrow; capped).

All settings are fixed here in advance and are not tuned on results.

Tested on the 2014-2018 global exploratory run (2026-12-14): rule 2 brought 80% ranges close to 80%
without hurting 3-month accuracy and is ON by default. Rule 1 did not help (it made more route and
horizon cells worse than the benchmark, 14 against 9) and is OFF by default; it is kept for the record.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_HISTORY = 12      # resolved past forecasts needed before either rule can act
TARGET_COVERAGE = 0.8
MAX_WIDEN = 5.0
PRIMARY, BENCHMARK = "ensemble", "seasonal_naive"


def _wis(y, Q, quantiles):
    q = [round(float(x), 6) for x in quantiles]
    med = q.index(0.5)
    total = 0.5 * np.abs(y - Q[:, med])
    k = 0
    for i, lo in enumerate(q):
        hi = round(1 - lo, 6)
        if lo < 0.5 and hi in q:
            j, a = q.index(hi), 2 * lo
            total = total + (a / 2) * ((Q[:, j] - Q[:, i]) + (2 / a) * np.maximum(Q[:, i] - y, 0)
                                       + (2 / a) * np.maximum(y - Q[:, j], 0))
            k += 1
    return total / (k + 0.5)


def widen_factor(y, Q, quantiles, target=TARGET_COVERAGE, cap=MAX_WIDEN) -> float:
    """Factor (>=1) by which past ranges should have been stretched to cover `target` of outcomes."""
    q = [round(float(x), 6) for x in quantiles]
    lo, med, hi = q.index(round((1 - target) / 2, 6)), q.index(0.5), q.index(round(1 - (1 - target) / 2, 6))
    y = np.asarray(y, float)
    up = np.maximum(Q[:, hi] - Q[:, med], 1e-9)
    dn = np.maximum(Q[:, med] - Q[:, lo], 1e-9)
    r = np.where(y >= Q[:, med], (y - Q[:, med]) / up, (Q[:, med] - y) / dn)
    n = len(r)
    level = min(1.0, np.ceil((n + 1) * target) / n)
    return float(np.clip(np.quantile(r, level, method="higher"), 1.0, cap))


def apply_guard(fc: pd.DataFrame, quantiles, min_history=MIN_HISTORY, gate=False, widen=True) -> pd.DataFrame:
    """fc: backtest forecasts with columns corridor, h, model, origin, target_month, y, q<level>...
    Returns one 'guarded' forecast per (corridor, h, origin) with columns `source_model`, `widen`."""
    qcols = [f"q{q}" for q in quantiles]
    fc = fc[fc["model"].isin([PRIMARY, BENCHMARK])].copy()
    fc["wis"] = _wis(fc["y"].to_numpy(float), fc[qcols].to_numpy(float), quantiles)
    out = []
    for (c, h), g in fc.groupby(["corridor", "h"], sort=True):
        p = g[g["model"] == PRIMARY].sort_values("origin").reset_index(drop=True)
        b = g[g["model"] == BENCHMARK].sort_values("origin").reset_index(drop=True)
        if not p["origin"].equals(b["origin"]):
            raise ValueError(f"{c} h={h}: model and benchmark origins differ")
        pub: list[dict] = []
        for i in range(len(p)):
            t = p.at[i, "origin"]
            seen = (p["target_month"] <= t).to_numpy() & p["y"].notna().to_numpy()
            seen[i:] = False
            use = PRIMARY
            if gate and seen.sum() >= min_history and p.loc[seen, "wis"].mean() > b.loc[seen, "wis"].mean():
                use = BENCHMARK
            row = (p if use == PRIMARY else b).iloc[i].to_dict()
            f = 1.0
            past = [r for r in pub if r["target_month"] <= t and pd.notna(r["y"])]
            if widen and len(past) >= min_history:  # calibrate on what was actually published (before widening)
                f = widen_factor(np.array([r["y"] for r in past]),
                                 np.array([[r["_raw"][k] for k in qcols] for r in past]), quantiles)
            row["_raw"] = {k: row[k] for k in qcols}
            med = row["q0.5"]
            for k in qcols:
                row[k] = max(0.0, med + f * (row[k] - med))
            row.update({"source_model": use, "widen": f, "model": "guarded"})
            pub.append(row)
        out.extend(pub)
    d = pd.DataFrame(out).drop(columns=["_raw", "wis"])
    d["wis"] = _wis(d["y"].to_numpy(float), d[qcols].to_numpy(float), quantiles)
    return d


def summarise(fc: pd.DataFrame, guarded: pd.DataFrame, quantiles) -> pd.DataFrame:
    qcols = [f"q{q}" for q in quantiles]
    base = fc[fc["model"].isin([PRIMARY, BENCHMARK])].copy()
    base["wis"] = _wis(base["y"].to_numpy(float), base[qcols].to_numpy(float), quantiles)
    allf = pd.concat([base, guarded], ignore_index=True).dropna(subset=["y"])
    allf["cov80"] = ((allf["y"] >= allf["q0.1"]) & (allf["y"] <= allf["q0.9"])).astype(float)
    allf["cov95"] = ((allf["y"] >= allf["q0.025"]) & (allf["y"] <= allf["q0.975"])).astype(float)
    s = allf.groupby(["corridor", "h", "model"]).agg(n=("wis", "size"), wis=("wis", "mean"),
                                                     cov80=("cov80", "mean"), cov95=("cov95", "mean")).reset_index()
    w = s.pivot(index=["corridor", "h"], columns="model", values=["wis", "cov80", "cov95"])
    r = pd.DataFrame({
        "skill_model": 1 - w[("wis", PRIMARY)] / w[("wis", BENCHMARK)],
        "skill_guarded": 1 - w[("wis", "guarded")] / w[("wis", BENCHMARK)],
        "cov80_model": w[("cov80", PRIMARY)], "cov80_guarded": w[("cov80", "guarded")],
        "cov95_model": w[("cov95", PRIMARY)], "cov95_guarded": w[("cov95", "guarded")]}).reset_index()
    g = guarded.groupby(["corridor", "h"]).agg(share_benchmark=("source_model", lambda x: float((x == BENCHMARK).mean())),
                                               mean_widen=("widen", "mean")).reset_index()
    return r.merge(g, on=["corridor", "h"])
