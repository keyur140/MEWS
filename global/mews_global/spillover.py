# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Spillover features: when one route closes or empties, people often move to a neighbouring route.

Input: a monthly panel with columns route, month, y (crossings). For route r at month t, using data up
to and including t only:
  nbr_logchange_k : mean change of log(1 + y) on neighbour routes over the last k months
  own_share       : r's share of crossings among r and its neighbours
  own_share_chg_3 : change of that share over the last 3 months
  nbr_drop_3      : 1 if the neighbours' total fell by more than half over the last 3 months
Neighbour routes come from routes.yaml (made symmetric). Missing neighbour data give NaN, never 0.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def spillover_features(panel: pd.DataFrame, graph: dict[str, set[str]], ks=(1, 3)) -> pd.DataFrame:
    w = panel.pivot_table(index="month", columns="route", values="y", aggfunc=lambda x: x.sum(min_count=1)).sort_index()
    w = w.asfreq("MS")
    lw = np.log1p(w)
    out = []
    for r in w.columns:
        nb = [n for n in graph.get(r, set()) if n in w.columns]
        f = pd.DataFrame(index=w.index)
        f["route"] = r
        if nb:
            for k in ks:
                f[f"nbr_logchange_{k}"] = (lw[nb] - lw[nb].shift(k)).mean(axis=1, skipna=False)
            tot_nb = w[nb].sum(axis=1, min_count=len(nb))
            share = w[r] / (w[r] + tot_nb)
            f["own_share"] = share
            f["own_share_chg_3"] = share - share.shift(3)
            f["nbr_drop_3"] = np.where(tot_nb.shift(3).notna() & tot_nb.notna(),
                                       (tot_nb < 0.5 * tot_nb.shift(3)).astype(float), np.nan)
        else:
            for c in [f"nbr_logchange_{k}" for k in ks] + ["own_share", "own_share_chg_3", "nbr_drop_3"]:
                f[c] = np.nan
        out.append(f.reset_index().rename(columns={"index": "month"}))
    return pd.concat(out, ignore_index=True)


def leakage_check(panel: pd.DataFrame, graph: dict[str, set[str]], cut: pd.Timestamp, seed: int = 20261029) -> bool:
    """True if changing every value after cut leaves all features at or before cut unchanged."""
    rng = np.random.default_rng(seed)
    p2 = panel.copy()
    late = p2.month > cut
    p2.loc[late, "y"] = p2.loc[late, "y"] * rng.uniform(0.1, 10, late.sum()) + 1
    a = spillover_features(panel, graph)
    b = spillover_features(p2, graph)
    a, b = a[a.month <= cut].reset_index(drop=True), b[b.month <= cut].reset_index(drop=True)
    return a.equals(b)
