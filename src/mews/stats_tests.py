# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Statistical tests for confirmatory hypotheses.

- Diebold & Mariano (1995) test with the Harvey, Leybourne & Newbold (1997) small-sample correction.
- Panel version: cross-sectional mean of scaled loss differences, then DM-HLN.
- TOST equivalence (Schuirmann 1987) with HAC (Newey-West) variance.
- Moving-block bootstrap (Kunsch 1989) for confidence intervals.
- Holm (1979) step-down correction for the family of confirmatory tests.
"""
from __future__ import annotations

import numpy as np
from scipy import stats
from scipy.signal import lfilter


def _lrv(d: np.ndarray, lags: int) -> float:
    """Long-run variance of the mean of d (DM uses rectangular weights up to h-1; Bartlett if negative)."""
    n = len(d)
    dc = d - d.mean()
    gam = [np.dot(dc[k:], dc[: n - k]) / n for k in range(lags + 1)]
    v = gam[0] + 2 * sum(gam[1:])
    if v <= 0:
        v = gam[0] + 2 * sum((1 - k / (lags + 1)) * gam[k] for k in range(1, lags + 1))
    return max(v, 1e-300)


def dm_hln(loss_model: np.ndarray, loss_bench: np.ndarray, h: int, side: str = "less") -> dict:
    """H0: equal expected loss. side='less' tests whether the model's loss is lower."""
    d = np.asarray(loss_model, float) - np.asarray(loss_bench, float)
    d = d[~np.isnan(d)]
    n = len(d)
    if n < 10:
        return {"n": n, "stat": np.nan, "p": np.nan, "mean_diff": np.nan, "note": "fewer than 10 paired forecasts"}
    v = _lrv(d, max(h - 1, 0))
    dm = d.mean() / np.sqrt(v / n)
    k = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    stat = dm * k
    if side == "less":
        p = stats.t.cdf(stat, df=n - 1)
    elif side == "greater":
        p = stats.t.sf(stat, df=n - 1)
    else:
        p = 2 * stats.t.sf(abs(stat), df=n - 1)
    lb = np.asarray(loss_bench, float)
    bm = float(np.nanmean(lb)) if np.isfinite(lb).any() else np.nan
    return {"n": n, "stat": float(stat), "p": float(p), "mean_diff": float(d.mean()),
            "rel_change": float(d.mean() / bm) if bm else np.nan}


def panel_diff(frames: list[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """frames: list of (origin_index, scaled_loss_model, scaled_loss_bench) per corridor.

    Returns cross-sectional mean series (model, bench) aligned on origins, and the origins.
    """
    import pandas as pd
    parts = []
    for i, (o, lm, lb) in enumerate(frames):
        parts.append(pd.DataFrame({"origin": o, f"m{i}": lm, f"b{i}": lb}).set_index("origin"))
    df = pd.concat(parts, axis=1).sort_index()
    m = df.filter(like="m").mean(axis=1, skipna=True)
    b = df.filter(like="b").mean(axis=1, skipna=True)
    ok = m.notna() & b.notna()
    return m[ok].to_numpy(), b[ok].to_numpy(), m[ok].index.to_numpy()


def tost(loss_model: np.ndarray, loss_bench: np.ndarray, margin: float, h: int) -> dict:
    """Equivalence: |mean(model - bench) / mean(bench)| < margin."""
    lm, lb = np.asarray(loss_model, float), np.asarray(loss_bench, float)
    ok = ~(np.isnan(lm) | np.isnan(lb))
    lm, lb = lm[ok], lb[ok]
    n = len(lm)
    if n < 10:
        return {"n": n, "p": np.nan, "note": "fewer than 10 paired forecasts"}
    d = (lm - lb) / lb.mean()
    se = np.sqrt(_lrv(d, max(h - 1, 0)) / n)
    t_lo = (d.mean() + margin) / se
    t_hi = (d.mean() - margin) / se
    p = max(stats.t.sf(t_lo, n - 1), stats.t.cdf(t_hi, n - 1))
    return {"n": n, "p": float(p), "rel_change": float(d.mean()), "margin": margin}


def block_bootstrap_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    starts = rng.integers(0, max(n - block + 1, 1), size=int(np.ceil(n / block)))
    idx = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
    return np.minimum(idx, n - 1)


def bootstrap_mean_ci(d: np.ndarray, block: int, B: int, seed: int, level: float = 0.95) -> tuple[float, float]:
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    if len(d) < 2:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    means = np.array([d[block_bootstrap_indices(len(d), block, rng)].mean() for _ in range(B)])
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))


def holm(pvals: dict[str, float], alpha: float) -> dict[str, dict]:
    """Holm step-down. Tests with NaN p are 'not testable' and do not enter the family size."""
    valid = {k: v for k, v in pvals.items() if v is not None and not np.isnan(v)}
    m = len(valid)
    order = sorted(valid, key=valid.get)
    out, stop, running = {}, False, 0.0
    for i, k in enumerate(order):
        adj = min(1.0, max(running, (m - i) * valid[k]))
        running = adj
        reject = (not stop) and valid[k] <= alpha / (m - i)
        if not reject:
            stop = True
        out[k] = {"p": valid[k], "p_holm": adj, "reject": bool(reject)}
    for k in pvals:
        if k not in out:
            out[k] = {"p": None, "p_holm": None, "reject": False, "note": "not testable"}
    return out


def power_mde(d: np.ndarray, h: int, alpha: float, sims: int, seed: int, power: float = 0.8) -> dict:
    """Minimum detectable effect (as a share of benchmark loss) for a one-sided DM-HLN test.

    Simulates AR(1) loss differences with the observed length, spread and autocorrelation.
    """
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    n = len(d)
    if n < 20:
        return {"n": n, "mde": np.nan}
    rng = np.random.default_rng(seed)
    sd = d.std(ddof=1)
    rho = float(np.clip(np.corrcoef(d[1:], d[:-1])[0, 1], -0.95, 0.95))
    grid = np.linspace(0, 3 * sd, 31)
    for eff in grid[1:]:
        hits = 0
        for _ in range(sims):
            e = rng.normal(0, sd * np.sqrt(1 - rho ** 2), n)
            e[0] = rng.normal(0, sd)
            x = lfilter([1.0], [1.0, -rho], e)  # AR(1) with the observed autocorrelation
            hits += dm_hln(x - eff, np.zeros(n), h)["p"] < alpha
        if hits / sims >= power:
            return {"n": n, "rho": rho, "sd": float(sd), "mde_abs": float(eff)}
    return {"n": n, "rho": rho, "sd": float(sd), "mde_abs": float("inf")}
