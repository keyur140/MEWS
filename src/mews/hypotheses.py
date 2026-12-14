# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Run the preregistered hypothesis tests (config/hypotheses.yaml) with Holm correction."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats_tests as st

WEATHER_CTRL = ["calm_share", "wind_mean", "tmax_mean"]


def _paired(sc: pd.DataFrame, model: str, bench: str, h: int, corridors: list[str], loss: str) -> pd.DataFrame:
    a = sc[(sc["model"] == model) & (sc["h"] == h) & sc["corridor"].isin(corridors)]
    b = sc[(sc["model"] == bench) & (sc["h"] == h) & sc["corridor"].isin(corridors)]
    key = ["corridor", "origin"]
    m = a[key + [loss]].merge(b[key + [loss]], on=key, suffixes=("_m", "_b")).dropna()
    return m.sort_values(key)


def nb2_fit(y: np.ndarray, X: np.ndarray, method: str = "newton"):
    """Negative binomial (NB2) fit started from the Poisson solution.

    v0.2.1: statsmodels' default start made BFGS diverge on the real 2014-2018 data (elasticity 644,
    not converged). Starting from the Poisson estimates with alpha = 0.5 makes Newton, BFGS and
    Nelder-Mead agree. Raises if the fit does not converge.
    """
    import statsmodels.api as sm
    import warnings as _w
    with _w.catch_warnings():
        _w.simplefilter("ignore")
        pois = sm.GLM(y, X, family=sm.families.Poisson()).fit()
        start = np.append(pois.params, 0.5)
        r = sm.NegativeBinomial(y, X, loglike_method="nb2").fit(start_params=start, disp=0, maxiter=1000,
                                                                method=method)
    if not r.mle_retvals.get("converged", False) or not np.all(np.isfinite(r.params)):
        raise RuntimeError(f"NB2 fit did not converge ({method})")
    return r


def deaths_elasticity(panel: pd.DataFrame, B: int, block: int, seed: int) -> dict:
    """NB regression: dead_missing ~ log1p(crossings) + weather + month + corridor effects.

    Returns the elasticity, a moving-block bootstrap CI and a one-sided bootstrap p-value (H0: <= 0).
    Blocks are drawn over calendar months, shared by all corridors, to keep cross-route dependence.
    """
    import statsmodels.api as sm
    df = panel.dropna(subset=["crossings", "dead_missing"] + WEATHER_CTRL).copy()
    if df["corridor"].nunique() < 2 or len(df) < 60:
        return {"note": "not enough data", "p": np.nan}

    def X_of(d):
        X = pd.DataFrame({"log_crossings": np.log1p(d["crossings"])})
        for c in WEATHER_CTRL:
            X[c] = (d[c] - df[c].mean()) / df[c].std()
        X = X.join(pd.get_dummies(d["month"].dt.month, prefix="m", drop_first=True).astype(float))
        X = X.join(pd.get_dummies(d["corridor"], prefix="c", drop_first=True).astype(float))
        return sm.add_constant(X, has_constant="add")

    def fit(d):
        X = X_of(d)
        r = nb2_fit(d["dead_missing"].to_numpy(float), X.to_numpy(float), "newton")
        return float(r.params[list(X.columns).index("log_crossings")]), r

    beta, res = fit(df)
    months = np.sort(df["month"].unique())
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(B):
        idx = st.block_bootstrap_indices(len(months), block, rng)
        parts = [df[df["month"] == months[i]] for i in idx]
        d = pd.concat(parts, ignore_index=True)
        try:
            boots.append(fit(d)[0])
        except Exception:  # noqa: BLE001
            continue
    boots = np.asarray(boots)
    p = (1 + np.sum(boots - beta >= beta)) / (len(boots) + 1)  # null-centred, one-sided (H1: beta > 0)
    return {"elasticity": beta, "ci95": [float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))],
            "p": float(p), "n_obs": int(len(df)), "n_boot_ok": int(len(boots)),
            "converged": bool(res.mle_retvals.get("converged", False))}


HYPOTHESES = ("H1", "H2", "H3", "H4", "H5")


def rank_test(rank: dict | None, t: dict, H: dict, stc: dict, seed: int) -> dict:
    """H5: DM-HLN on 1 - NDCG@25, AI re-rank (rung C) against rung B, paired by decision month.

    Months where the AI failed twice keep rung B's order (difference 0): an honest intention-to-treat rule.
    The HAC lag follows the overlap of the 6-month label windows: ceil(6 / spacing of AI months) - 1.
    """
    sc = rank.get("scores") if rank else None
    if sc is None or sc.empty or not (sc["model"] == t["model"]).any():
        return {"p": np.nan, "n": 0, "note": "AI model not available in this run: not testable"}
    a = sc[sc["model"] == t["model"]][["origin", "ndcg"] + (["fallback"] if "fallback" in sc else [])]
    b = sc[sc["model"] == t["benchmark"]][["origin", "ndcg"]]
    m = a.merge(b, on="origin", suffixes=("_m", "_b")).dropna(subset=["ndcg_m", "ndcg_b"]).sort_values("origin")
    step = max(int(rank.get("step", 1) or 1), 1)
    h_eff = int(np.ceil(H["horizon"] / step))
    r = st.dm_hln(1 - m["ndcg_m"].to_numpy(), 1 - m["ndcg_b"].to_numpy(), h_eff, t["side"])
    d = (m["ndcg_m"] - m["ndcg_b"]).to_numpy()
    r.update({"mean_ndcg_model": float(m["ndcg_m"].mean()) if len(m) else np.nan,
              "mean_ndcg_benchmark": float(m["ndcg_b"].mean()) if len(m) else np.nan,
              "ndcg_gain": float(d.mean()) if len(d) else np.nan,
              "ci95_ndcg_gain": st.bootstrap_mean_ci(d, stc["bootstrap_block_length"], stc["bootstrap_resamples"], seed),
              "fallback_months": int(m["fallback"].astype("boolean").fillna(False).sum()) if "fallback" in m else 0,
              "ai_month_spacing": step, "hac_h": h_eff})
    return r


def run_tests(sc: pd.DataFrame, panel: pd.DataFrame, cfg, rank: dict | None = None) -> dict:
    hyp = cfg["hypotheses"]
    stc = cfg["statistics"]
    seed = cfg["project"]["seed"]
    results: dict[str, dict] = {}
    for hid in [h for h in HYPOTHESES if h in hyp]:
        H = hyp[hid]
        for t in H["tests"]:
            tid = t["id"]
            if t["test"] == "dm_hln_rank":
                r = rank_test(rank, t, H, stc, seed)
            elif sc is None or sc.empty:
                r = {"p": np.nan, "note": "no backtest scores"}
            elif t["test"] == "dm_hln":
                m = _paired(sc, t["model"], t["benchmark"], H["horizon"], [t["corridor"]], H["loss"])
                r = st.dm_hln(m[H["loss"] + "_m"].to_numpy(), m[H["loss"] + "_b"].to_numpy(), H["horizon"], t["side"])
                r["ci95_mean_diff"] = st.bootstrap_mean_ci((m[H["loss"] + "_m"] - m[H["loss"] + "_b"]).to_numpy(),
                                                           stc["bootstrap_block_length"], stc["bootstrap_resamples"], seed)
            elif t["test"] in ("dm_hln_panel", "tost_equivalence"):
                cors = t.get("corridors") or sorted(sc["corridor"].unique())
                loss = H["loss"]
                lossc = "swis" if loss == "wis" else loss  # pooled tests use scaled WIS
                m = _paired(sc, t["model"], t["benchmark"], H["horizon"], cors, lossc)
                frames = [(g["origin"].to_numpy(), g[lossc + "_m"].to_numpy(), g[lossc + "_b"].to_numpy())
                          for _, g in m.groupby("corridor")]
                wcols = [c for c in ("wind_mean", "calm_share") if c in panel.columns]
                no_weather = hid == "H3" and (not wcols or panel.loc[panel["corridor"].isin(cors), wcols].isna().all().all())
                if no_weather:  # v0.2.1: without weather data the two models are identical; not a real test
                    r = {"p": np.nan, "note": "no weather data in this run: not testable"}
                elif not frames:
                    r = {"p": np.nan, "note": "no paired forecasts"}
                else:
                    lm, lb, _ = st.panel_diff(frames)
                    if t["test"] == "dm_hln_panel":
                        r = st.dm_hln(lm, lb, H["horizon"], t["side"])
                        r["ci95_mean_diff"] = st.bootstrap_mean_ci(lm - lb, stc["bootstrap_block_length"],
                                                                   stc["bootstrap_resamples"], seed)
                    else:
                        r = st.tost(lm, lb, stc["equivalence_margin"], H["horizon"])
                r["corridors"] = cors
            elif t["test"] == "block_bootstrap":
                r = deaths_elasticity(panel, stc["bootstrap_resamples"], stc["bootstrap_block_length"], seed)
                r.setdefault("p", np.nan)
            else:
                raise ValueError(t["test"])
            r.update({"hypothesis": hid, "test": t["test"]})
            results[tid] = r
    adj = st.holm({k: v.get("p") for k, v in results.items()}, stc["alpha_familywise"])
    for k in results:
        note = results[k].get("note")
        results[k].update(adj[k])
        if note:  # keep the specific reason a test could not be computed
            results[k]["note"] = note
    verdicts = {}
    h1 = [results[t["id"]]["reject"] for t in hyp["H1"]["tests"]]
    verdicts["H1"] = {"supported": sum(h1) >= 4, "significant_corridors": int(sum(h1)), "of": len(h1)}
    verdicts["H2"] = {"supported": results["H2_POOLED"]["reject"]}
    verdicts["H3"] = {"supported": results["H3_SEA"]["reject"] and results["H3_LAND"]["reject"]}
    verdicts["H4"] = {"supported": results["H4_ELASTICITY"]["reject"]}
    if "H5" in hyp:
        per = {t["model"].replace("llm_", ""): results[t["id"]]["reject"] for t in hyp["H5"]["tests"]}
        verdicts["H5"] = {"supported": any(per.values()), "supported_by_model": per, "of": len(per)}
    for hid, v in verdicts.items():
        v["statement"] = " ".join(hyp[hid]["statement"].split())
        untestable = [t["id"] for t in hyp[hid]["tests"] if results[t["id"]].get("p") is None]
        if untestable:
            v["not_testable"] = untestable
    return {"tests": results, "verdicts": verdicts,
            "family": {"method": "holm", "alpha": stc["alpha_familywise"],
                       "m": sum(1 for v in results.values() if v.get("p") is not None)}}


def power_report(sc: pd.DataFrame, cfg, rank: dict | None = None) -> dict:
    """Minimum detectable improvement for each H1 test (WIS) and each H5 test (NDCG@25 points),
    at the Bonferroni worst-case alpha of the whole 12-test family."""
    stc = cfg["statistics"]
    H = cfg["hypotheses"]["H1"]
    m_tests = sum(len(cfg["hypotheses"][h]["tests"]) for h in HYPOTHESES if h in cfg["hypotheses"])
    out = {}
    for t in H["tests"]:
        m = _paired(sc, t["model"], t["benchmark"], H["horizon"], [t["corridor"]], "wis")
        d = (m["wis_m"] - m["wis_b"]).to_numpy()
        r = st.power_mde(d, H["horizon"], stc["alpha_familywise"] / m_tests,
                         min(stc["power_simulations"], 300), cfg["project"]["seed"])
        bench = m["wis_b"].mean() if len(m) else np.nan
        r["mde_share_of_benchmark_wis"] = float(r.get("mde_abs", np.nan) / bench) if bench else np.nan
        out[t["id"]] = r
    H5 = cfg["hypotheses"].get("H5")
    sc5 = rank.get("scores") if rank else None
    if H5 and sc5 is not None and not sc5.empty:
        step = max(int(rank.get("step", 1) or 1), 1)
        for t in H5["tests"]:
            a = sc5[sc5["model"] == t["model"]][["origin", "ndcg"]]
            b = sc5[sc5["model"] == t["benchmark"]][["origin", "ndcg"]]
            m = a.merge(b, on="origin", suffixes=("_m", "_b")).dropna().sort_values("origin")
            if m.empty:
                continue
            r = st.power_mde((1 - m["ndcg_m"]).to_numpy() - (1 - m["ndcg_b"]).to_numpy(),
                             int(np.ceil(H5["horizon"] / step)), stc["alpha_familywise"] / m_tests,
                             min(stc["power_simulations"], 300), cfg["project"]["seed"])
            r["unit"] = "NDCG@25 points"
            r["note"] = ("exploratory months only; the confirmatory run asks the AI every month, so it has more "
                         "decision months and more power")
            out[t["id"]] = r
    return out
