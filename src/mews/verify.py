# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Triple verification: every run checks its own answers three different ways.

Layer 1  provenance       every number, date and name in every generated sentence is traced to a computed fact
Layer 2  recomputation    key results are recomputed by a different route and must agree:
                          WIS through the quantile (pinball) loss identity, interval coverage, skill,
                          every Diebold-Mariano test through statsmodels' HAC regression, the Holm correction
                          through statsmodels.multipletests, the deaths elasticity with a second optimiser
                          (Newton instead of BFGS), and the ranking scores with scikit-learn
Layer 3  re-execution     parts of the run are executed again from scratch and must give identical results:
                          one seeded backtest refit block, the future-data audit at new cut-off months, one test
                          year of the ranking ladder, one stored AI prompt asked again (when the AI is available)
                          and every template summary rebuilt from its facts

The result is written to verification.json, shown in every report and on the dashboard, and each check is
recorded in the audit trail. `python -m mews verify-run <run folder>` repeats it later, adds a SHA-256 check
of every file in the run, and writes the result to runs/verifications/.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import audit, numcheck

TOL = 1e-9


class _Checks:
    def __init__(self):
        self.items = []

    def add(self, cid: str, layer: int, what: str, passed, detail="", **extra):
        it = {"id": cid, "layer": layer, "what": what, "passed": passed, "detail": str(detail)[:500], **extra}
        self.items.append(it)
        audit.record("verification", cid, it["detail"], passed=passed, layer=layer)

    def run(self, cid, layer, what, fn):
        try:
            res = fn()
            passed, detail = res if isinstance(res, tuple) else (res, "")
            self.add(cid, layer, what, passed, detail)
        except Exception as exc:  # noqa: BLE001 - a check that crashes counts as failed
            self.add(cid, layer, what, False, f"check crashed: {type(exc).__name__}: {exc}")


def _read(run_dir: Path, rel: str):
    p = run_dir / rel
    if not p.exists():
        return None
    if rel.endswith(".json"):
        return json.loads(p.read_text(encoding="utf-8"))
    return pd.read_csv(p)


# --------------------------------------------------------------------------- independent re-implementations
def pinball(y: np.ndarray, q: np.ndarray, tau: float) -> np.ndarray:
    return np.where(y >= q, tau * (y - q), (1 - tau) * (q - y))


def wis_by_pinball(y: np.ndarray, Q: np.ndarray, quantiles) -> np.ndarray:
    """WIS = sum of pinball losses over all levels / (K + 1/2) for K central intervals plus the median."""
    K = (len(quantiles) - 1) / 2
    return sum(pinball(y, Q[:, i], tau) for i, tau in enumerate(quantiles)) / (K + 0.5)


def dm_statsmodels(d: np.ndarray, h: int, side: str) -> float:
    import statsmodels.api as sm
    from statsmodels.stats import sandwich_covariance as sw
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    n = len(d)
    res = sm.OLS(d, np.ones((n, 1))).fit()
    lags = max(h - 1, 0)
    var = float(sw.cov_hac(res, nlags=lags, weights_func=sw.weights_uniform, use_correction=False)[0, 0])
    if var <= 0:
        var = float(sw.cov_hac(res, nlags=lags, weights_func=sw.weights_bartlett, use_correction=False)[0, 0])
    stat = d.mean() / np.sqrt(var) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(stats.t.cdf(stat, n - 1) if side == "less" else stats.t.sf(stat, n - 1) if side == "greater"
                 else 2 * stats.t.sf(abs(stat), n - 1))


def tost_statsmodels(lm: np.ndarray, lb: np.ndarray, margin: float, h: int) -> float:
    import statsmodels.api as sm
    from statsmodels.stats import sandwich_covariance as sw
    d = (lm - lb) / lb.mean()
    n = len(d)
    res = sm.OLS(d, np.ones((n, 1))).fit()
    lags = max(h - 1, 0)
    var = float(sw.cov_hac(res, nlags=lags, weights_func=sw.weights_uniform, use_correction=False)[0, 0])
    if var <= 0:
        var = float(sw.cov_hac(res, nlags=lags, weights_func=sw.weights_bartlett, use_correction=False)[0, 0])
    se = np.sqrt(var)
    return float(max(stats.t.sf((d.mean() + margin) / se, n - 1), stats.t.cdf((d.mean() - margin) / se, n - 1)))


def _pairs(sc: pd.DataFrame, model: str, bench: str, h: int, corridors, loss: str) -> pd.DataFrame:
    s = sc[(sc["h"] == h) & sc["corridor"].isin(corridors) & sc["model"].isin([model, bench])]
    w = s.pivot_table(index=["corridor", "origin"], columns="model", values=loss, aggfunc="first")
    return w.dropna(subset=[c for c in (model, bench) if c in w]).reset_index() if model in w and bench in w else pd.DataFrame()


# --------------------------------------------------------------------------- the checks
def run_checks(run_dir: Path, cfg, tables: dict | None = None, clients: dict | None = None, quick: bool = False) -> dict:
    C = _Checks()
    qs = cfg["evaluation"]["quantiles"]
    h0 = cfg["evaluation"]["primary_horizon"]
    fc = _read(run_dir, "tables/forecasts_backtest.csv.gz")
    sc = _read(run_dir, "tables/scores_by_forecast.csv.gz")
    summ = _read(run_dir, "tables/scores_summary.csv")
    hres = _read(run_dir, "tables/hypothesis_tests.json") or {"tests": {}}
    narr = _read(run_dir, "tables/narratives.json") or []
    rorders = _read(run_dir, "tables/ranking_orders.csv.gz")
    rscores = _read(run_dir, "tables/ranking_scores.csv")

    # ---- layer 1: provenance of every generated sentence
    def l1():
        bad = []
        for n in narr:
            names = [v for v in n["facts"].values() if isinstance(v, str)]
            r = numcheck.check(n["text"], n["facts"], names)
            if not r["ok"]:
                bad.append(f"{n['id']}: {numcheck.explain(r)}")
        return (not bad, f"{len(narr)} summaries checked" + (f"; problems: {bad}" if bad else ""))
    C.run("V1.1", 1, "Every number, date and name in every summary comes from the computed facts", l1)

    def l1b():
        if not (run_dir / "logs" / "llm_calls.jsonl").exists():
            return (None, "no AI calls in this run")
        bad = 0
        n = 0
        from .guards import blinding_violations
        for line in (run_dir / "logs" / "llm_calls.jsonl").read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("purpose") != "rank":
                continue
            n += 1
            text = " ".join(m["content"] for m in rec["messages"] if m["role"] != "assistant")
            bad += bool(blinding_violations(text))
        return (bad == 0, f"{n} ranking prompts re-scanned, {bad} with a name, code, year or month")
    C.run("V1.2", 1, "Every ranking prompt sent to the AI is name-blinded (re-scanned from the saved log)", l1b)

    # ---- layer 2: independent recomputation
    fc2 = None
    if fc is not None and sc is not None and not fc.empty:
        try:
            Q = fc[[f"q{q}" for q in qs]].to_numpy(float)
            ok_rows = ~np.isnan(Q).any(axis=1)
            w2 = np.full(len(fc), np.nan)
            w2[ok_rows] = wis_by_pinball(fc["y"].to_numpy(float)[ok_rows], Q[ok_rows], qs)
            y = fc["y"].to_numpy(float)
            c80 = ((y >= Q[:, qs.index(0.1)]) & (y <= Q[:, qs.index(0.9)])).astype(float)
            c95 = ((y >= Q[:, qs.index(0.025)]) & (y <= Q[:, qs.index(0.975)])).astype(float)
            c80[~ok_rows], c95[~ok_rows] = np.nan, np.nan
            fc2 = fc[["model", "corridor", "h", "origin"]].assign(wis2=w2, y=y, c80=c80, c95=c95)
        except Exception as exc:  # noqa: BLE001
            C.add("V2.0", 2, "Read the stored forecasts for recomputation", False, f"{type(exc).__name__}: {exc}")
    if fc2 is not None:
        def l21():
            m = sc.merge(fc2, on=["model", "corridor", "h", "origin"], how="inner")
            ok = m["wis"].notna()
            diff = np.abs(m.loc[ok, "wis"] - m.loc[ok, "wis2"]) / np.maximum(1, np.abs(m.loc[ok, "wis2"]))
            return (bool(len(m) == len(sc) and (diff.max() if len(diff) else 0) < 1e-8),
                    f"{len(m)} forecasts, largest relative difference {float(diff.max()) if len(diff) else 0:.2e}")
        C.run("V2.1", 2, "Weighted interval score recomputed through the pinball-loss identity", l21)

        def l22():
            g = fc2.groupby(["corridor", "h", "model"])[["c80", "c95"]].mean().reset_index()
            m = summ.merge(g, on=["corridor", "h", "model"])
            d = max(float(np.nanmax(np.abs(m["cov80"] - m["c80"]))), float(np.nanmax(np.abs(m["cov95"] - m["c95"]))))
            return (d < 1e-12, f"{len(m)} model-route-horizon cells, largest difference {d:.2e}")
        C.run("V2.2", 2, "Interval coverage (80% and 95%) recomputed from the raw quantiles", l22)

        def l23():
            g = fc2.groupby(["corridor", "h", "model"])["wis2"].mean().rename("w").reset_index()
            base = g[g["model"] == "seasonal_naive"].set_index(["corridor", "h"])["w"]
            g["skill2"] = 1 - g["w"] / g.set_index(["corridor", "h"]).index.map(base).to_numpy()
            m = summ.merge(g, on=["corridor", "h", "model"])
            d = float(np.nanmax(np.abs(m["skill_vs_naive"] - m["skill2"])))
            return (d < 1e-9, f"{len(m)} cells, largest difference {d:.2e}")
        C.run("V2.3", 2, "Skill against the seasonal benchmark recomputed from the pinball WIS", l23)

    tests = hres.get("tests", {})
    hyp = cfg["hypotheses"]
    rshp = rscores

    def l24():
        rows, worst = [], 0.0
        for hid in ("H1", "H2", "H3"):
            H = hyp.get(hid)
            if not H or sc is None:
                continue
            for t in H["tests"]:
                st0 = tests.get(t["id"], {})
                if st0.get("p") is None:
                    continue
                if t["test"] == "dm_hln":
                    w = _pairs(sc, t["model"], t["benchmark"], H["horizon"], [t["corridor"]], H["loss"]).sort_values("origin")
                    p2 = dm_statsmodels((w[t["model"]] - w[t["benchmark"]]).to_numpy(), H["horizon"], t["side"])
                else:
                    loss = "swis" if H["loss"] == "wis" else H["loss"]
                    w = _pairs(sc, t["model"], t["benchmark"], H["horizon"], t.get("corridors") or sorted(sc["corridor"].unique()), loss)
                    pm = w.pivot_table(index="origin", columns="corridor", values=t["model"]).mean(axis=1)
                    pb = w.pivot_table(index="origin", columns="corridor", values=t["benchmark"]).mean(axis=1)
                    ok = pm.notna() & pb.notna()
                    if t["test"] == "dm_hln_panel":
                        p2 = dm_statsmodels((pm[ok] - pb[ok]).to_numpy(), H["horizon"], t["side"])
                    else:
                        p2 = tost_statsmodels(pm[ok].to_numpy(), pb[ok].to_numpy(), cfg["statistics"]["equivalence_margin"], H["horizon"])
                worst = max(worst, abs(p2 - st0["p"]))
                rows.append(t["id"])
        if rshp is not None:
            for t in (hyp.get("H5") or {}).get("tests", []):
                st0 = tests.get(t["id"], {})
                if st0.get("p") is None:
                    continue
                a = rshp[rshp["model"] == t["model"]].set_index("origin")["ndcg"]
                b = rshp[rshp["model"] == t["benchmark"]].set_index("origin")["ndcg"]
                j = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").dropna().sort_index()
                p2 = dm_statsmodels(((1 - j["a"]) - (1 - j["b"])).to_numpy(), int(st0.get("hac_h", hyp["H5"]["horizon"])), t["side"])
                worst = max(worst, abs(p2 - st0["p"]))
                rows.append(t["id"])
        if not rows:
            return (None, "no testable comparison tests in this run")
        return (worst < 1e-6, f"{len(rows)} tests recomputed, largest p-value difference {worst:.2e}")
    C.run("V2.4", 2, "Every Diebold-Mariano and equivalence test recomputed with statsmodels HAC regression", l24)

    def l25():
        from statsmodels.stats.multitest import multipletests
        valid = {k: v["p"] for k, v in tests.items() if v.get("p") is not None}
        if not valid:
            return (None, "no testable hypotheses")
        keys = list(valid)
        rej, padj, _, _ = multipletests([valid[k] for k in keys], alpha=cfg["statistics"]["alpha_familywise"], method="holm")
        same_rej = all(bool(rej[i]) == bool(tests[k]["reject"]) for i, k in enumerate(keys))
        d = max(abs(padj[i] - tests[k]["p_holm"]) for i, k in enumerate(keys))
        return (same_rej and d < 1e-12, f"{len(keys)} tests in the family; decisions identical: {same_rej}; largest adjusted-p difference {d:.2e}")
    C.run("V2.5", 2, "Holm correction recomputed with statsmodels.multipletests", l25)

    def l26():
        st4 = tests.get("H4_ELASTICITY", {})
        panel = _read(run_dir, "tables/panel.csv")
        if st4.get("elasticity") is None or panel is None:
            return (None, "H4 not estimated in this run")
        import statsmodels.api as sm
        from .hypotheses import WEATHER_CTRL
        panel["month"] = pd.to_datetime(panel["month"])
        df = panel.dropna(subset=["crossings", "dead_missing"] + WEATHER_CTRL)
        X = pd.DataFrame({"log_crossings": np.log1p(df["crossings"])})
        for c in WEATHER_CTRL:
            X[c] = (df[c] - df[c].mean()) / df[c].std()
        X = X.join(pd.get_dummies(df["month"].dt.month, prefix="m", drop_first=True).astype(float))
        X = X.join(pd.get_dummies(df["corridor"], prefix="c", drop_first=True).astype(float))
        X = sm.add_constant(X, has_constant="add")
        from .hypotheses import nb2_fit
        r = nb2_fit(df["dead_missing"].to_numpy(float), X.to_numpy(float), "bfgs")  # main run uses Newton
        b2 = float(r.params[list(X.columns).index("log_crossings")])
        d = abs(b2 - st4["elasticity"])
        return (d < 1e-3 * max(1.0, abs(b2)), f"Newton {st4['elasticity']:.6f}, BFGS {b2:.6f}")
    C.run("V2.6", 2, "Deaths elasticity (H4) re-estimated with a different optimiser", l26)

    def l27():
        if rorders is None or rorders.empty or rscores is None:
            return (None, "no ranking in this run")
        from sklearn.metrics import average_precision_score, ndcg_score
        k = cfg["ranking"]["top_k"]
        worst, n = 0.0, 0
        stored = rscores.set_index(["origin", "model"])
        for (o, mdl), g in rorders.groupby(["origin", "model"]):
            g = g.sort_values("position")
            rel = g["label_rel"].to_numpy(float)
            score = -g["position"].to_numpy(float)
            nd = float(ndcg_score(rel[None, :], score[None, :], k=k))
            ap = float(average_precision_score((rel >= 1).astype(int), score))
            s = stored.loc[(o, mdl)]
            worst = max(worst, abs(nd - s["ndcg"]), abs(ap - s["ap"]))
            n += 1
        return (worst < 1e-9, f"{n} rankings recomputed (all rungs except the random floor), largest difference {worst:.2e}")
    C.run("V2.7", 2, "Ranking scores (NDCG@25 and average precision) recomputed with scikit-learn", l27)

    # ---- layer 3: re-execution
    ecfg = _read(run_dir, "config_effective.json") or cfg
    def l31():
        panel = _read(run_dir, "tables/panel.csv")
        if fc is None or panel is None or fc.empty:
            return (None, "no backtest in this run")
        from .features import design
        from .models import build_model
        panel["month"] = pd.to_datetime(panel["month"])
        f0 = fc[fc["h"] == h0].copy()
        f0["refit_origin"] = pd.to_datetime(f0["refit_origin"])
        f0["origin"] = pd.to_datetime(f0["origin"])
        rng = np.random.default_rng(ecfg["project"]["seed"] + 1)
        Ts = sorted(f0["refit_origin"].unique())
        T = pd.Timestamp(Ts[int(rng.integers(len(Ts)))])
        block = sorted(f0.loc[f0["refit_origin"] == T, "origin"].unique())
        d = design(panel, h0, ecfg["evaluation"]["surge_quantile"], weather=True)
        train = d[(d["target_month"] <= T) & d["y"].notna()]
        test = d[d["origin"].isin(block) & d["y"].notna()]
        worst, names = 0.0, []
        for name in ("seasonal_naive", "lgbm_quantile_single", "qrf"):
            m = build_model(name, ecfg, ecfg["project"]["seed"]).fit(train, panel[panel["month"] <= T], T)
            Qn = m.predict(test)
            ref = f0[(f0["model"] == name) & (f0["refit_origin"] == T)].set_index(["corridor", "origin"])
            got = pd.DataFrame(Qn, index=pd.MultiIndex.from_frame(test[["corridor", "origin"]]),
                               columns=[f"q{q}" for q in qs])
            j = ref[[f"q{q}" for q in qs]].join(got, rsuffix="_new", how="inner")
            a = j[[f"q{q}" for q in qs]].to_numpy(float)
            b = j[[f"q{q}_new" for q in qs]].to_numpy(float)
            worst = max(worst, float(np.nanmax(np.abs(a - b) / np.maximum(1, np.abs(a)))) if len(j) else 0.0)
            names.append(f"{name} ({len(j)} forecasts)")
        return (worst < 1e-6, f"refit at {T:%Y-%m}, h={h0}: {', '.join(names)}; largest relative difference {worst:.2e}")
    C.run("V3.1", 3, "One seeded backtest refit block executed again from scratch", l31)

    def l32():
        if tables is None:
            return (None, "input tables not available here")
        from .guards import leakage_audit
        r = leakage_audit(tables, ecfg, ecfg["project"]["seed"] + 99, extra_feature_fns=(_rank_builder(ecfg),))
        return (r["passed"], "new cut-off months: " + ", ".join(p["cutoff"] for p in r["points"]))
    C.run("V3.2", 3, "Future-data audit repeated at new, independently drawn cut-off months", l32)

    def l33():
        if tables is None or rscores is None or rscores.empty or quick:
            return (None, "skipped (no ranking, no input tables, or quick mode)")
        from . import ranking
        stage = (ecfg.get("_run") or {}).get("stage", "exploratory" if "exploratory" in run_dir.name else "confirmatory")
        hide = pd.Timestamp(ecfg["holdout"]["start"] + "-01") if stage == "exploratory" else None
        rows = ranking.build(tables, ecfg, hide_from=hide)
        rs = rscores.assign(origin=pd.to_datetime(rscores["origin"]))
        years = sorted(rs["origin"].dt.year.unique())
        y = int(years[int(np.random.default_rng(ecfg["project"]["seed"] + 2).integers(len(years)))])
        ev = ranking.evaluate(rows, ecfg, pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y}-12-01"),
                              ecfg["project"]["seed"], None, log=lambda *_: None)
        new = ev["scores"]
        keep = new["rung"].isin(["A", "B1", "B2", "B"])
        j = new[keep].merge(rs, on=["origin", "model"], suffixes=("_new", ""))
        d = float(np.nanmax(np.abs(j["ndcg_new"] - j["ndcg"]))) if len(j) else np.nan
        return (bool(len(j) and d < 1e-12), f"test year {y}: {len(j)} rung-month scores re-run, largest difference {d:.2e}")
    C.run("V3.3", 3, "One test year of the ranking ladder executed again from scratch", l33)

    def l34():
        p = run_dir / "logs" / "llm_calls.jsonl"
        if not clients or not p.exists():
            return (None, "AI not available here, or no AI calls in this run")
        recs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
        recs = [r for r in recs if r.get("purpose") == "rank" and r.get("model_label") in clients]
        if not recs:
            return (None, "no stored ranking prompts for the available models")
        r = recs[int(np.random.default_rng(ecfg["project"]["seed"] + 3).integers(len(recs)))]
        cl = clients[r["model_label"]]
        if cl.digest != r.get("digest"):
            return (False, f"model file changed: {r.get('digest')} then, {cl.digest} now")
        again = cl.chat(r["messages"], purpose="verify_reask", read_cache=False, meta={"verifies": r["prompt_sha256"]})
        same = again["response_sha256"] == r["response_sha256"]
        return (same, f"{r['model_label']}: prompt {r['prompt_sha256'][:12]} asked again without the cache; identical answer: {same}")
    C.run("V3.4", 3, "One stored AI prompt asked again (no cache): same model file and same answer", l34)

    def l35():
        from . import narrate
        n_t, bad = 0, []
        for n in narr:
            if n["source"] != "template":
                continue
            n_t += 1
            t = narrate.template_overall(n["facts"]) if n["id"] == "overall" else narrate.template_route(n["facts"])
            if t != n["text"]:
                bad.append(n["id"])
        if not n_t:
            return (None, "no template summaries in this run")
        return (not bad, f"{n_t} template summaries rebuilt from their facts" + (f"; different: {bad}" if bad else ""))
    C.run("V3.5", 3, "Every template summary rebuilt from its stored facts gives the identical text", l35)

    done = [i for i in C.items if i["passed"] is not None]
    failed = [i["id"] for i in done if not i["passed"]]
    return {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "passed": not failed, "n_checks": len(C.items),
            "n_run": len(done), "n_failed": len(failed), "failed": failed,
            "n_skipped": len(C.items) - len(done), "checks": C.items}


def _rank_builder(cfg):
    from . import ranking
    return ranking.audit_builder(cfg)


def hash_check(run_dir: Path) -> dict:
    from .integrity import verify_sha256sums
    ok, problems = verify_sha256sums(run_dir)
    return {"id": "V2.8", "layer": 2, "what": "Every file in the run matches its SHA-256 in SHA256SUMS",
            "passed": ok, "detail": "all files match" if ok else "; ".join(problems[:20])}


def verify_finished_run(run_dir: Path, cfg) -> dict:
    """Re-verify a finished run (CLI). Writes runs/verifications/<run id>_<utc>.json."""
    from .config import ROOT
    from .data.harmonise import load_processed
    from .integrity import code_fingerprint
    audit.set_sink(None)
    man = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    tables = None
    if man.get("synthetic_data"):
        tables = {}
        for p in (run_dir / "tables").glob("input_*.csv"):
            t = pd.read_csv(p)
            if "month" in t:
                t["month"] = pd.to_datetime(t["month"])
            tables[p.stem.replace("input_", "")] = t
    elif man.get("data_snapshot"):
        proc = ROOT / "data" / "processed" / Path(man["data_snapshot"]).name
        if proc.exists():
            tables = load_processed(proc)
    from .llm import make_clients
    clients, _ = make_clients(cfg, None)
    res = run_checks(run_dir, cfg, tables, clients)
    hc = hash_check(run_dir)
    res["checks"].append(hc)
    if not hc["passed"]:
        res["failed"].append("V2.8")
        res["passed"] = False
        res["n_failed"] += 1
    res["n_checks"] += 1
    res["n_run"] += 1
    res["code_same_as_run"] = code_fingerprint()[0] == man.get("code_sha256")
    res["run_id"] = man["run_id"]
    out = ROOT / "runs" / "verifications"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{man['run_id']}_{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    res["written_to"] = str(path)
    return res
