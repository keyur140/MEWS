# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Model implementations with one interface:

    m.fit(train_design, panel, origin)   train on rows whose TARGET month <= origin
    m.predict(test_design) -> ndarray (n_rows, n_quantiles), counts, non-decreasing per row
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy import stats

from ..features import feature_columns

warnings.filterwarnings("ignore", category=RuntimeWarning)
try:  # convergence is recorded in each model's `info` instead of printed
    from statsmodels.tools.sm_exceptions import ConvergenceWarning, HessianInversionWarning
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    warnings.filterwarnings("ignore", category=HessianInversionWarning)
except ImportError:  # pragma: no cover
    pass


def _independent_columns(X: np.ndarray, tol: float = 1e-8) -> list[int]:
    """Indices of a linearly independent subset of columns (QR with column pivoting)."""
    from scipy.linalg import qr
    _, R, piv = qr(X, mode="economic", pivoting=True)
    diag = np.abs(np.diag(R))
    rank = int(np.sum(diag > tol * diag.max()))
    return sorted(piv[:rank].tolist())


def _monotone(q: np.ndarray) -> np.ndarray:
    return np.maximum(np.maximum.accumulate(np.clip(q, 0, None), axis=1), 0)


class Base:
    name = "base"

    def __init__(self, quantiles, seed=0, **kw):
        self.q = np.asarray(quantiles)
        self.seed = seed
        self.kw = kw
        self.info: dict = {}


class SeasonalNaive(Base):
    """Same calendar month last observed year; uncertainty from empirical log-ratio errors."""
    name = "seasonal_naive"

    def fit(self, d, panel=None, origin=None):
        r = np.log1p(d["y"]) - np.log1p(d["seasonal_ref"])
        self.err = {c: np.quantile(g.dropna(), self.q) if g.notna().sum() >= 12 else np.quantile(r.dropna(), self.q)
                    for c, g in r.groupby(d["corridor"])}
        self.err_all = np.quantile(r.dropna(), self.q)
        return self

    def predict(self, d):
        base = np.log1p(d["seasonal_ref"].to_numpy())[:, None]
        e = np.vstack([self.err.get(c, self.err_all) for c in d["corridor"]])
        return _monotone(np.expm1(base + e))


class Climatology(Base):
    """Floor of the model ladder: past values for the same calendar month (log scale quantiles).

    Uses only training targets. Every serious model must beat it.
    """
    name = "climatology"

    def fit(self, d, panel=None, origin=None):
        d = d.dropna(subset=["y"])
        ly = np.log1p(d["y"].to_numpy(float))
        moy = d["target_month"].dt.month.to_numpy()
        self.table, self.fallback = {}, {}
        for c in d["corridor"].unique():
            mc = (d["corridor"] == c).to_numpy()
            self.fallback[c] = np.quantile(ly[mc], self.q)
            for m in range(1, 13):
                v = ly[mc & (moy == m)]
                if len(v) >= 3:
                    self.table[(c, m)] = np.quantile(v, self.q)
        self.global_ = np.quantile(ly, self.q)
        return self

    def predict(self, d):
        rows = [self.table.get((c, m), self.fallback.get(c, self.global_))
                for c, m in zip(d["corridor"], d["target_month"].dt.month)]
        return _monotone(np.expm1(np.vstack(rows)))


class QRF(Base):
    """Quantile regression forest (Meinshausen 2006, JMLR 7): the conditional distribution is the
    training targets weighted by how often they share a leaf with the new point. Pooled across routes."""
    name = "qrf"

    def fit(self, d, panel=None, origin=None):
        from sklearn.ensemble import RandomForestRegressor
        d = d.dropna(subset=["y"])
        self.cols = feature_columns(d)
        self.levels = {c: i for i, c in enumerate(sorted(d["corridor"].unique()))}
        X = self._X(d, fit=True)
        self.ylog = np.log1p(d["y"].to_numpy(float))
        self.rf = RandomForestRegressor(n_estimators=self.kw.get("n_estimators", 300), min_samples_leaf=5,
                                        max_features=0.5, random_state=self.seed, n_jobs=1).fit(X, self.ylog)
        self.leaves = self.rf.apply(X)
        return self

    def _X(self, d, fit=False):
        X = d[self.cols].astype(float).copy()
        if fit:
            self.med = X.median()
        X = X.fillna(self.med).fillna(0.0)
        X["corridor_code"] = d["corridor"].map(self.levels).fillna(-1).astype(float)
        return X.to_numpy()

    def predict(self, d):
        L = self.rf.apply(self._X(d))
        n, T = self.leaves.shape
        W = np.zeros((len(d), n))
        for t in range(T):
            train_leaf = self.leaves[:, t]
            uniq, inv, cnt = np.unique(train_leaf, return_inverse=True, return_counts=True)
            pos = np.searchsorted(uniq, L[:, t])
            pos = np.clip(pos, 0, len(uniq) - 1)
            hit = uniq[pos] == L[:, t]
            # weight 1/leaf size for every training row in the same leaf as the new point
            same = (inv[None, :] == pos[:, None]) & hit[:, None]
            W += same / cnt[pos][:, None]
        W /= T
        order = np.argsort(self.ylog)
        ys, Ws = self.ylog[order], W[:, order]
        cw = np.cumsum(Ws, axis=1)
        cw /= np.maximum(cw[:, -1:], 1e-12)
        out = np.empty((len(d), len(self.q)))
        for j, a in enumerate(self.q):
            idx = (cw < a).sum(axis=1).clip(0, len(ys) - 1)
            out[:, j] = ys[idx]
        return _monotone(np.expm1(out))


class ETSModel(Base):
    """Damped-trend additive-seasonal exponential smoothing on log1p(crossings), per corridor.

    Refit at every forecast origin using data up to that origin only (fits are cached).
    """
    name = "ets"
    _cache: dict = {}

    def fit(self, d, panel, origin):
        self.panel = panel
        return self

    def _model(self, corridor, origin):
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        key = (corridor, pd.Timestamp(origin), id(self.panel))
        if key in self._cache:
            return self._cache[key]
        p = self.panel[self.panel["corridor"] == corridor]
        s = p[p["month"] <= origin].set_index("month")["crossings"].asfreq("MS")
        s = s.interpolate(limit=2).dropna()
        res = None
        if len(s) >= 36:
            try:
                m = ExponentialSmoothing(np.log1p(s), trend="add", damped_trend=True, seasonal="add",
                                         seasonal_periods=12, initialization_method="estimated").fit()
                res = (m, float(np.std(m.resid[12:], ddof=1)), s.index[-1])
            except Exception:  # noqa: BLE001
                res = None
        self._cache[key] = res
        return res

    def predict(self, d):
        out = np.full((len(d), len(self.q)), np.nan)
        z = stats.norm.ppf(self.q)
        for i, (c, o, tm) in enumerate(zip(d["corridor"], d["origin"], d["target_month"])):
            r = self._model(c, o)
            if r is None:
                continue
            m, sd, last = r
            h = (tm.year - last.year) * 12 + tm.month - last.month
            if h < 1:
                continue
            mu = float(m.forecast(h).iloc[-1])
            out[i] = np.expm1(mu + z * sd * np.sqrt(h))
        ok = ~np.isnan(out).any(axis=1)
        out[ok] = _monotone(out[ok])
        return out


class NBGLM(Base):
    """Pooled negative binomial regression with corridor effects; quantiles from the NB distribution."""
    name = "nb_glm"

    def _x(self, d, fit=False):
        cols = [c for c in self.cols if c in d]
        X = d[cols].astype(float)
        if fit:
            self.mu_, self.sd_ = X.mean(), X.std().replace(0, 1)
        X = ((X - self.mu_) / self.sd_).fillna(0.0)
        dummies = pd.get_dummies(d["corridor"]).reindex(columns=self.levels, fill_value=0).astype(float)
        return np.column_stack([np.ones(len(d)), X.to_numpy(), dummies.to_numpy()[:, 1:]])

    def fit(self, d, panel=None, origin=None):
        import statsmodels.api as sm
        d = d.dropna(subset=["y"])
        self.cols = feature_columns(d)
        if not self.kw.get("weather", True):
            self.cols = [c for c in self.cols if not c.startswith(("w_", "clim_"))]
        self.levels = sorted(d["corridor"].unique())
        self.cols = [c for c in self.cols if d[c].astype(float).std() > 1e-9]  # drop constant columns
        X = self._x(d, fit=True)
        self.keep = _independent_columns(X)  # drop exactly collinear columns
        X = X[:, self.keep]
        y = d["y"].to_numpy()
        res = sm.NegativeBinomial(y, X, loglike_method="nb2").fit(disp=0, maxiter=300, method="bfgs")
        self.params = res.params
        self.alpha = max(float(res.params[-1]), 1e-6)  # statsmodels NB2: last parameter is alpha
        self.beta = res.params[:-1]
        names = (["const"] + self.cols + [f"corridor_{c}" for c in self.levels[1:]])
        names = [names[i] for i in self.keep]
        self.info = {"converged": bool(res.mle_retvals.get("converged", False)), "alpha": self.alpha,
                     "coef_standardised": dict(zip(names, map(float, self.beta)))}
        return self

    def mean(self, d):
        return np.exp(np.clip(self._x(d)[:, self.keep] @ self.beta, -20, 20))

    def predict(self, d):
        mu = self.mean(d)
        n = 1.0 / self.alpha
        p = n / (n + mu)
        return _monotone(stats.nbinom.ppf(self.q[None, :], n, p[:, None]))


class BayesHNB(Base):
    """Bayesian hierarchical NB: driver effects partially pooled across corridors (PyMC).

    Used for driver inference with convergence checks (R-hat, ESS). Not part of the primary ensemble.
    """
    name = "bayes_hnb"

    def fit(self, d, panel=None, origin=None):
        import pymc as pm
        import arviz as az
        d = d.dropna(subset=["y"])
        cols = [c for c in feature_columns(d) if c in
                ("lag0", "log_seasonal_ref", "sin_m", "cos_m", "conflict", "conflict_d12", "gdp_pc_growth",
                 "inflation", "political_stability", "w_calm_share", "clim_calm_share")]
        self.cols = cols
        X = d[cols].astype(float)
        self.mu_, self.sd_ = X.mean(), X.std().replace(0, 1)
        Xs = ((X - self.mu_) / self.sd_).fillna(0.0).to_numpy()
        self.levels = sorted(d["corridor"].unique())
        cidx = d["corridor"].map({c: i for i, c in enumerate(self.levels)}).to_numpy()
        cfg = self.kw
        with pm.Model() as model:
            mu_b = pm.Normal("mu_b", 0, 1, shape=len(cols))
            tau = pm.HalfNormal("tau", 0.5, shape=len(cols))
            z = pm.Normal("z", 0, 1, shape=(len(self.levels), len(cols)))
            b = pm.Deterministic("b", mu_b + z * tau)
            a = pm.Normal("a", np.log(d["y"].mean() + 1), 2, shape=len(self.levels))
            log_alpha = pm.Normal("log_alpha", 2.0, 1.5, shape=len(self.levels))  # NB2 dispersion on log scale
            alpha = pm.Deterministic("alpha", pm.math.exp(log_alpha))
            eta = a[cidx] + (Xs * b[cidx]).sum(axis=1)
            pm.NegativeBinomial("obs", mu=pm.math.exp(pm.math.clip(eta, -20, 20)), alpha=alpha[cidx],
                                observed=d["y"].to_numpy())
            idata = pm.sample(draws=cfg.get("draws", 1000), tune=cfg.get("tune", 1000), chains=cfg.get("chains", 4),
                              target_accept=cfg.get("target_accept", 0.9), random_seed=self.seed,
                              progressbar=False, compute_convergence_checks=False)
        summ = az.summary(idata, var_names=["mu_b", "tau", "a", "log_alpha"])
        self.idata = idata
        self.info = {
            "rhat_max": float(summ["r_hat"].max()), "ess_bulk_min": float(summ["ess_bulk"].min()),
            "divergences": int(idata.sample_stats["diverging"].sum()),
            "converged": bool(summ["r_hat"].max() <= cfg.get("rhat_max", 1.01)
                              and summ["ess_bulk"].min() >= cfg.get("ess_min", 400)),
            "mu_b": dict(zip(cols, idata.posterior["mu_b"].mean(("chain", "draw")).values.tolist())),
            "mu_b_ci95": dict(zip(cols, np.quantile(idata.posterior["mu_b"].values.reshape(-1, len(cols)),
                                                     [0.025, 0.975], axis=0).T.tolist())),
        }
        post = idata.posterior
        self.a = post["a"].stack(s=("chain", "draw")).values
        self.b = post["b"].stack(s=("chain", "draw")).values
        self.al = post["alpha"].stack(s=("chain", "draw")).values
        return self

    def predict(self, d):
        rng = np.random.default_rng(self.seed)
        Xs = ((d[self.cols].astype(float) - self.mu_) / self.sd_).fillna(0.0).to_numpy()
        out = np.zeros((len(d), len(self.q)))
        ns = self.a.shape[-1]
        pick = rng.choice(ns, size=min(ns, 1000), replace=False)
        for i, c in enumerate(d["corridor"]):
            if c not in self.levels:
                out[i] = np.nan
                continue
            k = self.levels.index(c)
            eta = self.a[k, pick] + Xs[i] @ self.b[k][:, pick]
            mu = np.exp(np.clip(eta, -20, 20))
            n = self.al[k, pick]  # PyMC NB alpha is the shape: var = mu + mu^2 / alpha
            sims = rng.negative_binomial(n, n / (n + mu))
            out[i] = np.quantile(sims, self.q)
        return _monotone(out)


class LGBMQuantile(Base):
    """LightGBM quantile regression on log1p(target). pooled=True trains one model on all corridors."""
    name = "lgbm_quantile"

    def fit(self, d, panel=None, origin=None):
        import lightgbm as lgb
        d = d.dropna(subset=["y"])
        self.cols = feature_columns(d)
        if not self.kw.get("weather", True):
            self.cols = [c for c in self.cols if not c.startswith(("w_", "clim_"))]
        self.pooled = self.kw.get("pooled", True)
        params = dict(n_estimators=self.kw.get("n_estimators", 400), learning_rate=self.kw.get("learning_rate", 0.03),
                      num_leaves=self.kw.get("num_leaves", 15), min_child_samples=self.kw.get("min_child_samples", 10),
                      subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=self.seed,
                      verbose=-1, deterministic=True, force_row_wise=True, n_jobs=1)
        self.levels = {c: i for i, c in enumerate(sorted(d["corridor"].unique()))}
        groups = {"ALL": d} if self.pooled else dict(tuple(d.groupby("corridor")))
        self.models, self.cqr = {}, {}
        cal_months = self.kw.get("conformal_months", 24)
        for g, sub in groups.items():
            # Conformalized quantile regression (Romano, Patterson & Candes 2019): fit on the
            # earlier rows, widen or narrow each central interval using the latest `cal_months`
            # target months as a calibration set.
            cut = sub["target_month"].max() - pd.DateOffset(months=cal_months)
            fit_rows, cal_rows = sub[sub["target_month"] <= cut], sub[sub["target_month"] > cut]
            if len(fit_rows) < 40 or len(cal_rows) < 12:
                fit_rows, cal_rows = sub, sub.iloc[0:0]
            X = self._X(fit_rows)
            y = np.log1p(fit_rows["y"].to_numpy())
            self.models[g] = [lgb.LGBMRegressor(objective="quantile", alpha=float(a), **params).fit(X, y)
                              for a in self.q]
            self.cqr[g] = self._calibrate(g, cal_rows) if len(cal_rows) else {}
        return self

    def _raw(self, g, d):
        X = self._X(d)
        return np.sort(np.column_stack([m.predict(X) for m in self.models[g]]), axis=1)

    def _calibrate(self, g, cal):
        from ..metrics import interval_pairs
        Q = self._raw(g, cal)
        y = np.log1p(cal["y"].to_numpy())
        pairs, _ = interval_pairs(self.q)
        adj = {}
        n = len(y)
        for lo, hi, alpha in pairs:
            E = np.maximum(Q[:, lo] - y, y - Q[:, hi])
            level = min(1.0, np.ceil((n + 1) * (1 - alpha)) / n)
            adj[(lo, hi)] = float(np.quantile(E, level))
        return adj

    def _apply(self, g, Q):
        for (lo, hi), e in self.cqr.get(g, {}).items():
            Q[:, lo] -= e
            Q[:, hi] += e
        return np.sort(Q, axis=1)

    def _X(self, d):
        X = d[self.cols].astype(float).copy()
        if getattr(self, "pooled", True):
            X["corridor_code"] = d["corridor"].map(self.levels).astype(float)
        return X

    def predict(self, d):
        out = np.full((len(d), len(self.q)), np.nan)
        if self.pooled:
            out = self._apply("ALL", self._raw("ALL", d))
        else:
            for c, idx in d.groupby("corridor").indices.items():
                if c in self.models:
                    out[idx] = self._apply(c, self._raw(c, d.iloc[idx]))
        ok = ~np.isnan(out).any(axis=1)
        out[ok] = _monotone(np.expm1(out[ok]))
        return out

    def shap_importance(self, d) -> dict[str, float]:
        """Mean |SHAP| of the median model (LightGBM's built-in TreeSHAP)."""
        key = "ALL" if self.pooled else next(iter(self.models))
        med = self.models[key][list(self.q).index(0.5)]
        X = self._X(d.dropna(subset=["y"]))
        contrib = med.predict(X, pred_contrib=True)[:, :-1]
        return dict(zip(X.columns, np.abs(contrib).mean(0).tolist()))


class EnsembleModel(Base):
    """Equal-weight quantile average (Vincentization) of member models."""
    name = "ensemble"

    def __init__(self, quantiles, members, seed=0, **kw):
        super().__init__(quantiles, seed, **kw)
        self.members = members

    def fit(self, d, panel, origin):
        for m in self.members:
            m.fit(d, panel, origin)
        return self

    def predict_members(self, d) -> dict[str, np.ndarray]:
        return {m.name: m.predict(d) for m in self.members}

    def predict(self, d, member_preds: dict | None = None):
        preds = member_preds or self.predict_members(d)
        stack = np.stack(list(preds.values()))
        out = np.nanmean(stack, axis=0)
        ok = ~np.isnan(out).any(axis=1)
        out[ok] = _monotone(out[ok])
        return out


class Capped:
    """Safety cap (added in v0.2.1 after the first real-data run, chosen by the author).

    No forecast quantile may exceed `mult` x the highest monthly count seen for that route up to the
    forecast origin. It stops models that extrapolate a surge exponentially (seen with ETS and the
    count regression on 2015-2016 data). Only past data sets the cap, so it cannot leak the future.
    Every capped forecast is counted in `self.info` and written to the audit log.
    """

    def __init__(self, inner, mult: float):
        self.inner, self.mult, self.cap = inner, float(mult), {}
        self.name = inner.name
        self.q = inner.q
        self.info = {"n_capped": 0, "n_forecasts": 0}

    def __getattr__(self, attr):  # anything else (info tables, coefficients) comes from the model
        if attr == "inner":  # avoid recursion while unpickling
            raise AttributeError(attr)
        return getattr(self.inner, attr)

    def fit(self, d, panel=None, origin=None, *a, **kw):
        if panel is not None and origin is not None:
            hist = panel[(panel["month"] <= pd.Timestamp(origin)) & panel["crossings"].notna()]
            self.cap = (hist.groupby("corridor")["crossings"].max() * self.mult).to_dict()
        elif d is not None and "y" in d:  # models fitted on a design table only (scenarios, Bayes)
            self.cap = (d.dropna(subset=["y"]).groupby("corridor")["y"].max() * self.mult).to_dict()
        args = [x for x in (panel, origin) if x is not None]
        self.inner.fit(d, *args, *a, **kw)
        return self

    def _clip(self, d, Q):
        Q = np.asarray(Q, float)
        caps = d["corridor"].map(self.cap).to_numpy(float) if len(d) else np.array([])
        lim = np.where(np.isnan(caps), np.inf, caps)[:, None]
        over = (Q > lim).any(axis=1)
        n = int(np.nansum(over))
        self.info["n_capped"] += n
        self.info["n_forecasts"] += len(Q)
        if n:
            from .. import audit
            audit.record("forecast_capped", self.name, f"{n} of {len(Q)} forecasts above {self.mult:g}x past maximum",
                         n=n)
        return np.minimum(Q, lim)

    def predict_members(self, d):
        return {k: self._clip(d, v) for k, v in self.inner.predict_members(d).items()}

    def predict(self, d, *a, **kw):
        return self._clip(d, self.inner.predict(d, *a, **kw))


def build_model(name: str, cfg, seed: int):
    """Build a model; wraps it in the past-maximum safety cap unless the config sets it to null."""
    m = _build_raw(name, cfg, seed)
    mult = cfg["models"].get("forecast_cap_multiple")
    if mult:
        if isinstance(m, EnsembleModel):  # cap each member before averaging, so one cannot drag the mean
            m.members = [Capped(x, mult) for x in m.members]
        m = Capped(m, mult)
    return m


def _build_raw(name: str, cfg, seed: int):
    q = cfg["evaluation"]["quantiles"]
    mc = cfg["models"]
    lg = mc.get("lgbm_quantile", {})
    if name == "seasonal_naive":
        return SeasonalNaive(q, seed)
    if name == "climatology":
        return Climatology(q, seed)
    if name == "qrf":
        return QRF(q, seed, **mc.get("qrf", {}))
    if name == "ets":
        return ETSModel(q, seed)
    if name == "nb_glm":
        return NBGLM(q, seed)
    if name == "nb_glm_no_weather":
        return NBGLM(q, seed, weather=False)
    if name == "bayes_hnb":
        return BayesHNB(q, seed, **mc.get("bayes_hnb", {}))
    if name in ("lgbm_quantile", "lgbm_quantile_pooled"):
        return LGBMQuantile(q, seed, pooled=True, **lg)
    if name == "lgbm_quantile_single":
        return LGBMQuantile(q, seed, pooled=False, **lg)
    if name == "ensemble":
        return EnsembleModel(q, [ETSModel(q, seed), NBGLM(q, seed), LGBMQuantile(q, seed, pooled=True, **lg)], seed)
    if name == "ensemble_no_weather":
        return EnsembleModel(q, [ETSModel(q, seed), NBGLM(q, seed, weather=False),
                                 LGBMQuantile(q, seed, pooled=True, weather=False, **lg)], seed)
    raise KeyError(name)
