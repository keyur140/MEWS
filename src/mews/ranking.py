# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Early-warning ranking of origin -> destination pairs, with a model ladder (hypothesis H5).

Question asked at every decision month t: which pairs will have at least one month above their own surge
threshold in the next 6 months? The threshold is the 90th percentile of the pair's values up to t.

Relevance of a pair = number of the next 6 months above the threshold (0 to 6). Scores:
  NDCG@25 (primary; linear gain, as in scikit-learn), average precision and precision@10 (pair surges = 1).

Ladder (every rung sees exactly the same pairs and the same information):
  R   random order (mean of 20 seeded orders)              the floor
  A   recent 3-month level against the surge threshold    the classic hand method
  B1  logistic regression                                  simple, explainable
  B2  random forest                                        a second machine-learning family
  B   gradient boosting, self-tuned on past years only     the strongest standard baseline
  C   a local language model re-ranks B's top 25, seeing only computed facts, with every name, code,
      route, year and month hidden (confirmatory test H5, one test per model)

No future data: features at t use only data published by t (conflict and food lag 1 month; World Bank year Y
from July of Y + 1). Training rows at t have label windows that ended by t. Tuning for test year Y uses only
rows whose labels were known before Y. guards.leakage_audit re-checks this on the real data in every run.
"""
from __future__ import annotations

import itertools
import json
import math
import re

import numpy as np
import pandas as pd

from . import audit
from .guards import blinding_violations

FEATURES = ["lvl_thr", "g3", "d12", "lvl_z", "vol", "share_above", "dest_share", "origin_g3", "seasonal_uplift",
            "conflict_d12", "conflict_z", "inflation_z", "gdp_growth_z", "stability_z"]
RUNGS = [("R", "random", "Floor: random order", "Everything must beat it"),
         ("A", "persistence", "Classic: recent level against the surge threshold", "What an analyst would do by hand"),
         ("B1", "logit", "Logistic regression", "Simple and explainable"),
         ("B2", "forest", "Random forest", "A second machine-learning family"),
         ("B", "lgbm_rank", "Gradient boosting, self-tuned on past years", "Strongest standard baseline"),
         ("C", "llm_<model>", "Name-blinded AI re-rank of B's top 25", "Confirmatory test H5")]


# --------------------------------------------------------------------------- features and labels
def _wide(tables: dict, cfg) -> pd.DataFrame | None:
    od = tables.get("od_asylum")
    if od is None or od.empty:
        return None
    od = od[od["origin"].isin(cfg["origin_destination"]["origins"])].copy()
    if od.empty:
        return None
    od["month"] = pd.to_datetime(od["month"])
    od["pair"] = od["origin"] + ">" + od["destination"]
    g = od.groupby(["month", "pair"])["applications"].sum(min_count=1).unstack("pair").sort_index()
    idx = pd.date_range(g.index.min(), g.index.max(), freq="MS")
    return g.reindex(idx).astype(float)


def _by_origin(F: pd.DataFrame, cols: pd.Index) -> pd.DataFrame:
    """Broadcast an origin-level frame (months x origins) to pairs (months x pairs)."""
    origins = [c.split(">")[0] for c in cols]
    out = F.reindex(columns=sorted(set(origins)))
    return pd.DataFrame({c: out[o].to_numpy() if o in out else np.nan for c, o in zip(cols, origins)}, index=F.index)


def _nanmean(frames: list[pd.DataFrame]) -> pd.DataFrame:
    num = sum(f.fillna(0) for f in frames)
    cnt = sum(f.notna().astype(float) for f in frames)
    return num / cnt.where(cnt > 0)


def build(tables: dict, cfg, hide_from: pd.Timestamp | None = None) -> pd.DataFrame:
    """Long table: one row per (pair, decision month) that is eligible at that month."""
    rc = cfg["ranking"]
    Y = _wide(tables, cfg)
    if Y is None or Y.shape[1] == 0:
        return pd.DataFrame()
    if hide_from is not None:
        Y.loc[Y.index >= hide_from] = np.nan
    cols, idx = Y.columns, Y.index
    L = np.log1p(Y)
    thr = Y.expanding(min_periods=rc["min_history_months"]).quantile(cfg["evaluation"]["surge_quantile"])
    m3 = Y.rolling(3, min_periods=2).mean()
    f = {}
    f["lvl_thr"] = np.log1p(m3) - np.log1p(thr)
    f["g3"] = np.log1p(m3) - np.log1p(m3.shift(3))
    f["d12"] = np.log1p(m3) - np.log1p(m3.shift(12))
    mu, sd = L.rolling(36, min_periods=12).mean(), L.rolling(36, min_periods=12).std()
    f["lvl_z"] = (L - mu) / sd.where(sd > 0)
    f["vol"] = L.diff().rolling(12, min_periods=6).std()
    above = (Y > thr).astype(float).where(Y.notna() & thr.notna())
    f["share_above"] = above.rolling(12, min_periods=6).mean()
    origins = pd.Index([c.split(">")[0] for c in cols])
    OT = Y.T.groupby(origins).sum(min_count=1).T
    s12 = Y.rolling(12, min_periods=6).sum()
    f["dest_share"] = s12 / _by_origin(OT.rolling(12, min_periods=6).sum(), cols)
    om3 = OT.rolling(3, min_periods=2).mean()
    f["origin_g3"] = _by_origin(np.log1p(om3) - np.log1p(om3.shift(3)), cols)
    R6 = Y.rolling(6, min_periods=3).mean()
    # usual change from the last 6 months to the next 6 months in the 3 previous years (all values <= t - 6)
    f["seasonal_uplift"] = _nanmean([np.log1p(R6.shift(12 * k - 6)) - np.log1p(R6.shift(12 * k)) for k in (1, 2, 3)])
    # conflict at origin (published with a 1-month lag)
    cf = tables.get("conflict")
    if cf is not None and not cf.empty:
        c = cf.assign(month=pd.to_datetime(cf["month"])).groupby(["month", "iso3"])["fatalities"].sum().unstack()
        c = c.reindex(pd.date_range(c.index.min(), c.index.max(), freq="MS")).fillna(0.0)
        C = np.log1p(c).shift(1)
        C3 = C.rolling(3, min_periods=2).mean()
        csd = C.rolling(36, min_periods=12).std()
        f["conflict_d12"] = _by_origin((C3 - C3.shift(12)).reindex(idx), cols)
        f["conflict_z"] = _by_origin(((C3 - C.rolling(36, min_periods=12).mean()) / csd.where(csd > 0)).reindex(idx), cols)
    # World Bank indicators at origin: value of the latest usable year against the previous 5 years
    wb = tables.get("wb")
    usable = np.where(idx.month >= 7, idx.year - 1, idx.year - 2)
    for col, name in (("inflation", "inflation_z"), ("gdp_pc_growth", "gdp_growth_z"), ("political_stability", "stability_z")):
        if wb is None or wb.empty or col not in wb:
            continue
        W = wb.pivot_table(index="year", columns="iso3", values=col, aggfunc="mean")
        W = W.reindex(range(int(W.index.min()), int(W.index.max()) + 1))
        prev = W.shift(1).rolling(5, min_periods=3)
        Z = (W - prev.mean()) / prev.std().where(prev.std() > 0)
        Zm = Z.reindex(usable)
        Zm.index = idx
        f[name] = _by_origin(Zm, cols)
    for name in FEATURES:
        if name not in f:
            f[name] = pd.DataFrame(np.nan, index=idx, columns=cols)
    # labels (future) and eligibility (past only)
    wm = rc["window_months"]
    fut = [Y.shift(-j) for j in range(1, wm + 1)]
    n_obs_future = sum(x.notna().astype(int) for x in fut)
    rel = sum(((x > thr) & x.notna()).astype(float) for x in fut)
    rel = rel.where((n_obs_future >= rc["min_observed_future"]) & thr.notna())
    recent = Y.rolling(12, min_periods=1).sum()
    elig = (Y.notna().cumsum() >= rc["min_history_months"]) & thr.notna() & Y.notna() & (recent >= rc["min_recent_sum"])
    n, k = len(idx), len(cols)
    long = pd.DataFrame({"key": np.tile(np.asarray(cols), n), "origin": np.repeat(idx.to_numpy(), k)})
    for name in FEATURES:
        long[name] = f[name].reindex(index=idx, columns=cols).to_numpy().ravel()
    long["eligible"] = elig.to_numpy().ravel()
    long["label_rel"] = rel.to_numpy().ravel()
    long["label"] = (long["label_rel"] >= 1).astype(float).where(long["label_rel"].notna())
    long = long[long["eligible"]].drop(columns="eligible").reset_index(drop=True)
    long[["origin_iso3", "destination"]] = long["key"].str.split(">", expand=True)
    return long


def audit_builder(cfg):
    """Feature builder in the shape guards.leakage_audit expects (labels are excluded there)."""
    def ranking_features(tables):
        d = build(tables, cfg)
        return d.drop(columns=["origin_iso3", "destination"]) if not d.empty else d
    return ranking_features


# --------------------------------------------------------------------------- metrics (own implementation;
# verify.py recomputes them independently with scikit-learn)
def ndcg_at(rel_in_order: np.ndarray, k: int) -> float:
    r = np.asarray(rel_in_order, float)
    disc = 1.0 / np.log2(np.arange(2, min(k, len(r)) + 2))
    dcg = float(np.sum(r[:k] * disc[:len(r[:k])]))
    ideal = np.sort(r)[::-1][:k]
    idcg = float(np.sum(ideal * disc[:len(ideal)]))
    return dcg / idcg if idcg > 0 else np.nan


def average_precision(bin_in_order: np.ndarray) -> float:
    b = np.asarray(bin_in_order, float)
    if b.sum() == 0:
        return np.nan
    hits = np.cumsum(b)
    return float(np.sum((hits / np.arange(1, len(b) + 1)) * b) / b.sum())


def precision_at(bin_in_order: np.ndarray, k: int) -> float:
    b = np.asarray(bin_in_order, float)[:k]
    return float(b.mean()) if len(b) else np.nan


def order_by(score: np.ndarray, keys: np.ndarray) -> np.ndarray:
    """Positions sorted by score (high first); ties broken by pair name, so every order is deterministic."""
    s = np.where(np.isfinite(score), score, -np.inf)
    return np.lexsort((keys, -s))


def _metrics(cand: pd.DataFrame, order: np.ndarray, rc) -> dict:
    rel = cand["label_rel"].to_numpy()[order]
    b = (rel >= 1).astype(float)
    return {"ndcg": ndcg_at(rel, rc["top_k"]), "ap": average_precision(b), "p_at_k": precision_at(b, rc["precision_k"])}


# --------------------------------------------------------------------------- models
class _Prep:
    def __init__(self, X: pd.DataFrame):
        self.med = X.median()
        Z = X.fillna(self.med).fillna(0.0)
        self.mu, self.sd = Z.mean(), Z.std().replace(0, 1).fillna(1)

    def __call__(self, X: pd.DataFrame, scale: bool) -> np.ndarray:
        Z = X.fillna(self.med).fillna(0.0)
        return ((Z - self.mu) / self.sd).to_numpy() if scale else Z.to_numpy()


def _fit(kind: str, train: pd.DataFrame, cfg, seed: int, params: dict | None = None):
    rc = cfg["ranking"]
    X, y = train[FEATURES], train["label"].astype(int).to_numpy()
    if len(np.unique(y)) < 2:
        raise ValueError("training rows contain only one class")
    if kind == "logit":
        from sklearn.linear_model import LogisticRegression
        prep = _Prep(X)
        m = LogisticRegression(C=1.0, max_iter=5000).fit(prep(X, True), y)
        return lambda d: m.predict_proba(prep(d[FEATURES], True))[:, 1]
    if kind == "forest":
        from sklearn.ensemble import RandomForestClassifier
        prep = _Prep(X)
        m = RandomForestClassifier(n_estimators=rc["rf_n_estimators"], min_samples_leaf=5, max_features="sqrt",
                                   random_state=seed, n_jobs=1).fit(prep(X, False), y)
        return lambda d: m.predict_proba(prep(d[FEATURES], False))[:, 1]
    if kind == "lgbm_rank":
        import lightgbm as lgb
        p = params or _default_params(rc)
        m = lgb.LGBMClassifier(objective="binary", learning_rate=rc["lgbm_learning_rate"], subsample=1.0,
                               colsample_bytree=1.0, reg_lambda=1.0, random_state=seed, deterministic=True,
                               force_row_wise=True, n_jobs=1, verbose=-1, **p).fit(X, y)
        return lambda d: m.predict_proba(d[FEATURES])[:, 1]
    raise ValueError(kind)


def _grid(rc) -> list[dict]:
    g = rc["lgbm_grid"]
    return [dict(num_leaves=a, n_estimators=b, min_child_samples=c)
            for a, b, c in itertools.product(g["num_leaves"], g["n_estimators"], g["min_child_samples"])]


def _default_params(rc) -> dict:
    g = rc["lgbm_grid"]
    return dict(num_leaves=min(g["num_leaves"]), n_estimators=min(g["n_estimators"]),
                min_child_samples=max(g["min_child_samples"]))


def _months_between(a: pd.Timestamp, b: pd.Timestamp) -> int:
    return (b.year - a.year) * 12 + b.month - a.month


def _months_ok(rows: pd.DataFrame, months, rc) -> list[pd.Timestamp]:
    out = []
    for t in months:
        c = rows[(rows["origin"] == t) & rows["label_rel"].notna()]
        if len(c) >= rc["min_candidates"] and c["label_rel"].sum() > 0:
            out.append(pd.Timestamp(t))
    return out


def tune_lgbm(rows: pd.DataFrame, T_Y: pd.Timestamp, cfg, seed: int) -> dict:
    """Choose rung B's settings for test year Y using only rows whose labels were known before Y."""
    rc = cfg["ranking"]
    wm = rc["window_months"]
    off = pd.DateOffset
    inner = rows[(rows["origin"] <= T_Y - off(months=2 * wm + 12)) & rows["label"].notna()]
    months = sorted(rows.loc[(rows["origin"] > T_Y - off(months=wm + 12)) & (rows["origin"] <= T_Y - off(months=wm)),
                             "origin"].unique())
    val = _months_ok(rows, months, rc)
    if len(inner) < 300 or inner["label"].sum() < 20 or len(val) < 6:
        return {"params": _default_params(rc), "tuned": False, "note": "not enough past data: preset settings"}
    results = []
    for p in _grid(rc):
        try:
            f = _fit("lgbm_rank", inner, cfg, seed, p)
        except ValueError:
            continue
        sc = []
        for t in val:
            c = rows[(rows["origin"] == t) & rows["label_rel"].notna()].reset_index(drop=True)
            sc.append(_metrics(c, order_by(f(c), c["key"].to_numpy()), rc)["ndcg"])
        results.append({**p, "val_ndcg": float(np.nanmean(sc))})
    if not results:
        return {"params": _default_params(rc), "tuned": False, "note": "tuning fits failed: preset settings"}
    best = max(results, key=lambda r: (round(float(np.nan_to_num(r["val_ndcg"], nan=-1.0)), 12), -results.index(r)))
    return {"params": {k: best[k] for k in ("num_leaves", "n_estimators", "min_child_samples")}, "tuned": True,
            "val_months": len(val), "inner_rows": int(len(inner)), "grid": results}


# --------------------------------------------------------------------------- name-blinded AI re-ranking (rung C)
FACTS = [
    ("level_vs_surge_pct", "average of the last 3 months compared with this pair's own surge level, in % (positive = already above it)"),
    ("growth_3m_pct", "last 3 months compared with the 3 months before, in %"),
    ("change_12m_pct", "last 3 months compared with the same 3 months one year earlier, in %"),
    ("volatility", "month-to-month variability over the last 12 months (0 = perfectly steady)"),
    ("months_above_last12", "how many of the last 12 months were above the surge level"),
    ("origin_growth_3m_pct", "growth of all applications from the same origin, to every destination, in %"),
    ("destination_share_pct", "share of the origin's applications that go to this destination, in %"),
    ("seasonal_change_next6_pct", "usual change from the last 6 months to the next 6 months in earlier years, in %"),
    ("conflict_change_12m_pct", "change in conflict deaths at the origin over 12 months, in %"),
    ("conflict_z", "conflict deaths at the origin compared with its last 3 years, in standard deviations"),
    ("inflation_z", "inflation at the origin compared with its previous 5 years, in standard deviations"),
    ("economic_growth_z", "economic growth per person at the origin compared with its previous 5 years, in standard deviations"),
    ("stability_z", "political stability at the origin compared with its previous 5 years, in standard deviations (negative = less stable)"),
    ("model_probability", "a statistical model's probability that this pair surges (0 to 1)"),
]
SYSTEM = ("You are a careful analyst. You rank anonymous items using only the facts you are given. "
          "The items are deliberately anonymous: do not try to guess what they are. Reply with JSON only.")
TASK = """{n} anonymous pairs (each is one origin and one destination of asylum applications) are listed below.
Rank them from most likely to least likely to have at least one month above their own surge level during the next 6 months.
Use only the facts in the table. The codes are random labels and carry no information.

What each column means:
{legend}

Table (comma separated, n/a = not available):
{table}

Reply with JSON only, in this form: {{"ranking": ["P..", "P..", ...]}} listing all {n} codes exactly once, most likely first."""
RETRY = ("Your previous reply could not be used: {why}. Reply again with JSON only, in the form "
         '{{"ranking": [...]}}, listing each of the {n} codes exactly once, most likely first.')


def _pct(x):
    return "n/a" if not np.isfinite(x) else str(int(np.clip(round(100 * (math.exp(x) - 1)), -999, 999)))


def _num(x, d, lim):
    if not np.isfinite(x):
        return "n/a"
    v = round(float(np.clip(x, -lim, lim)), d)
    return f"{(0.0 if v == 0 else v):.{d}f}"  # never print "-0.0"


def fact_rows(top: pd.DataFrame, prob: np.ndarray) -> list[list[str]]:
    rows = []
    for (_, r), p in zip(top.iterrows(), prob):
        rows.append([_pct(r["lvl_thr"]), _pct(r["g3"]), _pct(r["d12"]), _num(r["vol"], 2, 9.99),
                     "n/a" if not np.isfinite(r["share_above"]) else str(int(round(12 * r["share_above"]))),
                     _pct(r["origin_g3"]),
                     "n/a" if not np.isfinite(r["dest_share"]) else str(int(round(100 * r["dest_share"]))),
                     _pct(r["seasonal_uplift"]), _pct(r["conflict_d12"]), _num(r["conflict_z"], 1, 9.9),
                     _num(r["inflation_z"], 1, 9.9), _num(r["gdp_growth_z"], 1, 9.9), _num(r["stability_z"], 1, 9.9),
                     _num(p, 2, 1.0)])
    return rows


def build_prompt(top: pd.DataFrame, prob: np.ndarray, rng: np.random.Generator) -> tuple[list[dict], dict, list[str]]:
    """Return (messages, {code: pair}, codes). Codes are a fresh random assignment each decision month."""
    n = len(top)
    codes = [f"P{i + 1:02d}" for i in range(n)]
    perm = rng.permutation(n)  # item i gets code codes[perm[i]]
    vals = fact_rows(top, prob)
    lines = sorted((codes[perm[i]], vals[i]) for i in range(n))
    table = "\n".join(["code," + ",".join(k for k, _ in FACTS)] + [c + "," + ",".join(v) for c, v in lines])
    legend = "\n".join(f"- {k}: {d}" for k, d in FACTS)
    text = TASK.format(n=n, legend=legend, table=table)
    key = {codes[perm[i]]: top["key"].iloc[i] for i in range(n)}
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}], key, codes


def parse_ranking(text: str, codes: list[str]) -> tuple[list[str] | None, str]:
    js = None
    try:
        js = json.loads(text)
    except Exception:  # noqa: BLE001
        m = re.search(r"\{.*\}|\[.*\]", text or "", re.S)
        if m:
            try:
                js = json.loads(m.group(0))
            except Exception:  # noqa: BLE001
                js = None
    if js is None:
        return None, "the reply was not valid JSON"
    lst = js.get("ranking") if isinstance(js, dict) else js if isinstance(js, list) else None
    if not isinstance(lst, list):
        return None, "there was no 'ranking' list"
    norm = []
    for x in lst:
        m = re.fullmatch(r"\s*P0*(\d+)\s*", str(x), re.I)
        norm.append(f"P{int(m.group(1)):02d}" if m else str(x).strip())
    want = set(codes)
    unknown = [x for x in norm if x not in want]
    dup = sorted({x for x in norm if norm.count(x) > 1})
    missing = sorted(want - set(norm))
    if unknown or dup or missing:
        parts = []
        if missing:
            parts.append(f"{len(missing)} codes were missing")
        if dup:
            parts.append(f"{len(dup)} codes appeared more than once")
        if unknown:
            parts.append(f"{len(unknown)} entries were not codes from the table")
        return None, ", ".join(parts)
    return norm, ""


def ai_rerank(client, top: pd.DataFrame, prob: np.ndarray, rng: np.random.Generator, meta: dict,
              extra_blind_terms=()) -> dict:
    """Ask one model to re-rank `top` (rung B's top K, in B's order). Returns the new order of row positions.

    Retry once on an invalid reply; after a second failure (or a blinding failure) keep B's order.
    """
    messages, key, codes = build_prompt(top, prob, rng)
    n = len(top)
    viol = blinding_violations(messages[1]["content"] + " " + messages[0]["content"], extra_blind_terms)
    audit.record("blinding_guard", client.label, "prompt scanned", passed=not viol, found=viol[:20], **meta)
    base = {"key": key, "fallback": False, "attempts": 0, "reason": ""}
    if viol:
        audit.record("llm_fallback", client.label, "prompt failed the name-blinding scan; B's order kept", **meta)
        return {**base, "order": np.arange(n), "fallback": True, "reason": "blinding scan"}
    pos_of = {top["key"].iloc[i]: i for i in range(n)}
    msgs = messages
    for attempt in (1, 2):
        res = client.chat(msgs, purpose="rank", meta={**meta, "attempt": attempt})
        order, why = parse_ranking(res["content"], codes)
        base["attempts"] = attempt
        if order:
            return {**base, "order": np.array([pos_of[key[c]] for c in order]), "prompt_sha256": res["prompt_sha256"]}
        audit.record("llm_invalid_output", client.label, why, attempt=attempt, prompt_sha256=res["prompt_sha256"], **meta)
        msgs = messages + [{"role": "assistant", "content": res["content"]},
                           {"role": "user", "content": RETRY.format(why=why, n=n)}]
    audit.record("llm_fallback", client.label, "two invalid replies; B's order kept", **meta)
    return {**base, "order": np.arange(n), "fallback": True, "reason": "two invalid replies"}


# --------------------------------------------------------------------------- the ladder backtest
def evaluate(rows: pd.DataFrame, cfg, eval_from: pd.Timestamp, eval_to: pd.Timestamp, seed: int,
             clients: dict | None = None, every_n: int = 1, log=print) -> dict:
    """Rolling evaluation of every rung at every decision month in [eval_from, eval_to]."""
    from .llm import LLMUnavailable
    rc = cfg["ranking"]
    K, wm = rc["top_k"], rc["window_months"]
    clients = dict(clients or {})
    if rows.empty:
        return {"scores": pd.DataFrame(), "tuning": {}, "keys": {}, "skipped": [], "llm": {}}
    all_months = sorted(m for m in rows["origin"].unique() if eval_from <= pd.Timestamp(m) <= eval_to)
    months = _months_ok(rows, all_months, rc)
    skipped = [str(pd.Timestamp(m).date()) for m in all_months if pd.Timestamp(m) not in set(months)]
    out, tuning, keys, orders = [], {}, {}, []
    llm_stats = {lab: {"asked": 0, "fallbacks": 0, "invalid_first": 0, "lost": 0} for lab in clients}
    fitted, params_year = {}, {}
    for i, t in enumerate(months):
        if t.year not in params_year:  # first decision month of a new test year: tune on the past only
            tuning[str(t.year)] = tune_lgbm(rows, t, cfg, seed)
            params_year[t.year] = tuning[str(t.year)]["params"]
            fitted = {}  # refit with the new year's settings
        if not fitted or _months_between(fitted["T"], t) >= rc["refit_every_months"]:
            train = rows[(rows["origin"] <= t - pd.DateOffset(months=wm)) & rows["label"].notna()]
            fitted = {"T": t}
            for kind in ("logit", "forest", "lgbm_rank"):
                try:
                    fitted[kind] = _fit(kind, train, cfg, seed, params_year[t.year] if kind == "lgbm_rank" else None)
                except Exception as exc:  # noqa: BLE001
                    fitted[kind] = None
                    audit.record("model_fit_failed", f"ranking_{kind}", f"{type(exc).__name__}: {exc}",
                                 decision_month=str(t.date()))
        cand = rows[(rows["origin"] == t) & rows["label_rel"].notna()].reset_index(drop=True)
        keys_arr = cand["key"].to_numpy()
        base = {"origin": t, "n_candidates": len(cand), "n_positive": int((cand["label_rel"] >= 1).sum())}
        rng = np.random.default_rng([seed, i, 1])
        rnd = [_metrics(cand, rng.permutation(len(cand)), rc) for _ in range(rc["random_draws"])]
        out.append({**base, "rung": "R", "model": "random", **{k: float(np.nanmean([r[k] for r in rnd])) for k in rnd[0]}})
        oA = order_by(cand["lvl_thr"].to_numpy(), keys_arr)
        out.append({**base, "rung": "A", "model": "persistence", **_metrics(cand, oA, rc)})
        orders.append(_order_rows(t, "persistence", cand, oA))
        probB = None
        for rung, kind in (("B1", "logit"), ("B2", "forest"), ("B", "lgbm_rank")):
            if fitted.get(kind) is None:
                continue
            p = fitted[kind](cand)
            o = order_by(p, keys_arr)
            out.append({**base, "rung": rung, "model": kind, **_metrics(cand, o, rc)})
            orders.append(_order_rows(t, kind, cand, o))
            if kind == "lgbm_rank":
                probB, orderB = p, o
        if i % 12 == 0:
            log(f"[ranking] decision month {t:%Y-%m}: {len(cand)} pairs, {base['n_positive']} surged")
        if probB is None or not clients or i % every_n:
            continue
        top_pos = orderB[:K]
        top = cand.iloc[top_pos].reset_index(drop=True)
        for lab, client in list(clients.items()):
            meta = {"decision_index": i}
            try:
                r = ai_rerank(client, top, probB[top_pos], np.random.default_rng([seed, i, 2]), meta,
                              extra_blind_terms=sorted(set(cand["origin_iso3"]) | set(cand["destination"])))
            except LLMUnavailable as exc:
                audit.record("llm_unavailable", lab, f"stopped during the run: {exc}", decision_month=str(t.date()))
                llm_stats[lab]["lost"] += 1
                clients.pop(lab)
                continue
            llm_stats[lab]["asked"] += 1
            llm_stats[lab]["fallbacks"] += int(r["fallback"])
            llm_stats[lab]["invalid_first"] += int(r["attempts"] > 1 or r["fallback"])
            order_c = np.concatenate([top_pos[r["order"]], orderB[K:]])
            out.append({**base, "rung": "C", "model": f"llm_{lab}", "fallback": bool(r["fallback"]),
                        **_metrics(cand, order_c, rc)})
            orders.append(_order_rows(t, f"llm_{lab}", cand, order_c))
            keys.setdefault(str(t.date()), {})[lab] = r["key"]
    scores = pd.DataFrame(out)
    return {"scores": scores, "tuning": tuning, "keys": keys, "skipped": skipped, "llm": llm_stats,
            "step": every_n, "months": [str(m.date()) for m in months],
            "orders": pd.concat(orders, ignore_index=True) if orders else pd.DataFrame()}


def _order_rows(t, model: str, cand: pd.DataFrame, order: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame({"origin": t, "model": model, "position": np.arange(1, len(order) + 1),
                         "pair": cand["key"].to_numpy()[order], "label_rel": cand["label_rel"].to_numpy()[order]})


def ladder_table(scores: pd.DataFrame, cfg, seed: int) -> pd.DataFrame:
    """Mean score per rung with a moving-block bootstrap 95% interval over decision months."""
    from .stats_tests import bootstrap_mean_ci
    if scores is None or scores.empty:
        return pd.DataFrame()
    stc = cfg["statistics"]
    rows = []
    rung_order = {r[0]: i for i, r in enumerate(RUNGS)}
    for (rung, model), g in scores.groupby(["rung", "model"]):
        g = g.sort_values("origin")
        r = {"rung": rung, "model": model, "decision_months": int(len(g))}
        for k in ("ndcg", "ap", "p_at_k"):
            r[k] = float(g[k].mean())
            lo, hi = bootstrap_mean_ci(g[k].to_numpy(), stc["bootstrap_block_length"], min(stc["bootstrap_resamples"], 1000), seed)
            r[k + "_ci95"] = [lo, hi]
        if rung == "C" and "fallback" in g:
            r["fallbacks"] = int(g["fallback"].astype("boolean").fillna(False).sum())
        rows.append(r)
    t = pd.DataFrame(rows)
    t["_o"] = t["rung"].map(rung_order)
    return t.sort_values(["_o", "model"]).drop(columns="_o").reset_index(drop=True)


def latest_ranking(rows: pd.DataFrame, cfg, seed: int, tuning: dict) -> pd.DataFrame:
    """Rung B's ranking at the newest decision month, trained on every label known by then (early-warning list)."""
    if rows.empty:
        return pd.DataFrame()
    wm = cfg["ranking"]["window_months"]
    t = rows["origin"].max()
    train = rows[(rows["origin"] <= t - pd.DateOffset(months=wm)) & rows["label"].notna()]
    params = tuning[max(tuning)]["params"] if tuning else None
    try:
        f = _fit("lgbm_rank", train, cfg, seed, params)
    except Exception as exc:  # noqa: BLE001
        audit.record("model_fit_failed", "ranking_latest", f"{type(exc).__name__}: {exc}")
        return pd.DataFrame()
    cand = rows[rows["origin"] == t].reset_index(drop=True)
    p = f(cand)
    o = order_by(p, cand["key"].to_numpy())
    res = cand.iloc[o][["key", "origin_iso3", "destination", "origin", "lvl_thr", "g3", "d12", "conflict_z"]].copy()
    res.insert(0, "rank", np.arange(1, len(res) + 1))
    res["surge_probability"] = p[o]
    res["window"] = f"next {wm} months after {pd.Timestamp(t):%Y-%m}"
    return res.rename(columns={"key": "pair", "origin": "decision_month"}).reset_index(drop=True)
