# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""MEWS dashboard. Start with:  python -m mews app

Shows aggregate results only (totals by route and country). It holds no data on individuals.
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mews import scenarios  # noqa: E402
from mews.config import load_config  # noqa: E402
from mews.integrity import verify_sha256sums  # noqa: E402

st.set_page_config(page_title="MEWS dashboard", layout="wide")
CFG = load_config()
RUNS = ROOT / "runs"


def runs() -> list[Path]:
    return sorted((p for p in RUNS.glob("*") if (p / "manifest.json").exists()), reverse=True)


@st.cache_data
def table(run: str, name: str) -> pd.DataFrame:
    p = Path(run) / "tables" / name
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_csv(p)
    for c in ("month", "origin", "target_month"):
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


@st.cache_data
def js(run: str, name: str):
    p = Path(run) / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


all_runs = runs()
if not all_runs:
    st.title("MEWS dashboard")
    st.info("No runs yet. Run `python -m mews all` (real data) or `python -m mews run --synthetic` (pipeline test).")
    st.stop()

with st.sidebar:
    st.header("MEWS")
    run = st.selectbox("Run", [p.name for p in all_runs], help="Each run has its own frozen record.")
    RUN = str(RUNS / run)
    page = st.radio("Page", ["Overview", "Routes and forecasts", "Compare two countries", "World map",
                             "Outlooks and early warnings", "Root causes and options", "What-if scenarios",
                             "Model accuracy", "Early-warning ranking", "Overstay", "Verification and audit",
                             "Runs and integrity"])
    st.caption("Totals by route and country only. Scenarios are what-ifs, not predictions.")

man = js(RUN, "manifest.json")
a = man.get("authors", {})
if man.get("synthetic_data"):
    st.warning("SYNTHETIC TEST DATA. Nothing on these pages is a research result.")
VER = js(RUN, "verification.json")
if VER and not VER.get("passed", True):
    st.error(f"Verification FAILED for this run: {', '.join(VER.get('failed', []))}. See 'Verification and audit'.")
qcols = [f"q{q}" for q in CFG["evaluation"]["quantiles"]]

if page == "Overview":
    st.title("Open Migration Early-Warning and Scenario System")
    st.markdown(f"**{a.get('name', '')}** · [ORCID]({a.get('orcid', '')})  \n" + "  \n".join(a.get("affiliations", []))
                + f"  \n*{a.get('note', '')}*")
    c1, c2, c3 = st.columns(3)
    c1.metric("Stage", man.get("stage", ""))
    panel_step = next((x for x in man.get("steps", []) if x.get("step") == "panel"), {})
    c2.metric("Routes", len(panel_step.get("corridors", [])))
    c3.metric("Started (UTC)", man.get("started_utc", "")[:16])
    if VER:
        (st.success if VER.get("passed") else st.error)(
            f"Triple verification: {VER.get('n_run', 0)} checks run, {VER.get('n_failed', 0)} failed, "
            f"{VER.get('n_skipped', 0)} skipped.")
    narr = js(RUN, "tables/narratives.json")
    if narr:
        st.subheader("Plain-language summary")
        for n in narr:
            st.markdown(f"{n['text']}  \n<span style='color:#6b7280;font-size:12px'>{n['source']} · number check "
                        f"{'passed' if n['check']['ok'] else 'FAILED'}</span>", unsafe_allow_html=True)
    st.subheader("Hypotheses")
    for h, v in man.get("summary", {}).get("verdicts", {}).items():
        st.markdown(f"- **{h}**: {'supported' if v.get('supported') else 'not supported'}. {v.get('statement', '')}")
    st.subheader("Fingerprints (SHA-256)")
    st.code(f"data snapshot: {man.get('data_snapshot_sha256')}\ncode:          {man.get('code_sha256')}\n"
            f"config:        {man.get('config_sha256')}")

elif page == "Routes and forecasts":
    st.title("Routes: history and forecasts")
    panel, latest = table(RUN, "panel.csv"), table(RUN, "forecasts_latest.csv")
    c = st.selectbox("Route", panel["corridor"].unique(), format_func=lambda x: CFG["corridors"][x]["label"])
    p = panel[panel["corridor"] == c]
    f = latest[latest["corridor"] == c].sort_values("target_month")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=p["month"], y=p["crossings"], name="observed", line=dict(color="#333")))
    if not f.empty:
        fig.add_trace(go.Scatter(x=list(f["target_month"]) + list(f["target_month"][::-1]),
                                 y=list(f["q0.975"]) + list(f["q0.025"][::-1]), fill="toself", name="95% range",
                                 line=dict(width=0), fillcolor="rgba(42,111,219,0.15)"))
        fig.add_trace(go.Scatter(x=list(f["target_month"]) + list(f["target_month"][::-1]),
                                 y=list(f["q0.9"]) + list(f["q0.1"][::-1]), fill="toself", name="80% range",
                                 line=dict(width=0), fillcolor="rgba(42,111,219,0.3)"))
        fig.add_trace(go.Scatter(x=f["target_month"], y=f["q0.5"], name="median forecast", mode="lines+markers",
                                 line=dict(color="#2a6fdb")))
    fig.update_layout(height=460, yaxis_title="people per month", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)
    show = f[["target_month", "h", "q0.1", "q0.5", "q0.9"]].rename(columns={"h": "months ahead", "q0.1": "low (10%)",
                                                                          "q0.5": "median", "q0.9": "high (90%)"})
    st.dataframe(show.round(0), use_container_width=True)
    sk = table(RUN, "scores_summary.csv")
    if not sk.empty:
        s = sk[(sk["corridor"] == c) & (sk["model"] == CFG["models"]["primary_model"])][["h", "skill_vs_naive"]]
        st.caption("Skill vs the simple benchmark by horizon (above 0 = better than simple): "
                   + ", ".join(f"{int(r.h)} m: {r.skill_vs_naive:+.2f}" for r in s.itertuples()))

elif page == "Compare two countries":
    st.title("Compare two origin countries")
    od = table(RUN, "od_pair_panel.csv")
    press = table(RUN, "pressure_index.csv")
    permits = table(RUN, "context_permits.csv")
    if od.empty:
        st.info("No origin-destination data in this run.")
        st.stop()
    origins = sorted(od["origin_iso3"].unique())
    c1, c2, c3 = st.columns(3)
    o1 = c1.selectbox("Country A", origins, index=0)
    o2 = c2.selectbox("Country B", origins, index=min(1, len(origins) - 1))
    dests = sorted(od["destination"].unique())
    dsel = c3.multiselect("Destinations", dests, default=dests)
    sub = od[od["origin_iso3"].isin([o1, o2]) & od["destination"].isin(dsel)]
    g = sub.groupby(["origin_iso3", "month"], as_index=False)["applications"].sum()
    g["12-month average"] = g.groupby("origin_iso3")["applications"].transform(lambda s: s.rolling(12, 1).mean())
    st.subheader("Asylum applications (irregular and protection routes), monthly")
    st.plotly_chart(px.line(g, x="month", y="12-month average", color="origin_iso3", height=360), use_container_width=True)
    if not permits.empty:
        pr = permits[permits["origin"].isin([o1, o2]) & permits["destination"].isin(dsel)]
        pr = pr.groupby(["origin", "year"], as_index=False)["first_permits"].sum()
        st.subheader("Legal routes: first residence permits per year")
        st.plotly_chart(px.bar(pr, x="year", y="first_permits", color="origin", barmode="group", height=320),
                        use_container_width=True)
    if not press.empty:
        st.subheader("Pressures in each country (z-scores, higher = more pressure)")
        cols = [c for c in ("conflict", "inflation", "unemployment", "gdp_pc_growth", "political_stability", "food",
                            "pressure_index") if c in press]
        st.dataframe(press[press["iso3"].isin([o1, o2])].set_index("iso3")[cols].T.round(2), use_container_width=True)

elif page == "World map":
    st.title("Pressure in origin countries")
    press = table(RUN, "pressure_index.csv")
    if press.empty:
        st.info("No pressure index in this run.")
    else:
        fig = px.choropleth(press, locations="iso3", color="pressure_index", color_continuous_scale="OrRd",
                            range_color=(-2, 3), height=520, hover_data=[c for c in press.columns if c != "iso3"])
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Warning level: pressure index above {CFG['early_warning']['pressure_z']}.")

elif page == "Outlooks and early warnings":
    st.title("Origin to destination outlooks")
    ew = table(RUN, "early_warning.csv")
    sk = table(RUN, "od_skill.csv")
    if ew.empty:
        st.info("No outlooks in this run.")
    else:
        h = st.radio("Months ahead", sorted(ew["h"].unique()), horizontal=True)
        t = ew[ew["h"] == h].sort_values("q0.5", ascending=False)
        st.dataframe(t.rename(columns={"q0.1": "low", "q0.5": "median", "q0.9": "high"}).round(1), use_container_width=True)
        if not sk.empty:
            pooled = sk[sk["h"] == h]["pooled_skill"].iloc[0]
            st.caption(f"Pooled skill vs seasonal naive at {h} months: {pooled:+.2f}. Rows labelled 'outlook' have "
                       "no proven skill and should be read as rough direction only.")

elif page == "Root causes and options":
    st.title("Root causes and options for governments")
    rec = js(RUN, "tables/recommendations.json") or []
    if not rec:
        st.info("No recommendations in this run.")
    else:
        iso = st.selectbox("Origin country", [r["iso3"] for r in rec])
        r = next(x for x in rec if x["iso3"] == iso)
        st.metric("Pressure index", f"{r['pressure_index']:.2f}" if r["pressure_index"] is not None else "n/a")
        st.write("Rising pressures: " + (", ".join(r["rising"]) or "none above threshold"))
        if r["options"]:
            st.dataframe(pd.DataFrame(r["options"])[["option", "evidence", "driver_label", "z", "refs"]],
                         use_container_width=True)
        st.caption("Options are inputs for policy makers, ranked by strength of evidence. 'to_review' means the "
                   "evidence rating still needs author review.")

elif page == "What-if scenarios":
    st.title("What-if scenarios (not predictions)")
    p = Path(RUN) / "models" / "scenario_models.pkl"
    if not p.exists():
        st.info("No scenario models in this run.")
        st.stop()
    with open(p, "rb") as fh:
        sm = pickle.load(fh)
    panel = table(RUN, "panel.csv")
    c = st.selectbox("Route", panel["corridor"].unique(), format_func=lambda x: CFG["corridors"][x]["label"])
    st.subheader("1. Change a driver in origin countries")
    drv = st.selectbox("Driver", list(scenarios.SHOCKABLE))
    kind = scenarios.SHOCKABLE[drv]
    val = st.slider("Multiply by" if kind in ("log", "mult") else "Add (points)", 0.1 if kind != "add" else -10.0,
                    3.0 if kind != "add" else 10.0, 1.0 if kind != "add" else 0.0, 0.1)
    res = scenarios.driver_shock(sm["models"], c, drv, val)
    st.dataframe(res.round(1), use_container_width=True)
    st.subheader("2. Add legal places")
    recent = panel[(panel["corridor"] == c)].dropna(subset=["crossings"]).tail(12)
    base, deaths = float(recent["crossings"].mean()), float(recent["dead_missing"].mean())
    places = st.slider("Legal places per month", 0, int(max(base, 100)), int(0.2 * base))
    h4 = sm.get("h4", {})
    if "elasticity" in h4:
        t = scenarios.legal_routes(base, deaths, places, h4["elasticity"], tuple(h4["ci95"]))
        st.dataframe(t.round(1), use_container_width=True)
        st.caption(f"Deaths elasticity from H4: {h4['elasticity']:.2f} (95% CI {h4['ci95'][0]:.2f} to {h4['ci95'][1]:.2f}). "
                   "The substitution share is an assumption, shown as a range.")

elif page == "Model accuracy":
    st.title("Model accuracy and rigour checks")
    sk = table(RUN, "scores_summary.csv")
    if not sk.empty:
        fig = px.line(sk[sk["model"] == CFG["models"]["primary_model"]], x="h", y="skill_vs_naive", color="corridor",
                      markers=True, height=360, labels={"h": "months ahead", "skill_vs_naive": "skill vs simple"})
        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, use_container_width=True)
        hsel = st.radio("Horizon", sorted(sk["h"].unique()), horizontal=True)
        st.dataframe(sk[sk["h"] == hsel].round(3), use_container_width=True)
    ht = js(RUN, "tables/hypothesis_tests.json")
    if ht:
        st.subheader("Confirmatory tests (Holm-corrected)")
        st.dataframe(pd.DataFrame(ht["tests"]).T[["test", "n", "p", "p_holm", "reject"]], use_container_width=True)
    rg = js(RUN, "tables/rigour_checks.json")
    if rg:
        st.subheader("Model Confidence Set (10%)")
        st.json({k: v["mcs"] for k, v in rg.get("mcs", {}).items()})
        st.subheader("Robustness")
        st.json({k: v["verdicts"] for k, v in rg.get("robustness", {}).items()})
    pit = table(RUN, "pit_calibration.csv")
    if not pit.empty:
        st.subheader("Calibration (PIT histogram, primary horizon)")
        h0 = CFG["evaluation"]["primary_horizon"]
        m = st.selectbox("Model", pit["model"].unique())
        row = pit[(pit["model"] == m) & (pit["h"] == h0)]
        if not row.empty:
            st.bar_chart(pd.Series([row[f"bin{i}"].iloc[0] for i in range(10)], index=[f"{i/10:.1f}" for i in range(10)]))

elif page == "Overstay":
    st.title("Overstay nowcast (published DHS tables)")
    ov = table(RUN, "overstay_nowcast.csv")
    sc = js(RUN, "tables/overstay_scores.json")
    st.json(sc)
    if not ov.empty:
        st.dataframe(ov.sort_values("nowcast_rate_pct", ascending=False).round(2), use_container_width=True)

elif page == "Early-warning ranking":
    st.title("Early-warning ranking: which pairs surge in the next 6 months?")
    st.caption("Each origin-to-destination pair is ranked by how likely it is to have at least one month above its own "
               "surge level (90th percentile of its past) in the next 6 months. Totals only, no individuals.")
    lad = table(RUN, "ranking_ladder.csv")
    if lad.empty:
        st.info("No ranking in this run (no origin-destination data).")
    else:
        st.subheader("Model ladder (higher is better)")
        st.dataframe(lad.round(3), use_container_width=True)
        rs = table(RUN, "ranking_scores.csv")
        if not rs.empty:
            fig = px.line(rs.sort_values("origin"), x="origin", y="ndcg", color="model", markers=True,
                          labels={"origin": "decision month", "ndcg": "NDCG@25"})
            st.plotly_chart(fig, use_container_width=True)
        tests = js(RUN, "tables/hypothesis_tests.json").get("tests", {})
        h5 = {k: v for k, v in tests.items() if k.startswith("H5")}
        if h5:
            st.subheader("H5: does the name-blinded AI improve on gradient boosting?")
            st.dataframe(pd.DataFrame(h5).T[[c for c in ("n", "mean_ndcg_model", "mean_ndcg_benchmark", "ndcg_gain",
                                                          "fallback_months", "p", "p_holm", "reject", "note")
                                              if c in pd.DataFrame(h5).T]], use_container_width=True)
    lt = table(RUN, "ranking_latest.csv")
    if not lt.empty:
        st.subheader("Latest early-warning list (rung B)")
        st.dataframe(lt[["rank", "pair", "surge_probability", "window"]].head(30).round(3), use_container_width=True)
    llm_models = js(RUN, "tables/llm_models.json")
    if llm_models:
        st.subheader("Local AI models used")
        st.json(llm_models)

elif page == "Verification and audit":
    st.title("Verification and audit trail")
    if VER:
        (st.success if VER.get("passed") else st.error)(
            f"{VER.get('n_run', 0)} checks run, {VER.get('n_failed', 0)} failed, {VER.get('n_skipped', 0)} skipped")
        v = pd.DataFrame(VER.get("checks", []))
        if not v.empty:
            v["result"] = v["passed"].map({True: "pass", False: "FAIL"}).fillna("skipped")
            st.dataframe(v[["id", "layer", "what", "result", "detail"]], use_container_width=True, hide_index=True)
    st.caption("Re-check any finished run later with: python -m mews verify-run <run folder>")
    st.subheader("Audit counts")
    st.json(man.get("audit_counts", {}))
    ap = Path(RUN) / "logs" / "audit.jsonl"
    if ap.exists():
        recs = [json.loads(x) for x in ap.read_text(encoding="utf-8").splitlines() if x.strip()]
        if recs:
            st.dataframe(pd.DataFrame(recs)[["utc", "kind", "component", "detail"]], use_container_width=True, hide_index=True)
    lp = Path(RUN) / "logs" / "llm_calls.jsonl"
    if lp.exists():
        calls = [json.loads(x) for x in lp.read_text(encoding="utf-8").splitlines() if x.strip()]
        st.subheader(f"AI calls ({len(calls)})")
        st.dataframe(pd.DataFrame(calls)[["utc", "purpose", "model_label", "digest", "cached", "prompt_sha256",
                                          "response_sha256", "seconds"]], use_container_width=True, hide_index=True)
    la = js(RUN, "tables/leakage_audit.json")
    if la:
        st.subheader("Future-data audit")
        (st.success if la.get("passed") else st.error)("passed" if la.get("passed") else "FAILED")
        st.json(la)

elif page == "Runs and integrity":
    st.title("Runs and integrity")
    idx = RUNS / "index.csv"
    if idx.exists():
        st.dataframe(pd.read_csv(idx), use_container_width=True)
    if st.button("Verify this run's files against SHA256SUMS"):
        ok, problems = verify_sha256sums(Path(RUN))
        (st.success if ok else st.error)("All files match." if ok else f"Problems: {problems[:20]}")
    st.subheader("Difference from previous run")
    st.json(man.get("diff_vs_previous", {}))
    st.subheader("Environment")
    st.json(man.get("environment", {}))
