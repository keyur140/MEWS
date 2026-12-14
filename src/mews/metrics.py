# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Forecast scores.

WIS follows Bracher, Ray, Gneiting & Reich (2021), PLoS Comput Biol 17(2): e1008618.
MASE follows Hyndman & Koehler (2006), Int J Forecasting 22(4).
"""
from __future__ import annotations

import numpy as np


def interval_pairs(quantiles):
    q = list(np.round(quantiles, 6))
    pairs = []
    for lo in q:
        hi = round(1 - lo, 6)
        if lo < 0.5 and hi in q:
            pairs.append((q.index(lo), q.index(hi), 2 * lo))
    return pairs, q.index(0.5)


def wis(y: np.ndarray, Q: np.ndarray, quantiles) -> np.ndarray:
    """Weighted interval score per row. y: (n,), Q: (n, k) quantiles in the order of `quantiles`."""
    pairs, med = interval_pairs(quantiles)
    y = np.asarray(y, float)
    total = 0.5 * np.abs(y - Q[:, med])
    for i_lo, i_hi, alpha in pairs:
        lo, hi = Q[:, i_lo], Q[:, i_hi]
        score = (hi - lo) + (2 / alpha) * np.maximum(lo - y, 0) + (2 / alpha) * np.maximum(y - hi, 0)
        total = total + (alpha / 2) * score
    return total / (len(pairs) + 0.5)


def coverage(y, Q, quantiles, level: float) -> np.ndarray:
    q = list(np.round(quantiles, 6))
    lo, hi = q.index(round((1 - level) / 2, 6)), q.index(round(1 - (1 - level) / 2, 6))
    return ((y >= Q[:, lo]) & (y <= Q[:, hi])).astype(float)


def abs_error_median(y, Q, quantiles) -> np.ndarray:
    return np.abs(np.asarray(y, float) - Q[:, list(np.round(quantiles, 6)).index(0.5)])


def exceed_prob(Q: np.ndarray, quantiles, thr: np.ndarray) -> np.ndarray:
    """P(Y > thr) by linear interpolation of the predictive CDF between quantiles."""
    levels = np.asarray(quantiles)
    left, right = levels[0] / 2, 1 - (1 - levels[-1]) / 2
    out = np.empty(len(Q))
    for i in range(len(Q)):
        qs = Q[i]
        if np.isnan(thr[i]) or np.isnan(qs).any():
            out[i] = np.nan
            continue
        if thr[i] < qs[0]:
            F = left
        elif thr[i] >= qs[-1]:
            F = right
        else:
            F = float(np.interp(thr[i], qs, levels))
        out[i] = 1 - F
    return out


def surge_brier(y, Q, quantiles, thr) -> np.ndarray:
    p = exceed_prob(Q, quantiles, np.asarray(thr, float))
    event = (np.asarray(y, float) > np.asarray(thr, float)).astype(float)
    return (p - event) ** 2


def mase_scale(series: np.ndarray, m: int = 12) -> float:
    s = np.asarray(series, float)
    s = s[~np.isnan(s)]
    if len(s) <= m:
        return np.nan
    return float(np.mean(np.abs(s[m:] - s[:-m])))
