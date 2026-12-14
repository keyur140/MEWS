# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""End-to-end run, with a full run record:
data -> future-data audit -> backtest -> early-warning ranking ladder (with the blinded AI) -> the 12
confirmatory tests -> rigour checks -> latest forecasts -> Bayesian model -> scenarios -> outlooks ->
overstay -> root causes and options -> plain-language summaries (number-checked) -> triple verification
-> reports."""
from __future__ import annotations

import copy
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from . import audit, evaluate, guards, hypotheses, llm, narrate, outlook, overstay, ranking, recommend, report, rigor
from . import scenarios, verify
from .config import ROOT, load_config
from .data.harmonise import harmonise, load_processed
from .features import apply_holdout, corridor_panel, design
from .integrity import code_fingerprint, snapshot_fingerprint, verify_sha256sums
from .manifest import Run, load_authors
from .models import build_model


class StageError(RuntimeError):
    pass


def latest_snapshot() -> Path | None:
    snaps = sorted(p for p in (ROOT / "data" / "raw").glob("*") if p.is_dir() and (p / "SHA256SUMS").exists())
    return snaps[-1] if snaps else None


def fast_cfg(cfg: dict) -> dict:
    cfg = copy.deepcopy(cfg)
    cfg["evaluation"]["refit_every_months"] = 6
    cfg["models"]["lgbm_quantile"]["n_estimators"] = 150
    cfg["statistics"]["bootstrap_resamples"] = 300
    cfg["statistics"]["power_simulations"] = 100
    cfg["models"]["bayes_hnb"].update(draws=300, tune=300, chains=2)
    cfg["ranking"].update(rf_n_estimators=100, refit_every_months=6)
    cfg["llm"]["every_n_decision_months_exploratory"] = 12
    return cfg


def check_llm(stage: str, cfg: dict, synthetic: bool, use_llm: bool | None) -> None:
    """Confirmatory runs need both preregistered AI models, with the pinned model-file digests."""
    mode = llm.enabled_mode(cfg)
    if use_llm is False or mode == "off":
        return
    if mode == "required" or (stage == "confirmatory" and not synthetic):
        _, status = llm.make_clients(cfg, None)
        problems = (llm.check_pinned(status, cfg["prereg"].get("llm_model_digests") or {})
                    if stage == "confirmatory" and not synthetic
                    else [f"{k}: {v.get('reason')}" for k, v in status.items() if not v.get("available")])
        if problems:
            raise StageError("The local AI models are required for this run (hypothesis H5): " + "; ".join(problems)
                             + ". Install Ollama, run `ollama pull qwen2.5:7b` and `ollama pull llama3.1:8b`, then "
                             "`python -m mews llm-check`. To run without them, add --no-llm (H5 is then reported as "
                             "not testable and the run lists this as a deviation).")


def check_stage(stage: str, cfg: dict, snapshot: Path | None, synthetic: bool) -> None:
    if stage == "exploratory" or synthetic:
        return
    pr = cfg["prereg"]
    if not pr.get("osf_url"):
        raise StageError("Confirmatory run blocked: set osf_url in config/prereg_lock.yaml after submitting on OSF.")
    if snapshot is None:
        raise StageError("Confirmatory run needs a frozen data snapshot.")
    ok, problems = verify_sha256sums(snapshot)
    if not ok:
        raise StageError(f"Snapshot failed hash check: {problems[:5]}")
    if pr.get("data_snapshot_sha256") != snapshot_fingerprint(snapshot):
        raise StageError("Snapshot fingerprint does not match data_snapshot_sha256 in config/prereg_lock.yaml.")
    if pr.get("code_sha256") and pr["code_sha256"] != code_fingerprint()[0]:
        raise StageError("Code changed since preregistration (code_sha256 mismatch). Record a deviation or revert.")


def run(stage: str = "exploratory", snapshot: Path | None = None, synthetic: bool = False, fast: bool = False,
        with_bayes: bool = True, use_llm: bool | None = None, no_cap: bool = False,
        cap_multiple: float | None = None) -> Path:
    cfg = load_config()
    if fast:
        cfg = fast_cfg(cfg)
    if no_cap:  # v0.2.1 robustness check chosen by the author: same run without the 3x safety cap
        cfg["models"]["forecast_cap_multiple"] = None
    if cap_multiple:  # v0.2.2 sensitivity check chosen by the author: a different cap level (e.g. 10x)
        cfg["models"]["forecast_cap_multiple"] = float(cap_multiple)
    if not synthetic and snapshot is None:
        snapshot = latest_snapshot()
        if snapshot is None:
            raise StageError("No data snapshot found. Run `python -m mews fetch` first (or use --synthetic to test).")
    check_stage(stage, cfg, snapshot, synthetic)
    check_llm(stage, cfg, synthetic, use_llm)
    if use_llm is False:
        cfg["llm"]["enabled"] = False
    seed = cfg["project"]["seed"]
    h0 = cfg["evaluation"]["primary_horizon"]
    np.random.seed(seed)
    label = "_".join(x for x in ("fast" if fast else "", "robust_nocap" if no_cap else "",
                                 f"robust_cap{cap_multiple:g}x" if cap_multiple else "") if x)
    R = Run(stage, cfg, None if synthetic else snapshot, synthetic, label)
    R.log(f"MEWS run {R.id}")
    R.save_json("config_effective.json", {**cfg, "_run": {"stage": stage, "synthetic": synthetic, "fast": fast,
                                                          "llm": llm.enabled_mode(cfg)}})
    if use_llm is False and stage == "confirmatory" and not synthetic:
        R.save_json("deviations_this_run.json", [{"what": "run with --no-llm", "effect": "H5 not testable; the Holm "
                                                  "family has 10 tests instead of 12", "preregistered": False}])

    # 1. data
    if synthetic:
        from .synthetic import make_tables
        tables = make_tables(cfg, seed)
        quality = {"series": {k: {"rows": len(v)} for k, v in tables.items()}, "issues": [
            {"source": "all", "severity": "info", "message": "SYNTHETIC test data"}]}
        for k, v in tables.items():
            v.to_csv(R.dir / "tables" / f"input_{k}.csv", index=False)
    else:
        ok, problems = verify_sha256sums(snapshot)
        if not ok:
            raise StageError(f"Snapshot failed hash check: {problems[:5]}")
        proc = ROOT / "data" / "processed" / snapshot.name
        quality = harmonise(snapshot, cfg, proc)
        tables = load_processed(proc)
    R.save_json("tables/data_quality.json", quality)
    R.step("data", synthetic=synthetic, issues=len(quality.get("issues", [])))

    # 1b. future-data guard on the real input tables: the run stops if any feature can see the future
    la = guards.leakage_audit(tables, cfg, seed, extra_feature_fns=(ranking.audit_builder(cfg),))
    R.save_json("tables/leakage_audit.json", la)
    R.step("leakage_audit", passed=la["passed"], cutoffs=[p["cutoff"] for p in la["points"]])
    if not la["passed"]:
        R.finish({"failed": "future-data guard", "leakage_audit": la})
        raise RuntimeError(f"Future-data guard failed, run stopped: {la['points']}")

    # 2. panel and stage split
    panel_full = corridor_panel(tables, cfg)
    hold = cfg["holdout"]["start"]
    dev_from = pd.Timestamp(cfg["evaluation"]["dev_first_target"] + "-01")
    if stage == "exploratory":
        panel, cutoff = apply_holdout(panel_full, hold)
        eval_from, eval_to = dev_from, cutoff - pd.DateOffset(months=1)
    else:
        panel, cutoff = panel_full, pd.Timestamp(hold + "-01")
        eval_from, eval_to = cutoff, panel_full["month"].max()
    panel.to_csv(R.dir / "tables" / "panel.csv", index=False)
    missing = [c for c in cfg["corridors"] if c not in set(panel["corridor"])]
    R.step("panel", corridors=sorted(panel["corridor"].unique()), missing_corridors=missing,
           eval_from=str(eval_from.date()), eval_to=str(eval_to.date()))

    # 3. rolling-origin backtest
    fc = evaluate.backtest(panel, cfg, eval_from, eval_to, cfg["evaluation"]["horizons"], seed, R.log)
    fc.to_csv(R.dir / "tables" / "forecasts_backtest.csv.gz", index=False)
    scales = evaluate.corridor_scales(panel, dev_from)
    sc = evaluate.score(fc, cfg, scales) if not fc.empty else pd.DataFrame()
    summ = evaluate.summary_table(sc) if not sc.empty else pd.DataFrame()
    sc.to_csv(R.dir / "tables" / "scores_by_forecast.csv.gz", index=False)
    summ.to_csv(R.dir / "tables" / "scores_summary.csv", index=False)
    R.save_json("tables/mase_scales.json", scales)
    fhz = rigor.forecastable_horizon(sc, cfg) if not sc.empty else pd.DataFrame()
    fhz.to_csv(R.dir / "tables" / "forecastable_horizon.csv", index=False)
    R.step("backtest", n_forecasts=int(len(fc)),
           forecastable_horizon=fhz.groupby("corridor")["forecastable_horizon"].first().to_dict() if not fhz.empty else {})

    # 3b. early-warning ranking ladder (R, A, B1, B2, B and the name-blinded AI re-rank C)
    clients, llm_status = ({}, {}) if use_llm is False else llm.make_clients(cfg, R.dir)
    if not clients and use_llm is False:
        llm_status = {k: {"model": v, "available": False, "reason": "switched off for this run (--no-llm)"}
                      for k, v in cfg["llm"]["models"].items()}
    rows = ranking.build(tables, cfg, hide_from=cutoff if stage == "exploratory" else None)
    wm = cfg["ranking"]["window_months"]
    if stage == "exploratory":
        r_from, r_to = dev_from, cutoff - pd.DateOffset(months=wm + 1)
        step = cfg["llm"]["every_n_decision_months_exploratory"]
    else:
        r_from, r_to = cutoff, rows["origin"].max() if not rows.empty else cutoff
        step = cfg["llm"]["every_n_decision_months_confirmatory"]
    rk = ranking.evaluate(rows, cfg, r_from, r_to, seed, clients, step, R.log)
    if not rk["scores"].empty:
        rk["scores"].to_csv(R.dir / "tables" / "ranking_scores.csv", index=False)
        rk["orders"].to_csv(R.dir / "tables" / "ranking_orders.csv.gz", index=False)
    ladder = ranking.ladder_table(rk["scores"], cfg, seed)
    ladder.to_csv(R.dir / "tables" / "ranking_ladder.csv", index=False)
    R.save_json("tables/ranking_tuning.json", rk["tuning"])
    R.save_json("tables/ranking_blind_keys.json", rk["keys"])
    rlatest = ranking.latest_ranking(rows, cfg, seed, rk["tuning"])
    rlatest.to_csv(R.dir / "tables" / "ranking_latest.csv", index=False)
    for lab, st_ in rk["llm"].items():
        llm_status.setdefault(lab, {}).update(st_)
    R.save_json("tables/llm_models.json", llm_status)
    R.step("ranking", decision_months=len(rk["months"]), ai_step=step,
           ai={k: v.get("asked", 0) for k, v in rk["llm"].items()},
           ladder={r["model"]: round(r["ndcg"], 4) for r in ladder.to_dict(orient="records")} if not ladder.empty else {})

    # 4. hypotheses (one Holm family of 12 tests) + power
    hres = hypotheses.run_tests(sc, panel, cfg, rank=rk)
    R.save_json("tables/hypothesis_tests.json", hres)
    power = hypotheses.power_report(sc, cfg, rank=rk) if not sc.empty and stage == "exploratory" else {}
    R.save_json("tables/power_analysis.json", power)
    R.step("hypotheses", verdicts={k: v.get("supported") for k, v in hres["verdicts"].items()})

    # 4b. extra rigour (secondary): MCS, PIT calibration, robustness, seed stability
    extra = {}
    if not sc.empty:
        extra["mcs"] = rigor.mcs_all(sc, cfg)
        pit = rigor.pit(fc, cfg)
        pit_s = rigor.pit_summary(pit)
        pit_s.to_csv(R.dir / "tables" / "pit_calibration.csv", index=False)
        extra["robustness"] = rigor.robustness(sc, panel, cfg, rank=rk)
        seeds = rigor.seed_stability(panel, cfg, eval_from, eval_to, seed, cfg["robustness"]["seed_reps"], R.log)
        seeds.to_csv(R.dir / "tables" / "seed_stability.csv", index=False)
        extra["seed_stability"] = seeds.to_dict(orient="records")
        extra["pit"] = pit_s[pit_s["h"] == h0][["model", "n", "share_below_0.1", "share_above_0.9",
                                                "chi2_descriptive"]].to_dict(orient="records") if not pit_s.empty else []
        R.save_json("tables/rigour_checks.json", extra)
    R.step("rigour", mcs={k: v["mcs"] for k, v in extra.get("mcs", {}).items()})

    # 5. final models on all visible data + latest forecasts
    latest_rows, shap = [], {}
    qs = cfg["evaluation"]["quantiles"]
    for h in cfg["evaluation"]["horizons"]:
        d = design(panel, h, cfg["evaluation"]["surge_quantile"])
        obs = d[d["y"].notna()]
        if obs.empty:
            continue
        T = obs["target_month"].max()
        m = build_model(cfg["models"]["primary_model"], cfg, seed).fit(obs, panel, T)
        newest = d[d["origin"] == d.groupby("corridor")["origin"].transform("max")]
        Q = m.predict(newest)
        lr = newest[["corridor", "origin", "target_month"]].copy()
        lr["h"] = h
        lr[[f"q{q}" for q in qs]] = Q
        latest_rows.append(lr)
        if h == h0:
            lg = next(x for x in m.members if x.name == "lgbm_quantile")
            shap = lg.shap_importance(obs)
            nb = next(x for x in m.members if x.name == "nb_glm")
            R.save_json("tables/nb_glm_coefficients.json", nb.info)
            with open(R.dir / "models" / f"ensemble_h{h}.pkl", "wb") as fh:
                pickle.dump(m, fh)
    latest = pd.concat(latest_rows, ignore_index=True) if latest_rows else pd.DataFrame()
    latest.to_csv(R.dir / "tables" / "forecasts_latest.csv", index=False)
    R.save_json("tables/driver_importance_shap.json", shap)
    R.step("latest_forecasts", rows=int(len(latest)))

    # 6. Bayesian hierarchical model for driver inference (with convergence checks)
    if with_bayes and "bayes_hnb" in cfg["models"]["enabled"]:
        try:
            d = design(panel, h0, cfg["evaluation"]["surge_quantile"])
            bm = build_model("bayes_hnb", cfg, seed).fit(d[d["y"].notna()])
            R.save_json("tables/bayes_hnb_summary.json", bm.info)
            R.step("bayes_hnb", **{k: bm.info[k] for k in ("rhat_max", "ess_bulk_min", "divergences", "converged")})
        except Exception as exc:  # noqa: BLE001
            R.step("bayes_hnb", error=str(exc))

    # 7. scenarios
    smodels = scenarios.fit_scenario_models(panel, cfg, seed)
    h4 = hres.get("tests", {}).get("H4_ELASTICITY", {})
    scen = scenarios.default_scenarios(smodels, panel, h4)
    for k, v in scen.items():
        v.to_csv(R.dir / "tables" / f"scenario_{k}.csv", index=False)
    with open(R.dir / "models" / "scenario_models.pkl", "wb") as fh:
        pickle.dump({"models": smodels, "h4": h4}, fh)
    R.step("scenarios")

    # 8. origin -> destination outlooks
    od = outlook.run_outlooks(tables, cfg, cutoff if stage == "exploratory" else None, seed, R.log)
    for k in ("skill", "latest"):
        od[k].to_csv(R.dir / "tables" / f"od_{k}.csv", index=False)
    pp = od.get("pair_panel", pd.DataFrame())
    if not pp.empty:
        pp[["corridor", "origin_iso3", "destination", "month", "crossings", "conflict"]].rename(
            columns={"crossings": "applications"}).to_csv(R.dir / "tables" / "od_pair_panel.csv", index=False)
    for name in ("permits", "conflict", "wb"):
        if name in tables and tables[name] is not None:
            tables[name].to_csv(R.dir / "tables" / f"context_{name}.csv", index=False)
    R.step("outlooks", pairs=int(od["latest"]["corridor"].nunique()) if not od["latest"].empty else 0)

    # 9. overstay strand
    ov_df = tables.get("overstay") if synthetic else overstay.parse_pdfs(snapshot / "overstay") if (
        snapshot and (snapshot / "overstay").exists()) else pd.DataFrame()
    if stage == "exploratory" and not synthetic and ov_df is not None and not ov_df.empty:
        # v0.2.2: the locked period starts in 2019, so the exploratory stage uses fiscal years up to 2018 only
        lock_fy = int(str(cfg.get("holdout", {}).get("start", "2019-01"))[:4])  # holdout.start in config.yaml
        n_all = len(ov_df)
        ov_df = ov_df[pd.to_numeric(ov_df["fiscal_year"], errors="coerce") < lock_fy]
        audit.record("lock_guard", "overstay", f"kept fiscal years < {lock_fy}: {len(ov_df)} of {n_all} rows")
        cov = [c for c in ov_df.attrs.get("coverage", []) if int(c["fiscal_year"]) < lock_fy] if hasattr(ov_df, "attrs") else []
        R.save_json("tables/overstay_parse_check.json", {"note": "parsed country rows vs the TOTAL row printed in each DHS table",
                                                         "tables": cov})
    ov = overstay.nowcast(ov_df if ov_df is not None else pd.DataFrame())
    R.save_json("tables/overstay_scores.json", {k: v for k, v in ov.items() if k != "nowcast"})
    ov["nowcast"].to_csv(R.dir / "tables" / "overstay_nowcast.csv", index=False)
    R.step("overstay", **ov.get("scores", {}))

    # 10. root causes, early warning, briefs
    origins = sorted(set(cfg["origin_destination"]["origins"]) | {o for c in cfg["corridors"].values() for o in c["origins"]})
    press = recommend.pressure(tables, origins)
    press.to_csv(R.dir / "tables" / "pressure_index.csv", index=False)
    ew = recommend.early_warning(press, od["latest"], od.get("pair_panel", pd.DataFrame()),
                                 cfg["early_warning"]["pressure_z"], cfg["evaluation"]["surge_quantile"])
    ew.to_csv(R.dir / "tables" / "early_warning.csv", index=False)
    authors = load_authors()
    br = report.briefs(press, cfg["policy_options"], R.dir / "reports" / "briefs", authors)
    R.save_json("tables/recommendations.json", br)
    R.step("recommendations", flags=int(ew["flag"].sum()) if not ew.empty else 0)

    # 10b. plain-language summaries (AI draft when available, number-checked, else template)
    writer = next(iter(clients.values()), None) if cfg["llm"].get("narratives", True) else None
    narr = narrate.all_narratives(cfg, stage, synthetic, summ, latest, hres,
                                  int(ew["flag"].sum()) if not ew.empty else 0, fhz, writer)
    R.save_json("tables/narratives.json", narr)
    R.step("narratives", sources=sorted({n["source"] for n in narr}), all_checked_ok=all(n["check"]["ok"] for n in narr))

    # 10c. triple verification (provenance, independent recomputation, re-execution)
    ver = verify.run_checks(R.dir, cfg, tables, clients, quick=fast)
    R.save_json("verification.json", ver)
    R.step("verification", passed=ver["passed"], run=ver["n_run"], failed=ver["failed"], skipped=ver["n_skipped"])

    # 11. reports
    figs = report.figures(R.dir, panel, latest, summ, cfg, press, shap)
    s0 = summ[summ["h"] == h0] if not summ.empty else summ
    head = ["corridor", "model", "n", "wis", "mase", "cov80", "cov95", "skill_vs_naive"]
    ctx = {
        "run_id": R.id, "stage": stage, "synthetic": synthetic, "authors": authors,
        "data_sha": R.manifest.get("data_snapshot_sha256"), "code_sha": R.manifest["code_sha256"],
        "tests": hres.get("tests", {}), "verdicts": hres.get("verdicts", {}), "figures": figs,
        "summary_head": head,
        "summary_rows": [[report._fmt(v) for v in r] for r in s0[head].itertuples(index=False)] if not s0.empty else [],
        "ew_rows": [[r.corridor, r.h, report._fmt(r._6, 4), f"{report._fmt(r._5, 4)} to {report._fmt(r._7, 4)}", r.label,
                     "FLAG" if r.flag else ""] for r in ew.itertuples(index=False)] if not ew.empty else [],
        "quality": quality, "briefs": br[:12], "extra": extra,
        "verification": ver, "narratives": narr, "ladder": ladder.to_dict(orient="records") if not ladder.empty else [],
        "forecastable": fhz.to_dict(orient="records") if not fhz.empty else [], "llm_status": llm_status,
        "audit_counts": audit.counts(),
    }
    report.html_report(R.dir, ctx)
    report.pdf_report(R.dir, ctx)
    R.step("reports")
    mean_wis = sc.groupby("model")["swis"].mean().to_dict() if not sc.empty else {}
    fp = R.finish({"verdicts": hres.get("verdicts", {}), "mean_wis_by_model": mean_wis,
                   "eval_window": [str(eval_from.date()), str(eval_to.date())],
                   "ranking_ndcg_by_model": {r["model"]: r["ndcg"] for r in ctx["ladder"]},
                   "verification_passed": ver["passed"], "verification_failed": ver["failed"],
                   "llm_models": {k: {"model": v.get("model"), "digest": v.get("digest"), "available": v.get("available")}
                                  for k, v in llm_status.items()}})
    R.log(f"Run finished. Output fingerprint (SHA-256): {fp}")
    print(f"\nReports: {R.dir / 'reports'}")
    return R.dir
