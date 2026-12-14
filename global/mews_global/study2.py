# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Study-2 forecasting models, built from the unchanged study-1 model code (src/mews).

Variants produced for every forecast (all are sealed, so every comparison is prospective):
  seasonal_naive  benchmark (same month, latest observed year)
  g_flat          study-1 ensemble trained on all routes together, study-1 features only
  g_spill         the same with the spillover and shock signals added (seen by the LightGBM member only)
  reg_flat        the g_flat recipe trained only on the routes of the route's model region
  reg_spill       the g_spill recipe trained only on the routes of the route's model region
  gr_flat         equal-weight quantile average of g_flat and reg_flat   (worldwide + region level)
  gr_spill        equal-weight quantile average of g_spill and reg_spill (worldwide + region level + signals)
  single          the g_flat recipe trained on the route alone (seasonal_naive where the route is too short)
Where a route has no regional model, the worldwide model stands in for it. The primary model is named
in global/config/study2.yaml (`primary_model`).

Every feature at forecast month t uses data up to and including t only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from mews.features import design
from mews.models import build_model
from mews.models.core import Capped, EnsembleModel, ETSModel, LGBMQuantile, NBGLM, _monotone

from . import registry
from .shocks import shock_features, shock_table
from .spillover import spillover_features

VARIANTS = ["seasonal_naive", "g_flat", "g_spill", "reg_flat", "reg_spill", "gr_flat", "gr_spill", "single"]
SP = "sp_"


def settings() -> dict:
    return registry.load("study2")


def region_of(st: dict) -> dict[str, str]:
    return {r: reg for reg, rs in st["model_regions"].items() for r in rs}


def signal_table(panel: pd.DataFrame, st: dict) -> pd.DataFrame:
    """Spillover and shock signals per (corridor, month); every column starts with 'sp_'."""
    routes = registry.load("routes")["routes"]
    graph = registry.neighbour_graph(routes)
    inpanel = sorted(panel["corridor"].unique())
    sp = spillover_features(panel.rename(columns={"corridor": "route", "crossings": "y"})[["route", "month", "y"]], graph)
    tab = shock_table(registry.load("policy_shocks")["shocks"], inpanel)
    out = []
    for r, g in sp.groupby("route"):
        g = g.sort_values("month").reset_index(drop=True)
        sf = shock_features(pd.DatetimeIndex(g["month"]), r, tab, {n for n in graph.get(r, set()) if n in inpanel},
                            st["shock_half_life_months"]).reset_index(drop=True)
        keep = sf[["own_close_recent", "own_open_recent", "own_push_recent", "nbr_close_active", "nbr_close_recent"]]
        out.append(pd.concat([g, keep], axis=1))
    s = pd.concat(out, ignore_index=True).rename(columns={"route": "corridor", "month": "origin"})
    return s.rename(columns={c: SP + c for c in s.columns if c not in ("corridor", "origin")})


def design2(panel: pd.DataFrame, h: int, cfg: dict, st: dict) -> pd.DataFrame:
    d = design(panel, h, cfg["evaluation"]["surge_quantile"], weather=True)
    return d.merge(signal_table(panel, st), on=["corridor", "origin"], how="left")


def _flat(d: pd.DataFrame) -> pd.DataFrame:
    return d[[c for c in d.columns if not c.startswith(SP)]]


class _FlatFed:
    """Gives a model the study-1 features only (hides the 'sp_' signal columns from it)."""

    def __init__(self, inner):
        self.inner, self.name = inner, inner.name

    def __getattr__(self, attr):
        if attr == "inner":
            raise AttributeError(attr)
        return getattr(self.inner, attr)

    def fit(self, d, panel=None, origin=None):
        self.inner.fit(_flat(d), panel, origin)
        return self

    def predict(self, d):
        return self.inner.predict(_flat(d))


def _ensemble_signals_in_trees(cfg, seed):
    """Study-1 ensemble (ETS, count regression, LightGBM) where only LightGBM sees the signal columns.
    Same 3x past-maximum safety cap as study 1, on each member and on the average."""
    q, mult = cfg["evaluation"]["quantiles"], cfg["models"].get("forecast_cap_multiple")
    members = [ETSModel(q, seed), _FlatFed(NBGLM(q, seed)), LGBMQuantile(q, seed, pooled=True, **cfg["models"].get("lgbm_quantile", {}))]
    if mult:
        members = [Capped(m, mult) for m in members]
    m = EnsembleModel(q, members, seed)
    return Capped(m, mult) if mult else m


def _fit_predict(name, train, test, panel_T, T, cfg, seed, log, what):
    Q = np.full((len(test), len(cfg["evaluation"]["quantiles"])), np.nan)
    if test.empty:
        return Q
    try:
        m = _ensemble_signals_in_trees(cfg, seed) if name == "ensemble_signals" else build_model(name, cfg, seed)
        m.fit(train, panel_T[panel_T["corridor"].isin(set(train["corridor"]))], T)
        Q = np.asarray(m.predict(test), float)
    except Exception as exc:  # noqa: BLE001  (recorded; the variant is then missing for these rows)
        log(f"  [warn] {what} T={T:%Y-%m}: {type(exc).__name__}: {exc}")
    return Q


def forecast_variants(train: pd.DataFrame, test: pd.DataFrame, panel_T: pd.DataFrame, T: pd.Timestamp,
                      cfg: dict, st: dict, seed: int, log=print) -> dict[str, np.ndarray]:
    """train/test are design2 tables (train: target month <= T). Returns variant -> (rows, quantiles)."""
    reg = region_of(st)
    nmin = st["min_rows_group"]
    test = test.reset_index(drop=True)
    out = {"seasonal_naive": _fit_predict("seasonal_naive", train, test, panel_T, T, cfg, seed, log, "seasonal_naive"),
           "g_flat": _fit_predict("ensemble", _flat(train), _flat(test), panel_T, T, cfg, seed, log, "g_flat"),
           "g_spill": _fit_predict("ensemble_signals", train, test, panel_T, T, cfg, seed, log, "g_spill")}
    nq = out["g_spill"].shape[1]
    reg_flat, reg_spill, single = (np.full((len(test), nq), np.nan) for _ in range(3))
    tr_reg, te_reg = train["corridor"].map(reg), test["corridor"].map(reg)
    for g in sorted(set(te_reg.dropna())):
        tr, te = train[tr_reg == g], test[te_reg == g]
        if len(tr) >= nmin and tr["corridor"].nunique() >= 2:
            reg_flat[te.index] = _fit_predict("ensemble", _flat(tr), _flat(te), panel_T, T, cfg, seed, log, f"reg_flat {g}")
            reg_spill[te.index] = _fit_predict("ensemble_signals", tr, te, panel_T, T, cfg, seed, log, f"reg_spill {g}")
    for c in sorted(test["corridor"].unique()):
        tr, te = train[train["corridor"] == c], test[test["corridor"] == c]
        if len(tr) >= nmin:
            single[te.index] = _fit_predict("ensemble", _flat(tr), _flat(te), panel_T, T, cfg, seed, log, f"single {c}")
    miss = np.isnan(single).any(axis=1)
    single[miss] = out["seasonal_naive"][miss]

    def blend(world, regional):
        regional = np.where(np.isnan(regional).any(axis=1)[:, None], world, regional)
        q = (world + regional) / 2.0
        ok = ~np.isnan(q).any(axis=1)
        q[ok] = _monotone(q[ok])
        return q

    out.update(reg_flat=reg_flat, reg_spill=reg_spill, gr_flat=blend(out["g_flat"], reg_flat),
               gr_spill=blend(out["g_spill"], reg_spill), single=single)
    return out


def backtest(panel: pd.DataFrame, cfg: dict, st: dict, eval_from, eval_to, seed: int, log=print) -> pd.DataFrame:
    """Rolling-origin test with the same rules as study 1 (train only on targets observed by the refit month)."""
    ev, qs, rows = cfg["evaluation"], cfg["evaluation"]["quantiles"], []
    for h in st["horizons"]:
        d = design2(panel, h, cfg, st)
        origins = sorted(o for o in d["origin"].unique() if eval_from <= pd.Timestamp(o) + pd.DateOffset(months=h) <= eval_to)
        for j in range(0, len(origins), ev["refit_every_months"]):
            T = pd.Timestamp(origins[j])
            block = origins[j:j + ev["refit_every_months"]]
            train = d[(d["target_month"] <= T) & d["y"].notna()]
            test = d[d["origin"].isin(block) & d["y"].notna()].reset_index(drop=True)
            if len(train) < 60 or test.empty:
                continue
            assert (train["target_month"] <= T).all() and not (test["origin"] < T).any(), "future-data guard"
            for name, Q in forecast_variants(train, test, panel[panel["month"] <= T], T, cfg, st, seed, log).items():
                df = test[["corridor", "kind", "origin", "target_month", "y", "surge_thr"]].copy()
                df["model"], df["h"], df["refit_origin"] = name, h, T
                df[[f"q{q}" for q in qs]] = Q
                rows.append(df)
        log(f"[study2 backtest] h={h}: {len(origins)} forecast months done")
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def issue_forecasts(panel: pd.DataFrame, cfg: dict, st: dict, seed: int, max_age_months: int = 6, log=print) -> pd.DataFrame:
    """Live forecasts: for each route, from its newest observed month, every variant and horizon.

    Models are trained on every forecast whose target month is already observed. A route whose newest
    observed month is more than `max_age_months` older than the newest month in the panel is skipped
    (recorded by its absence; the caller lists skipped routes).
    """
    qs, rows = cfg["evaluation"]["quantiles"], []
    obs = panel.dropna(subset=["crossings"])
    newest = obs.groupby("corridor")["month"].max()
    T = newest.max()
    fresh = newest[newest >= T - pd.DateOffset(months=max_age_months)]
    for h in list(st["horizons"]) + list(st.get("outlook_horizons", [])):
        d = design2(panel, h, cfg, st)
        train = d[d["y"].notna() & (d["target_month"] <= T)]
        test = d[d["corridor"].isin(fresh.index) & (d["origin"] == d["corridor"].map(fresh))].reset_index(drop=True)
        if test.empty or len(train) < 60:
            continue
        assert test["y"].isna().all(), "a live forecast target is already observed"
        for name, Q in forecast_variants(train, test, panel[panel["month"] <= T], T, cfg, st, seed, log).items():
            df = test[["corridor", "kind", "origin", "target_month"]].copy()
            df["model"], df["h"] = name, h
            df[[f"q{q}" for q in qs]] = Q
            rows.append(df)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
