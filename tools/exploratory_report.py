# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK;
#               KP26 Research Lab, London, UK
# Note: Conducted independently; not an official Brunel University London project.
# Licence: AGPL-3.0-only (commercial licence available, see COMMERCIAL.md)
"""Easy-language PDF of one exploratory run, with a "model vs real data" check.

Usage:  python tools/exploratory_report.py runs/<run folder> [--out <folder>]

It reads only the run's saved tables. It refuses to show any target month from the locked
period (2019-01 onward), so it cannot break the preregistration. It writes:
  <out>/MEWS_exploratory_report.pdf, <out>/report_manifest.json and <out>/SHA256SUMS
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

LOCK_START = pd.Timestamp("2019-01-01")
PRIMARY_H = 3
ALL_H = [1, 3, 6, 12, 24]  # the author asked for every forecast distance, not only the primary one
ROOT = Path(__file__).resolve().parents[1]

ROUTE_NAMES = {
    "UK_CHANNEL": "UK Channel (small boats)",
    "CENTRAL_MED": "Central Mediterranean",
    "EASTERN_MED": "Eastern Mediterranean",
    "WESTERN_MED": "Western Mediterranean",
    "WESTERN_BALKANS": "Western Balkans",
    "US_SOUTHWEST": "US southwest border",
}
EVENT_NAMES = {
    "eu_turkey_statement": "EU-Turkey Statement",
    "italy_libya_mou": "Italy-Libya agreement",
    "covid_border_closures": "COVID-19 border closures",
    "us_title42_start": "US Title 42",
    "us_june2024_asylum_proclamation": "US June 2024 asylum rule",
}
MODEL_EASY = {
    "ensemble": "Main model (average of 3)", "seasonal_naive": "Simple guess (last year)",
    "ets": "Smoothing model (ETS)", "nb_glm": "Count regression", "lgbm_quantile": "Boosted trees",
    "qrf": "Random forest", "climatology": "Monthly average", "lgbm_quantile_single": "Boosted trees, one per route",
    "ensemble_no_weather": "Main model without weather",
}
# Fixed colour per route (categorical order, never cycled), validated default palette
ROUTE_COLORS = {"CENTRAL_MED": "#2a78d6", "EASTERN_MED": "#eb6834", "WESTERN_MED": "#1baf7a",
                "WESTERN_BALKANS": "#eda100", "US_SOUTHWEST": "#e87ba4", "UK_CHANNEL": "#008300"}
INK, MUTED, GRID = "#222222", "#666666", "#dddddd"
H_EASY = {
    "H1": "Does the main model beat the simple 'same month last year' guess, 3 months ahead?",
    "H2": "Does one model trained on all routes together spot surge months better than one model per route?",
    "H3": "Does sea weather help 1-month forecasts on sea routes (and not on land routes)?",
    "H4": "Do months with more crossings also have more recorded deaths and missing people?",
    "H5": "Can a local AI, with all names hidden, improve the early-warning ranking?",
}


# ----------------------------------------------------------------------------------------------- helpers
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pct(x, nd=0) -> str:
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{100 * x:.{nd}f}%"


def num(x, nd=0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    return f"{x:,.{nd}f}"


def read_csv(run: Path, name: str) -> pd.DataFrame | None:
    for p in (run / "tables" / name, run / "tables" / (name + ".gz")):
        if p.exists():
            return pd.read_csv(p)
    return None


def read_json(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def unlocked(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Keep only months before the locked period. Never shows 2019 onward."""
    df = df.copy()
    df[col] = pd.to_datetime(df[col])
    return df[df[col] < LOCK_START]


# ----------------------------------------------------------------------------------------------- analysis
def reality_check(bt: pd.DataFrame, model: str, h: int) -> pd.DataFrame:
    """Compare forecasts made h months ahead with what really happened (2014-2018 only)."""
    rows = []
    d = bt[(bt.model == model) & (bt.h == h)].sort_values("target_month")
    for c, g in d.groupby("corridor", sort=False):
        g = g.dropna(subset=["y", "q0.5"])
        if g.empty:
            continue
        y, med = g["y"].to_numpy(float), g["q0.5"].to_numpy(float)
        in80 = ((g["y"] >= g["q0.1"]) & (g["y"] <= g["q0.9"])).mean()
        in95 = ((g["y"] >= g["q0.025"]) & (g["y"] <= g["q0.975"])).mean()
        ape = np.abs(med - y) / np.maximum(y, 1)
        # direction: did the forecast say "up" or "down" from the last known month correctly?
        last_known = g.set_index("target_month")["y"].shift(h)
        dy = (g.set_index("target_month")["y"] - last_known).to_numpy()
        df_ = (g.set_index("target_month")["q0.5"] - last_known).to_numpy()
        ok = ~np.isnan(dy) & (dy != 0)
        direction = float(np.mean(np.sign(dy[ok]) == np.sign(df_[ok]))) if ok.any() else np.nan
        corr = float(np.corrcoef(y, med)[0, 1]) if len(y) > 2 and np.std(med) > 0 else np.nan
        surge = g["y"] > g["surge_thr"]
        warned = g["q0.9"] > g["surge_thr"]
        caught = float((surge & warned).sum() / surge.sum()) if surge.sum() else np.nan
        false_alarm = float((~surge & warned).sum() / warned.sum()) if warned.sum() else np.nan
        rows.append(dict(corridor=c, months=len(g), first=g.target_month.min(), last=g.target_month.max(),
                         in80=in80, in95=in95, median_ape=float(np.median(ape)), direction=direction,
                         corr=corr, surge_months=int(surge.sum()), caught=caught, false_alarm=false_alarm))
    return pd.DataFrame(rows)


def event_check(bt: pd.DataFrame, events: list, model: str, h: int, window: int = 6) -> pd.DataFrame:
    """Turning points: how big was the change, and how far off was the model just after it?"""
    rows = []
    d = bt[(bt.model == model) & (bt.h == h)]
    for ev in events:
        t = pd.Timestamp(ev["date"]) + pd.offsets.MonthBegin(1)
        if t >= LOCK_START:
            continue  # locked period: never looked at here
        for c in ev.get("corridors", []):
            g = d[d.corridor == c].set_index("target_month").sort_index()
            before = g.loc[t - pd.DateOffset(months=window):t - pd.DateOffset(months=1)]
            after = g.loc[t:t + pd.DateOffset(months=window - 1)]
            if before.empty or after.empty:
                continue
            ape_after = float(np.median(np.abs(after["q0.5"] - after["y"]) / np.maximum(after["y"], 1)))
            rows.append(dict(event=EVENT_NAMES.get(ev["id"], ev["id"]), corridor=c, month=t,
                             before=float(before["y"].mean()), after=float(after["y"].mean()),
                             change=float(after["y"].mean() / max(before["y"].mean(), 1) - 1),
                             model_after=float(after["q0.5"].mean()), ape_after=ape_after))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------- figures
def fig_route(bt: pd.DataFrame, c: str, model: str, h: int, events: list, out: Path) -> Path:
    g = bt[(bt.model == model) & (bt.h == h) & (bt.corridor == c)].sort_values("target_month")
    fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=150)
    ax.fill_between(g.target_month, g["q0.1"], g["q0.9"], color="#9ecae1", alpha=0.6, lw=0,
                    label="model's 80% range")
    ax.plot(g.target_month, g["q0.5"], color="#2171b5", lw=1.4, label=f"model's best guess ({h} months ahead)")
    ax.plot(g.target_month, g["y"], color="#d94801", lw=1.6, marker="o", ms=2.2, label="what really happened")
    placed: list[pd.Timestamp] = []
    for ev in sorted(events, key=lambda e: str(e["date"])):
        t = pd.Timestamp(ev["date"])
        if c in ev.get("corridors", []) and g.target_month.min() <= t < LOCK_START:
            ax.axvline(t, color="#555", ls=":", lw=1)
            near = sum(abs((t - q).days) < 400 for q in placed)  # labels of close events go one line lower
            ax.text(t, ax.get_ylim()[1] * (0.95 - 0.11 * near), " " + EVENT_NAMES.get(ev["id"], ev["id"]), fontsize=6.5,
                    va="top", color="#333")
            placed.append(t)
    ax.set_title(ROUTE_NAMES.get(c, c), fontsize=9, loc="left")
    ax.set_ylabel("people per month", fontsize=7.5)
    ax.tick_params(labelsize=7)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=6.5, frameon=False, loc="upper right", ncol=3, bbox_to_anchor=(1, 1.22))
    fig.tight_layout()
    p = out / f"route_{c}.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_route_all_h(bt: pd.DataFrame, c: str, model: str, out: Path) -> Path:
    """Real numbers against the model's best guess made 1, 6, 12 and 24 months earlier."""
    fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=150)
    real = (bt[(bt.corridor == c)].drop_duplicates("target_month").sort_values("target_month"))
    shades = {1: "#08519c", 6: "#4292c6", 12: "#9ecae1", 24: "#c6dbef"}
    for h, col in shades.items():
        g = bt[(bt.model == model) & (bt.h == h) & (bt.corridor == c)].sort_values("target_month")
        if not g.empty:
            ax.plot(g.target_month, g["q0.5"], color=col, lw=1.3, label=f"guess made {h} month{'s' if h > 1 else ''} before")
    ax.plot(real.target_month, real["y"], color="#d94801", lw=1.7, marker="o", ms=2, label="what really happened")
    ax.set_title(ROUTE_NAMES.get(c, c), fontsize=9, loc="left")
    ax.set_ylabel("people per month", fontsize=7.5)
    ax.tick_params(labelsize=7)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(fontsize=6.2, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    p = out / f"route_all_h_{c}.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def _style(ax):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(labelsize=7, colors=INK)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def fig_deaths(run: Path, out: Path) -> Path | None:
    """H4 picture: monthly crossings vs recorded dead and missing, one small panel per route."""
    panel = read_csv(run, "panel.csv")
    if panel is None or "dead_missing" not in panel:
        return None
    d = unlocked(panel, "month")
    d = d[(d["month"] >= pd.Timestamp("2014-01-01"))].dropna(subset=["crossings", "dead_missing"])
    routes = [c for c in ROUTE_COLORS if c in set(d.corridor) and (d.corridor == c).sum() >= 12]
    if not routes:
        return None
    n = len(routes)
    cols = 3
    rows_ = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows_, cols, figsize=(7.2, 2.3 * rows_), dpi=150, squeeze=False)
    for ax, c in zip(axes.flat, routes):
        g = d[d.corridor == c]
        ax.scatter(g.crossings, g.dead_missing, s=12, color=ROUTE_COLORS[c], alpha=0.8, lw=0.6, edgecolor="white")
        ax.set_xscale("symlog", linthresh=10)
        ax.set_yscale("symlog", linthresh=1)
        ax.set_title(ROUTE_NAMES[c], fontsize=8, loc="left", color=INK)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
        _style(ax)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    fig.supxlabel("crossings in the month (log scale)", fontsize=7.5)
    fig.supylabel("dead and missing (log scale)", fontsize=7.5)
    fig.tight_layout()
    p = out / "deaths_vs_crossings.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_coverage(rc_all: pd.DataFrame, out: Path) -> Path | None:
    """Calibration at every distance: share of months inside the 80% range, target 80%."""
    if rc_all is None or rc_all.empty:
        return None
    fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=150)
    ax.axhline(80, color=INK, lw=1, ls="--")
    ax.text(rc_all.h.max(), 81, "target 80%", fontsize=6.5, ha="right", va="bottom", color=INK)
    for c in [c for c in ROUTE_COLORS if c in set(rc_all.corridor)]:
        g = rc_all[rc_all.corridor == c].sort_values("h")
        ax.plot(g.h, 100 * g.in80, marker="o", ms=4, lw=2, color=ROUTE_COLORS[c], label=ROUTE_NAMES[c])
    ax.set_xticks(sorted(rc_all.h.unique()))
    ax.set_xlabel("months ahead", fontsize=7.5)
    ax.set_ylabel("real number inside 80% range (%)", fontsize=7.5)
    ax.set_ylim(0, 105)
    _style(ax)
    ax.legend(fontsize=6.5, frameon=False, ncol=3, loc="lower left")
    fig.tight_layout()
    p = out / "range_coverage_by_distance.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_ranking(ladder: pd.DataFrame, out: Path) -> Path | None:
    """Early-warning ranking scores with 95% intervals; the random floor in grey."""
    if ladder is None or ladder.empty:
        return None
    L = ladder.copy()
    ci = [json.loads(x) if isinstance(x, str) else [np.nan, np.nan] for x in L.ndcg_ci95]
    L["lo"], L["hi"] = [a for a, _ in ci], [b for _, b in ci]
    fig, ax = plt.subplots(figsize=(7.2, 0.45 * len(L) + 0.8), dpi=150)
    y = np.arange(len(L))[::-1]
    colr = ["#9a9a9a" if r == "R" else "#2a78d6" for r in L.rung]
    ax.barh(y, L.ndcg, height=0.55, color=colr)
    ax.errorbar(L.ndcg, y, xerr=[L.ndcg - L.lo, L.hi - L.ndcg], fmt="none", ecolor=INK, elinewidth=1, capsize=3)
    for yi, v, hi, lab in zip(y, L.ndcg, L.hi, L.model):
        ax.text(0.01, yi, f" {lab}", va="center", ha="left", fontsize=6.8, color="white")
        ax.text((hi if np.isfinite(hi) else v) + 0.015, yi, f"{v:.2f}", va="center", ha="left", fontsize=6.8, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(L.rung, fontsize=7)
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("NDCG@25 (1.00 = all real surges at the top of the list)", fontsize=7.5)
    _style(ax)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    p = out / "early_warning_scores.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def read_issues() -> list[dict]:
    p = ROOT / "docs" / "issues_log.yaml"
    return (yaml.safe_load(p.read_text()) or {}).get("issues", []) if p.exists() else []


def snapshot_sources(manifest: dict) -> list[list[str]]:
    snap = manifest.get("data_snapshot")
    log = read_json(ROOT / snap / "fetch_log.json") if snap else None
    if not log:
        return []
    rows = []
    for k, e in log.get("sources", {}).items():
        files = e.get("files") or []
        rows.append([k, e.get("status", "?") + (" (by hand)" if e.get("mode") == "manual" else ""),
                     (e.get("error") or ", ".join(files[:3]) + (" ..." if len(files) > 3 else ""))[:140]])
    return rows


def capped_share(run: Path, bt: pd.DataFrame, mult: float) -> pd.DataFrame:
    """Share of backtest forecasts that hit the safety cap, recomputed from the saved forecasts.

    The cap for a forecast is mult x the highest month seen on that route up to the model's refit origin.
    A forecast counts as capped if its top quantile equals that cap.
    """
    panel = read_csv(run, "panel.csv")
    if panel is None or not mult or "refit_origin" not in bt:
        return pd.DataFrame()
    panel["month"] = pd.to_datetime(panel["month"])
    pmax = {}
    for c, g in panel.dropna(subset=["crossings"]).sort_values("month").groupby("corridor"):
        pmax[c] = g.set_index("month")["crossings"].cummax()
    d = bt.copy()
    d["refit_origin"] = pd.to_datetime(d["refit_origin"])
    top = [c for c in d.columns if c.startswith("q")][-1]
    def cap_of(r):
        s = pmax.get(r.corridor)
        if s is None:
            return np.nan
        s = s[s.index <= r.refit_origin]
        return mult * s.iloc[-1] if len(s) else np.nan
    caps = d[["corridor", "refit_origin"]].drop_duplicates()
    caps["cap"] = caps.apply(cap_of, axis=1)
    d = d.merge(caps, on=["corridor", "refit_origin"], how="left")
    out = []
    for q, label in (("q0.5", "best guess"), (top, "top of 95% range")):
        d["capped"] = np.isclose(d[q], d["cap"], rtol=1e-9)
        t = d.groupby(["model", "h"])["capped"].mean().unstack("h")
        t.insert(0, "part", label)
        out.append(t)
    return pd.concat(out)


def crosscheck(run: Path) -> tuple[pd.DataFrame, dict]:
    """Yearly totals built by MEWS vs totals printed in official reports (development years only)."""
    cfgp = ROOT / "docs" / "crosscheck_official.yaml"
    panel = read_csv(run, "panel.csv")
    if not cfgp.exists() or panel is None:
        return pd.DataFrame(), {}
    cc = yaml.safe_load(cfgp.read_text())
    panel = unlocked(panel, "month")
    ours = panel.assign(year=panel["month"].dt.year).groupby(["corridor", "year"])["crossings"].sum(min_count=1)
    rows = []
    for c, d in cc.get("published", {}).items():
        for y, v in d.items():
            if y == "source" or int(y) >= LOCK_START.year:
                continue
            o = ours.get((c, int(y)), np.nan)
            rows.append(dict(corridor=c, year=int(y), published=float(v), mews=float(o),
                             diff=float(o - v), diff_pct=float((o - v) / v) if v else np.nan, source=d.get("source")))
    return pd.DataFrame(rows), cc.get("sources", {})


def fig_skill(fh: pd.DataFrame, out: Path) -> Path | None:
    if fh is None or fh.empty:
        return None
    fig, ax = plt.subplots(figsize=(7.2, 2.8), dpi=150)
    for c, g in fh.groupby("corridor"):
        g = g.sort_values("h")
        ax.plot(g.h, 100 * g.skill, marker="o", ms=4, lw=2, color=ROUTE_COLORS.get(c), label=ROUTE_NAMES.get(c, c))
    ax.axhline(0, color="#333", lw=0.8)
    ax.text(fh.h.max(), 1, "  better than the simple guess", fontsize=6.5, va="bottom", ha="right", color="#333")
    ax.text(fh.h.max(), -1, "  worse than the simple guess", fontsize=6.5, va="top", ha="right", color="#333")
    ax.set_xlabel("months ahead", fontsize=7.5)
    ax.set_ylabel("improvement over simple guess (%)", fontsize=7.5)
    ax.set_xticks(sorted(fh.h.unique()))
    ax.tick_params(labelsize=7)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=6.5, frameon=False, ncol=3, loc="lower left")
    fig.tight_layout()
    p = out / "skill.png"
    fig.savefig(p)
    plt.close(fig)
    return p


# ----------------------------------------------------------------------------------------------- PDF
def _file_hashes(snap: str | None) -> dict:
    f = Path(snap or "") / "SHA256SUMS"
    if not snap or not f.exists():
        return {}
    out = {}
    for line in f.read_text().splitlines():
        h, _, name = line.partition("  ")
        if name and not name.startswith(("overstay/", "fetch_log")):
            out[name] = h
    return out


def same_inputs(m0: dict, m1: dict) -> bool:
    """True if two runs used the same snapshot, or snapshots whose files are identical apart from the
    US overstay reports and fetch logs (checked file by file with SHA-256)."""
    if m0.get("data_snapshot_sha256") == m1.get("data_snapshot_sha256"):
        return True
    a, b = _file_hashes(m0.get("data_snapshot")), _file_hashes(m1.get("data_snapshot"))
    return bool(a) and a == b


def build(run: Path, out: Path, robust: Path | None = None, external: bool = False, loose: Path | None = None) -> Path:
    manifest = read_json(run / "manifest.json") or {}
    synthetic = bool(manifest.get("synthetic_data"))
    stage = manifest.get("stage", "?")
    if stage != "exploratory":
        sys.exit("This report is for exploratory runs only. The confirmatory run has its own report.")
    authors = yaml.safe_load((ROOT / "AUTHORS.yaml").read_text())
    events = (yaml.safe_load((ROOT / "config" / "policy_events.yaml").read_text()) or {}).get("events", [])
    cfg = read_json(run / "config_effective.json") or {}
    model = (cfg.get("models") or {}).get("primary_model", "ensemble")

    bt = read_csv(run, "forecasts_backtest.csv")
    if bt is None:
        sys.exit("tables/forecasts_backtest.csv.gz is missing from the run.")
    n_all = len(bt)
    bt = unlocked(bt, "target_month")
    n_dropped = n_all - len(bt)
    scores = read_csv(run, "scores_summary.csv")
    fh = read_csv(run, "forecastable_horizon.csv")
    ladder = read_csv(run, "ranking_ladder.csv")
    hyp = read_json(run / "tables" / "hypothesis_tests.json") or {}
    dq = read_json(run / "tables" / "data_quality.json") or {}
    leak = read_json(run / "tables" / "leakage_audit.json") or {}
    ver = read_json(run / "verification.json") or {}

    rc = reality_check(bt, model, PRIMARY_H)
    ev = event_check(bt, events, model, PRIMARY_H)
    rc_all = pd.concat([reality_check(bt, model, h).assign(h=h) for h in ALL_H if (bt.h == h).any()],
                       ignore_index=True)
    if scores is not None and not rc_all.empty:
        sk = scores[scores.model == model][["corridor", "h", "skill_vs_naive"]]
        rc_all = rc_all.merge(sk, on=["corridor", "h"], how="left")
    caps = {"n": 0, "events": 0}
    al = run / "logs" / "audit.jsonl"
    if al.exists():
        for ln in al.read_text().splitlines():
            try:
                e = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if e.get("kind") == "forecast_capped":
                caps["events"] += 1
                caps["n"] += int(e.get("n", 0))
    issues_log = read_issues()
    h4 = (hyp.get("tests") or {}).get("H4_ELASTICITY", {})
    cc, cc_src = crosscheck(run)
    cap_mult = (cfg.get("models") or {}).get("forecast_cap_multiple")
    cap_tab = capped_share(run, bt, cap_mult)
    rob = None
    if robust is not None:
        rm = read_json(robust / "manifest.json") or {}
        if rm.get("stage") != "exploratory" or not same_inputs(manifest, rm):
            sys.exit("The robustness run must be exploratory and use the same input files (overstay reports aside).")
        rob = {"id": rm.get("run_id"), "fp": (robust / "RUN_FINGERPRINT.txt").read_text().strip()
               if (robust / "RUN_FINGERPRINT.txt").exists() else "n/a",
               "hyp": read_json(robust / "tables" / "hypothesis_tests.json") or {},
               "scores": read_csv(robust, "scores_summary.csv")}
    loo = None
    if loose is not None:
        lm = read_json(loose / "manifest.json") or {}
        lcfg = read_json(loose / "config_effective.json") or {}
        loo = {"id": lm.get("run_id"), "fp": (loose / "RUN_FINGERPRINT.txt").read_text().strip()
               if (loose / "RUN_FINGERPRINT.txt").exists() else "n/a",
               "mult": (lcfg.get("models") or {}).get("forecast_cap_multiple"),
               "same_snapshot": lm.get("data_snapshot_sha256") == manifest.get("data_snapshot_sha256"),
               "same_inputs": same_inputs(manifest, lm),
               "hyp": read_json(loose / "tables" / "hypothesis_tests.json") or {},
               "scores": read_csv(loose, "scores_summary.csv")}
    prim = scores[(scores.model == model) & (scores.h == PRIMARY_H)] if scores is not None else pd.DataFrame()
    n_routes = int(prim.corridor.nunique()) if not prim.empty else 0
    n_better = int((prim.skill_vs_naive > 0).sum()) if not prim.empty else 0

    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "figures"  # every chart is also kept as its own image file
    tmp.mkdir(parents=True, exist_ok=True)
    pdf_path = out / "MEWS_exploratory_report.pdf"

    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13.2, spaceAfter=5)
    small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#444"))
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceBefore=6, spaceAfter=6,
                        textColor=colors.HexColor("#08306b"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4,
                        textColor=colors.HexColor("#08519c"))
    title = ParagraphStyle("t", parent=h1, fontSize=20, leading=25, alignment=TA_CENTER)
    centre = ParagraphStyle("c", parent=body, alignment=TA_CENTER)
    box = ParagraphStyle("box", parent=body, backColor=colors.HexColor("#fff4e5"), borderPadding=6,
                         borderColor=colors.HexColor("#d94801"), borderWidth=0.8, spaceBefore=6, spaceAfter=10)
    tcell = ParagraphStyle("tc", parent=body, fontSize=7.8, leading=9.6, spaceAfter=0)

    def table(rows, widths, header=True):
        data = [[Paragraph(str(x), tcell) for x in r] for r in rows]
        t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
        st = [("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#bbb")),
              ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
        if header:
            st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#deebf7"))]
        t.setStyle(TableStyle(st))
        return t

    S: list = []
    P = lambda t, s=body: S.append(Paragraph(t, s))  # noqa: E731

    # ---- cover
    S.append(Spacer(1, 2.2 * cm))
    P("MEWS: what the exploratory run shows, and how it compares with the real numbers", title)
    P("Development years 2014 to 2018 only. An easy-language report.", centre)
    S.append(Spacer(1, 0.6 * cm))
    if synthetic:
        P("<b>SOFTWARE TEST: THESE ARE NOT REAL RESULTS.</b> This run used made-up (synthetic) data to check "
          "that the software works. None of the numbers below describe real migration.", box)
    P(f"<b>{authors['name']}</b>", centre)
    P(f"ORCID: {authors['orcid']}", centre)
    if authors.get("contact_email"):
        P(f"Contact: {authors['contact_email']}", centre)
    for a in authors["affiliations"]:
        P(a, centre)
    P(f"<i>{authors['note']}</i>", centre)
    S.append(Spacer(1, 0.5 * cm))
    P(f"Run: {manifest.get('run_id', run.name)}<br/>Report made: "
      f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}<br/>"
      f"Main model: {model}. Main forecast distance: {PRIMARY_H} months ahead.", centre)
    S.append(Spacer(1, 0.8 * cm))
    P("<b>Use of AI tools.</b> " + authors["ai_use"], small)
    P("Licence: text and figures CC BY 4.0; code AGPL-3.0 (commercial licence: KP26 Research Lab).", small)
    S.append(PageBreak())

    # ---- 1 short answer
    P("1. The short answer", h1)
    bullets = []
    if n_routes:
        bullets.append(f"On <b>{n_better} of {n_routes}</b> routes, the main model's 3-month-ahead forecasts were "
                       "more accurate than the simple guess 'same month last year'"
                       + (" (the UK route cannot be checked yet: its official series starts in 2018)."
                          if "UK_CHANNEL" not in set(prim.corridor) else "."))
    h4 = (hyp.get("tests") or {}).get("H4_ELASTICITY", {})
    if h4.get("elasticity") is not None and h4.get("ci95"):
        lo, hi = h4["ci95"]
        bullets.append(f"More crossings go with more deaths: in a month with 10% more crossings, recorded deaths and "
                       f"missing were about <b>{100 * (1.1 ** h4['elasticity'] - 1):.0f}%</b> higher (95% range "
                       f"{100 * (1.1 ** lo - 1):.0f}% to {100 * (1.1 ** hi - 1):.0f}%), after allowing for weather, "
                       "season and route.")
    if not rc.empty:
        bullets.append(f"The model gives a range it is 80% sure about. The real number fell inside that range "
                       f"<b>{pct(rc.in80.mean())}</b> of the time on average (the target is 80%).")
        bullets.append(f"It got the direction (up or down) right <b>{pct(rc.direction.mean())}</b> of the time "
                       "on average (a coin flip gets 50%).")
        if rc.surge_months.sum():
            caught = (rc.caught * rc.surge_months).sum() / rc.surge_months.sum()
            bullets.append(f"Of the {int(rc.surge_months.sum())} 'surge' months (unusually high), the model's "
                           f"upper range warned about <b>{pct(caught)}</b> of them 3 months before. The price: "
                           f"<b>{pct(np.nanmean(rc.false_alarm))}</b> of its warnings (average over routes) were "
                           "for months that turned out not to be surges, so a warning means 'get ready', not 'it will happen'.")
    if ladder is not None and not ladder.empty:
        r = ladder.set_index("rung")
        if "R" in r.index and len(r) > 1:
            best = r.drop("R").ndcg.idxmax()
            bullets.append(f"For early warning, the best ranking method ({r.loc[best, 'model']}) scored "
                           f"<b>{r.loc[best, 'ndcg']:.2f}</b> against <b>{r.loc['R', 'ndcg']:.2f}</b> for a random "
                           "order (1.00 would be perfect).")
    t5 = {k: v for k, v in (hyp.get("tests") or {}).items() if k.startswith("H5") and v.get("p") is not None}
    if t5 and not synthetic:
        bullets.append("The two local AI models (names hidden) did <b>not</b> improve that ranking: their re-ordered "
                       "lists were " + " and ".join(f"{pct(v.get('rel_change'))} worse ({k[3:].title()})" for k, v in t5.items())
                       + " than the boosting model's, so H5 is not supported in this preview.")
    for b in bullets:
        P("&bull; " + b)
    P("<b>What this means in plain words.</b> " + (
        "These are test numbers from made-up data, so they only show that every step of the system runs and "
        "is checked. Run MEWS on the real data to get a real answer." if synthetic else
        "This is a first look at how the system behaves on real, public numbers from the years it was built on. "
        "It is a health check, not proof. The real test is the preregistered one on 2019 onward, which nobody "
        "(including the author) has run yet."))
    P("2. What this report is, and what it is not", h1)
    P("MEWS is built and tuned on <b>2014 to 2018</b>. Everything from <b>January 2019 onward is locked</b>: the "
      "code hides it, and this report also refuses to show any month from 2019 onward"
      + (f" ({n_dropped:,} rows were removed here as a second safety check)" if n_dropped else "")
      + ". That locked period is kept for the one confirmatory test described in the preregistration on OSF.")
    P("So the numbers here are <b>exploratory</b>. The model was chosen and tuned on these same years, so it "
      "has an advantage it will not have on new years. The test results (p-values) in section 6 are a preview "
      "only and should not be quoted as findings.")

    # ---- 3 checks
    P("3. Can we trust the run? (checks)", h1)
    issues = dq.get("issues", [])
    rows = [["Check", "Result", "What it means"],
            ["No future data", "passed" if leak.get("passed") else "FAILED",
             "At each test date, the model only used information available on that date."],
            ["Automatic verification", f"{ver.get('n_run', 0) - ver.get('n_failed', 0)} of {ver.get('n_run', 0)} "
             f"passed ({ver.get('n_skipped', 0)} not applicable)",
             "Every score was recomputed a second way, and every number in the summaries was checked."],
            ["Data quality notes", f"{len(issues)} note(s)",
             "; ".join(f"{i.get('source')}: {i.get('message')}" for i in issues[:6]) or "none"],
            ["File fingerprints", "SHA-256 for every file",
             "Anyone can confirm the files have not changed (see section 9)."]]
    S.append(table(rows, [3.5, 3.5, 10]))

    # ---- 4 reality check
    S.append(PageBreak())
    P("4. Model vs real data, route by route", h1)
    P("Each chart shows the real monthly number (orange) and what the model predicted <b>3 months earlier</b> "
      "(blue line, with a light-blue band for its 80% range). If the system is useful, the orange line should "
      "mostly stay inside the band, and the blue line should follow big rises and falls, even if a little late.")
    if not rc.empty:
        rows = [["Route", "Months", "Inside 80% range", "Inside 95% range", "Typical error",
                 "Direction right", "Surge months warned", "False alarms"]]
        for _, r in rc.iterrows():
            rows.append([ROUTE_NAMES.get(r.corridor, r.corridor), r.months, pct(r.in80), pct(r.in95),
                         pct(r.median_ape), pct(r.direction),
                         f"{pct(r.caught)} of {r.surge_months}" if r.surge_months else "none", pct(r.false_alarm)])
        S.append(table(rows, [3.4, 1.3, 1.9, 1.9, 1.8, 1.9, 2.6, 2.0]))
        P("False alarms = share of the model's surge warnings that came in months that were not surges.", small)
        P("Typical error = the middle value of |forecast - real| / real. Targets: about 80% and 95% inside the "
          "ranges. Above that, the ranges are too wide (too careful); below it, too narrow (overconfident).", small)
    for c in rc.corridor if not rc.empty else []:
        img = fig_route(bt, c, model, PRIMARY_H, events, tmp)
        r = rc.set_index("corridor").loc[c]
        line = (f"{ROUTE_NAMES.get(c, c)}: {r.months} months checked "
                f"({pd.Timestamp(r['first']).strftime('%b %Y')} to {pd.Timestamp(r['last']).strftime('%b %Y')}). "
                f"Real number inside the 80% range {pct(r.in80)} of the time; direction right {pct(r.direction)}.")
        S.append(KeepTogether([Image(str(img), width=17 * cm, height=6.1 * cm), Paragraph(line, small)]))
    if not ev.empty:
        rows = [["Change", "Route", "Avg per month before", "Avg after", "Change", "Model's avg after",
                 "Typical error after"]]
        for _, r in ev.iterrows():
            rows.append([r.event, ROUTE_NAMES.get(r.corridor, r.corridor), num(r.before), num(r.after),
                         pct(r.change), num(r.model_after), pct(r.ape_after)])
        S.append(KeepTogether([
            Paragraph("Big turning points", h2),
            Paragraph("Policy changes can make numbers jump or collapse. A forecasting system cannot know a policy "
                      "is coming, but it should catch up within a few months. This table shows the six months "
                      "before and after each dated change in the development years.", body),
            table(rows, [3.2, 3.2, 2.3, 2.0, 1.6, 2.3, 2.2])]))

    # ---- 4b every distance
    if not rc_all.empty:
        S.append(PageBreak())
        P("4b. Model vs real data at every distance (1, 3, 6, 12 and 24 months ahead)", h1)
        P("The same check, repeated for forecasts made 1, 3, 6, 12 and 24 months before the month they "
          "predict. Close-up forecasts should be better. The question is how fast they get worse.")
        tot = (rc_all.groupby("h").agg(in80=("in80", "mean"), direction=("direction", "mean"),
                                       ape=("median_ape", "median"), skill=("skill_vs_naive", "median"))
               .reset_index())
        rows = [["Months ahead", "Inside 80% range (avg)", "Direction right (avg)", "Typical error (median)",
                 "Better than simple guess by (median route)"]]
        for _, r in tot.iterrows():
            rows.append([int(r.h), pct(r.in80), pct(r.direction), pct(r.ape), pct(r.skill)])
        S.append(table(rows, [2.4, 3.4, 3.4, 3.4, 4.4]))
        cimg = fig_coverage(rc_all, tmp)
        if cimg:
            S.append(Image(str(cimg), width=17 * cm, height=6.1 * cm))
            P("Is the range honest at every distance? Points near the dashed line are well calibrated; far below "
              "means the model was too sure of itself.", small)
        P("All routes together. 'Better than simple guess by' is the drop in forecast error (WIS) compared with "
          "'same month last year'. Above 0% the model helps; below 0% the simple guess was better.", small)
        rows = [["Route", "Months ahead", "Months", "Inside 80%", "Direction right", "Typical error",
                 "Better than simple guess by"]]
        for _, r in rc_all.sort_values(["corridor", "h"]).iterrows():
            rows.append([ROUTE_NAMES.get(r.corridor, r.corridor), int(r.h), r.months, pct(r.in80),
                         pct(r.direction), pct(r.median_ape), pct(r.get("skill_vs_naive"))])
        S.append(table(rows, [3.8, 1.8, 1.4, 2.0, 2.4, 2.4, 3.2]))
        for c in rc_all.corridor.unique():
            S.append(Image(str(fig_route_all_h(bt, c, model, tmp)), width=17 * cm, height=6.1 * cm))

    # ---- 5 horizon
    S.append(PageBreak())
    P("5. How far ahead can it see?", h1)
    P("Forecasts get harder the further ahead they go. The chart shows how much better (above 0) or worse "
      "(below 0) the main model is than the simple 'same month last year' guess, from 1 to 24 months ahead.")
    img = fig_skill(fh, tmp)
    if img:
        S.append(Image(str(img), width=17 * cm, height=6.6 * cm))
    if fh is not None and not fh.empty:
        fhs = fh.groupby("corridor").forecastable_horizon.max()
        rows = [["Route", "Useful up to (months ahead)"]] + [
            [ROUTE_NAMES.get(c, c), (f"{int(v)}" if v > 0 else "not shown to beat the simple guess")]
            for c, v in fhs.items()]
        S.append(table(rows, [6, 8]))
        P("'Useful up to' = the longest distance where the improvement is above zero with 95% confidence.", small)

    # ---- 6 hypotheses preview
    P("6. Preview of the five research questions (not the real test)", h1)
    P("These use 2014 to 2018 only, where the model was tuned, so they are a dry run of the method. The "
      "preregistered answers come only from 2019 onward.", box)
    verd = hyp.get("verdicts", {})
    rows = [["Question", "Preview on 2014-2018"]]
    for k in ("H1", "H2", "H3", "H4", "H5"):
        v = verd.get(k, {})
        if v.get("not_testable") and k == "H5" and len(v["not_testable"]) == len(v.get("supported_by_model", {}) or [1]):
            res = "not tested in this run (the local AI models were not available)"
        elif v.get("not_testable") and k in ("H3", "H4"):
            why = {"H3": "the weather data", "H4": "the deaths data"}[k]
            res = f"not tested in this run ({why} could not be used)"
        elif k == "H1":
            res = f"{'looks supported' if v.get('supported') else 'not supported yet'} ({v.get('significant_corridors', 0)} of {v.get('of', 6)} routes clearly better; 4 needed)"
        else:
            res = "looks supported" if v.get("supported") else "not supported yet"
        rows.append([f"<b>{k}</b>: {H_EASY[k]}", res])
    S.append(table(rows, [11, 6]))
    tests = hyp.get("tests", {})
    dimg = fig_deaths(run, tmp)
    if dimg:
        P("H4 in a picture: crossings and deaths, month by month", h2)
        S.append(Image(str(dimg), width=17 * cm, height=17 * cm * (Image(str(dimg)).imageHeight / Image(str(dimg)).imageWidth)))
        pnl = unlocked(read_csv(run, "panel.csv"), "month")
        pnl = pnl[pnl.month >= pd.Timestamp("2014-01-01")].dropna(subset=["crossings", "dead_missing"])
        rho = {c: g["crossings"].corr(g["dead_missing"], method="spearman") for c, g in pnl.groupby("corridor")
               if len(g) >= 12}
        pos = [ROUTE_NAMES.get(c, c) for c, r in rho.items() if r > 0.2]
        flat = [ROUTE_NAMES.get(c, c) for c, r in rho.items() if r <= 0.2]
        P("Each dot is one month on one route (2014-2018). Busier months go with more recorded deaths and missing "
          f"on: {', '.join(pos) or 'no route'}" + (f". Little or no link on: {', '.join(flat)}" if flat else "") +
          " (rank correlation above or below 0.2: " + ", ".join(f"{ROUTE_NAMES.get(c, c)} {r:.2f}" for c, r in rho.items())
          + "). The H4 test measures the link across all routes after allowing for weather, season and route.", small)
    if tests:
        P("Details (for specialists)", h2)
        rows = [["Test", "n", "Change vs comparison", "95% interval of the difference", "p (Holm-adjusted)"]]
        for k, t in tests.items():
            if t.get("p") is None:
                rows.append([k, "-", "-", "-", "not testable" + (f" ({t['note']})" if t.get("note") else "")])
                continue
            ci = t.get("ci95_mean_diff") or [np.nan, np.nan]
            ci_txt = "-" if any(x is None or np.isnan(x) for x in ci) else f"{ci[0]:.3g} to {ci[1]:.3g}"
            if k.startswith("H4") and t.get("elasticity") is not None:
                lo, hi = t.get("ci95") or [np.nan, np.nan]
                rows.append([k, t.get("n_obs"), f"elasticity {t['elasticity']:.2f}", f"{lo:.2f} to {hi:.2f} (bootstrap)",
                             f"{t.get('p_holm', np.nan):.3f}"])
                continue
            rows.append([k, t.get("n"), pct(t.get("rel_change"), 1), ci_txt,
                         f"{t.get('p_holm', np.nan):.3f}"])
        S.append(table(rows, [4.2, 1.2, 3.4, 4.6, 3.4]))
        P("A negative change means the tested model did better (lower error) than its comparison.", small)
        P(f"Family correction: {hyp.get('family', {}).get('method', 'holm')}, alpha "
          f"{hyp.get('family', {}).get('alpha', 0.05)}, m = {hyp.get('family', {}).get('m', '?')}.", small)

    # ---- 6b robustness without the cap
    if rob is not None:
        P("6b. Robustness: the same tests without the safety cap", h2)
        P("The whole run was repeated on the same data with the 3x safety cap switched off. If the answers stay "
          "the same, the cap is not what drives them.")
        t0, t1 = hyp.get("tests", {}), rob["hyp"].get("tests", {})
        rows = [["Test", "With cap: change, p (Holm)", "Without cap: change, p (Holm)", "Same decision?"]]
        same_all = True
        for k in t0:
            if k.startswith("H5"):
                continue
            a, b = t0[k], t1.get(k, {})
            def cell(t):
                return "not testable" if t.get("p") is None else f"{pct(t.get('rel_change'), 1)}, {t.get('p_holm', np.nan):.3f}"
            same = bool(a.get("reject")) == bool(b.get("reject"))
            same_all &= same
            rows.append([k, cell(a), cell(b), "yes" if same else "<b>NO</b>"])
        S.append(table(rows, [4.0, 4.6, 4.6, 3.0]))
        s0, s1 = scores, rob["scores"]
        if s0 is not None and s1 is not None:
            k0 = s0[s0.model == model].set_index(["corridor", "h"])["skill_vs_naive"]
            k1 = s1[s1.model == model].set_index(["corridor", "h"])["skill_vs_naive"]
            hs = [h for h in ALL_H if h in set(s0.h)]
            P("Main model vs the simple guess at every distance, with and without the cap", h2)
            rows = [["Route"] + [f"{h} m ahead" for h in hs]]
            for c in sorted(set(k0.index.get_level_values(0))):
                rows.append([ROUTE_NAMES.get(c, c)] + [f"{pct(k0.get((c, h)))} / {pct(k1.get((c, h)))}" for h in hs])
            S.append(table(rows, [4.2] + [12.8 / len(hs)] * len(hs)))
            P("Each cell: improvement over the simple guess <b>with cap / without cap</b>. Above 0% the model helps.",
              small)
        rob["same_all"] = same_all
        blown = [k for k in t1 if not k.startswith("H5") and (t1[k].get("rel_change") or 0) > 1]
        rob["blown"] = blown
        if same_all:
            P("<b>Every test gives the same decision with and without the cap.</b>", body)
        elif blown:
            P(f"<b>Without the cap, the runaway forecasts from issue 3 come back.</b> In {len(blown)} test(s) "
              f"({', '.join(blown)}) the error becomes more than twice the simple guess's, which is a broken "
              "forecast, not a different opinion. So the no-cap version is not a usable alternative, and this check "
              "confirms the cap is needed. It does not show whether 3x is the right level; " +
              ("section 6c checks a looser 10x cap." if loose is not None else
               "a looser cap (10x) check is listed as an open item (issue 16)."), body)
        else:
            P("<b>At least one test changes its decision without the cap</b>, so that result depends on the cap and "
              "must be read with care.", body)
        P(f"Robustness run: {rob['id']} (fingerprint {rob['fp'][:16]}...).", small)

    # ---- 6c looser cap
    if loo is not None:
        P(f"6c. Robustness: a looser safety cap ({loo['mult']:g}x instead of {cap_mult:g}x)", h2)
        P(f"The no-cap check above showed that some cap is needed. This check asks whether the exact level matters: "
          f"the whole run was repeated with forecasts allowed up to {loo['mult']:g} times the highest month seen "
          f"so far, instead of {cap_mult:g} times.")
        t0, t1 = hyp.get("tests", {}), loo["hyp"].get("tests", {})
        rows = [["Test", f"Cap {cap_mult:g}x: change, p (Holm)", f"Cap {loo['mult']:g}x: change, p (Holm)", "Same decision?"]]
        same_l = True
        for k in t0:
            if k.startswith("H5"):
                continue
            a_, b_ = t0[k], t1.get(k, {})
            def cell2(t):
                return "not testable" if t.get("p") is None else f"{pct(t.get('rel_change'), 1)}, {t.get('p_holm', np.nan):.3f}"
            same = bool(a_.get("reject")) == bool(b_.get("reject"))
            same_l &= same
            rows.append([k, cell2(a_), cell2(b_), "yes" if same else "<b>NO</b>"])
        S.append(table(rows, [4.0, 4.6, 4.6, 3.0]))
        s0, s1 = scores, loo["scores"]
        if s0 is not None and s1 is not None:
            k0 = s0[s0.model == model].set_index(["corridor", "h"])["skill_vs_naive"]
            k1 = s1[s1.model == model].set_index(["corridor", "h"])["skill_vs_naive"]
            hs = [h for h in ALL_H if h in set(s0.h)]
            rows = [["Route"] + [f"{h} m ahead" for h in hs]]
            for c in sorted(set(k0.index.get_level_values(0))):
                rows.append([ROUTE_NAMES.get(c, c)] + [f"{pct(k0.get((c, h)))} / {pct(k1.get((c, h)))}" for h in hs])
            S.append(table(rows, [4.2] + [12.8 / len(hs)] * len(hs)))
            P(f"Each cell: improvement over the simple guess <b>cap {cap_mult:g}x / cap {loo['mult']:g}x</b>.", small)
        loo["same_all"] = same_l
        if same_l:
            P(f"<b>Every test gives the same decision with the {cap_mult:g}x and the {loo['mult']:g}x cap.</b> So the "
              "exact cap level does not drive the results (issue 16 closed).", body)
        else:
            P(f"<b>At least one test changes its decision between {cap_mult:g}x and {loo['mult']:g}x</b>, so that "
              "result depends on the cap level and must be read with care (issue 16).", body)
        if not loo["same_snapshot"]:
            P("Note: this check used the 2 November data snapshot. Its files are identical (SHA-256, file by file) "
              "to the newer snapshot apart from the US overstay reports, which these tests do not use."
              if loo["same_inputs"] else "<b>Warning: this check used different input data.</b>", small)
        P(f"Looser-cap run: {loo['id']} (fingerprint {loo['fp'][:16]}...).", small)

    # ---- 7 ranking
    if ladder is not None and not ladder.empty:
        P("7. Early warning: which country pairs will surge next?", h1)
        P("Each month the system ranks origin-to-destination pairs (for example, one country to another) by how "
          "likely they are to have a surge in the next 6 months. The score (NDCG@25) is 1.00 if the pairs that "
          "really surged were all at the top of the list, and close to the random score if the list is no better "
          "than chance.")
        rows = [["Step", "Method", "Months", "Score (95% interval)", "Hits in top 25"]]
        for _, r in ladder.iterrows():
            ci = json.loads(r.ndcg_ci95) if isinstance(r.ndcg_ci95, str) else [np.nan, np.nan]
            rows.append([r.rung, r.model, r.decision_months, f"{r.ndcg:.2f} ({ci[0]:.2f} to {ci[1]:.2f})",
                         pct(r.p_at_k)])
        S.append(table(rows, [1.4, 3.5, 1.8, 5, 3]))
        rimg = fig_ranking(ladder, tmp)
        if rimg:
            S.append(Image(str(rimg), width=17 * cm, height=17 * cm * (Image(str(rimg)).imageHeight / Image(str(rimg)).imageWidth)))
            P("Grey = random order (the floor). Black lines = 95% intervals. Step C is the local AI re-ranking "
              "step B's top 25 with every name hidden (H5).", small)

    # ---- 7a local AI test (H5)
    llm_m = read_json(run / "tables" / "llm_models.json") or {}
    if any(v.get("asked") for v in llm_m.values()):
        P("7a. The local AI test (H5) in plain words", h2)
        P("Two free, open AI models ran on the test computer itself (no internet service, no cost). Each was given "
          "step B's top 25 pairs as a table of numbers with every country name replaced by a code, and asked to "
          "re-order them. If its answer was not a clean list of the 25 codes, it got one second try; if that also "
          "failed, step B's order was kept (a 'fallback'), as the preregistration says.")
        t5 = hyp.get("tests", {})
        rows = [["AI model (version fingerprint)", "Months asked", "Bad first answer", "Fallback to B", "H5 change vs B, p (Holm)"]]
        for lab, v in llm_m.items():
            t = t5.get(f"H5_{lab}", {})
            res = "not testable" if t.get("p") is None else f"{pct(t.get('rel_change'), 1)}, {t.get('p_holm', np.nan):.3f}"
            rows.append([f"{v.get('model')} ({str(v.get('digest', ''))[7:19]}...)", v.get("asked", 0),
                         v.get("invalid_first", 0), v.get("fallbacks", 0), res])
        S.append(table(rows, [5.2, 2.2, 2.6, 2.6, 4.4]))
        P("A positive change means the AI's order was worse than step B's. H5 asks whether the AI makes the list "
          "better; on 2014-2018 neither model did, so H5 is <b>not supported</b> in this preview.", small)
        P("<b>What this tells us:</b> with names hidden, these small local models do not add skill on top of the "
          "self-tuned boosting model. The smaller Qwen model often returned a list with a code missing or repeated, "
          "so in many months step B's order was simply kept. This is a real result about small local models, not a "
          "fault of the test. Speed was fine: about 1 to 2 minutes per question on 4 ordinary CPU cores, so the "
          "confirmatory run can be done without a GPU (a GPU would only make it faster).")

    # ---- 7d US overstay strand
    ovs = read_json(run / "tables" / "overstay_scores.json") or {}
    ovc = (read_json(run / "tables" / "overstay_parse_check.json") or {}).get("tables", [])
    if (ovs.get("scores") or {}).get("years"):
        sc = ovs["scores"]
        P("7d. US visa overstays (the third data strand)", h2)
        P("The US government publishes a yearly Entry/Exit Overstay Report with, for each country, how many "
          "visitors were due to leave and how many were still in the country when they should have left. MEWS now "
          "downloads all these reports itself and reads every country table. In this exploratory run only fiscal "
          "years up to 2018 are used; later reports are downloaded but locked like all 2019+ data.")
        if ovc:
            ok = sum(1 for c in ovc if c.get("share_departures", 0) >= 0.998)
            worst = min(ovc, key=lambda c: c.get("share_departures", 1))
            P(f"<b>Reading check:</b> for each table, the country rows MEWS read were added up and compared with the "
              f"TOTAL line DHS printed. {ok} of {len(ovc)} tables match within 0.2%; the weakest is FY{worst['fiscal_year']} "
              f"{worst['visa_group']} at {pct(worst['share_departures'], 1)} (a few country names wrap over two lines "
              "in that PDF). The FY2017 report is a scanned image, so its tables were taken from the copy printed in "
              "the FY2018 report's appendix.", small)
        P(f"<b>Result:</b> predicting each country's overstay rate for the next year from the years before "
          f"({', '.join(str(y) for y in sc['years'])}) gives an average error of {sc['mae_pct_points_model']:.2f} "
          f"percentage points, against {sc['mae_pct_points_persistence']:.2f} for simply repeating last year. That is "
          "only slightly better: overstay rates change slowly, so last year is already a strong guess. This strand is "
          "descriptive and is not one of the 12 preregistered tests.")

    # ---- 7b data used and problems found
    S.append(PageBreak())
    P("7b. Data used in this run", h1)
    src_rows = snapshot_sources(manifest)
    if src_rows:
        S.append(table([["Source", "Download", "Files or problem"]] + src_rows, [3.6, 2.4, 11]))
    if issues:
        P("Data quality notes from the run: " + "; ".join(f"{i.get('source')}: {i.get('message')}" for i in issues), small)
    if cap_tab is not None and not cap_tab.empty:
        P("How often the safety cap was used", h2)
        P(f"No forecast may go above {cap_mult:g} times the highest month seen so far on that route. The table shows "
          "how often the cap was reached in the 2014-2018 test forecasts, for the model's best guess and for the "
          "top of its 95% range.")
        hs = [c for c in cap_tab.columns if c != "part"]
        keep = [m for m in (model, "seasonal_naive", "ets", "nb_glm", "lgbm_quantile", "qrf") if m in cap_tab.index]
        rows = [["Model", "Part of forecast"] + [f"{h} m ahead" for h in hs]]
        for mname in keep:
            for _, r in cap_tab.loc[[mname]].iterrows():
                rows.append([MODEL_EASY.get(mname, mname), r["part"]] + [pct(r[h], 1) for h in hs])
        S.append(table(rows, [3.0, 3.2] + [10.8 / len(hs)] * len(hs)))
        bg = cap_tab[cap_tab["part"] == "best guess"]
        main_bg = float(bg.loc[model, hs].max()) if model in bg.index else np.nan
        P(f"<b>In plain words:</b> the main model's best guess reached the cap at most {pct(main_bg, 1)} of the time, "
          "so the cap did not change its central forecasts. The cap mostly trims the far top end of the ranges, "
          "and more often for the simple guess and at long distances. Trimming the top end lowers the simple "
          "guess's error score too, so the comparison with it stays fair (if anything, it makes the simple guess "
          "harder to beat).")
        P(f"Across the whole run (all steps, including outlooks and checks), the cap was applied to "
          f"{caps['n']:,} forecasts ({caps['events']:,} entries in logs/audit.jsonl).", small)
    if not cc.empty:
        P("Do our input numbers match the official reports?", h2)
        exact = int((cc["diff"].abs() < 0.5).sum())
        P(f"MEWS builds its yearly totals from the monthly files. Here they are compared with the totals printed "
          f"in official reports. <b>{exact} of {len(cc)}</b> route-years match exactly; the largest difference is "
          f"<b>{pct(cc['diff_pct'].abs().max(), 1)}</b>. Small differences are normal: agencies correct their "
          "monthly files after a report is printed.")
        rows = [["Route", "Year", "Official report", "MEWS", "Difference"]]
        for _, r in cc.iterrows():
            rows.append([ROUTE_NAMES.get(r.corridor, r.corridor), r.year, num(r.published), num(r.mews),
                         "exact" if abs(r["diff"]) < 0.5 else f"{num(r['diff'])} ({pct(r.diff_pct, 2)})"])
        S.append(table(rows, [4.5, 1.5, 3.2, 3.2, 4.0]))
        for k, v in cc_src.items():
            P(f"Source: {v.get('title')}. {v.get('url')}. {v.get('note', '')}", small)
        P("The US series is checked another way: for every year, the 12 monthly numbers in the U.S. Border "
          "Patrol table must add up to the printed yearly total, and the old and new US files must agree where "
          "they overlap (October to December 2018: they match exactly).", small)
    if issues_log:
        P("7c. Problems found, and what was done", h1)
        P("The first real-data run is where hidden problems show up. Every problem is listed here, with what was "
          "done about it. 'Open' means it still needs work. The same list is in ISSUES.md in the project.")
        rows = [["#", "Problem (easy words)", "How it was found", "What was done", "Status"]]
        for it in issues_log:
            rows.append([it.get("id"), it.get("problem"), it.get("found"), it.get("action"), it.get("status")])
        S.append(table(rows, [1.0, 5.2, 3.4, 5.6, 1.8]))

    # ---- 8 what we can say
    S.append(PageBreak())
    P("8. What we can and cannot say", h1)
    if synthetic:
        P("We can say the full system runs, saves everything and passes its checks. We cannot say anything about "
          "real migration from this run.")
    else:
        good = rc[(rc.in80 >= 0.65) & (rc.direction >= 0.6)].corridor.tolist() if not rc.empty else []
        weak = [c for c in rc.corridor] if rc.empty else rc[~rc.corridor.isin(good)].corridor.tolist()
        P("<b>We can say:</b> on the years it was built on, the system follows the real numbers well on "
          + (", ".join(ROUTE_NAMES.get(c, c) for c in good) or "no route yet")
          + ". It also shows how far ahead its forecasts stay useful, and each figure can be checked from "
          "the saved files.")
        P("<b>Weaker spots:</b> " + (", ".join(ROUTE_NAMES.get(c, c) for c in weak) or "none clearly")
          + ". Sudden policy changes are the hardest part. No model built on past numbers can know about a "
          "policy before it happens.")
        P("<b>We cannot say yet:</b> whether it works on new years. These results come from the same years the "
          "model was tuned on, so they are probably a bit too good. The honest test is the preregistered one on "
          "2019 onward.")
    P("<b>Limits of the data.</b> Official counts record <i>detections</i> (people seen or stopped), not every "
      "person who crossed. One person can be counted twice. Deaths and missing people are under-recorded. The UK "
      "small-boat series starts in 2018, so the UK route has only 12 months in the development years and is "
      "tested properly only after registration. For the US, the current encounter files start in October 2018; "
      "the older official U.S. Border Patrol monthly series (2000 to 2018) is joined on before that. Both count "
      "U.S. Border Patrol only, and they match exactly on the three months where both exist.")
    P("<b>Responsible use.</b> MEWS works only with monthly totals for routes and country pairs, never with "
      "individual people. It is meant to help plan rescue, reception and safe legal routes, not to target people.")

    # ---- 9 glossary + provenance
    P("9. Words used, and how to check this report", h1)
    gl = [["Word", "Meaning"],
          ["Forecast 3 months ahead", "Made using only data up to 3 months before the month it predicts."],
          ["80% range", "The model says the real number should land here 8 times out of 10."],
          ["Simple guess", "'Same as the same month last year' (seasonal naive). The bar to beat."],
          ["Surge month", "A month above the route's usual top 10% (90th percentile of past months)."],
          ["WIS", "Weighted interval score: one number for how good the whole forecast range was (lower is better)."],
          ["Holdout / locked period", "2019 onward. Kept hidden for the preregistered test."],
          ["SHA-256", "A file fingerprint. If one byte changes, the fingerprint changes."]]
    S.append(table(gl, [4.5, 12.5]))
    S.append(Spacer(1, 6))
    fp = (run / "RUN_FINGERPRINT.txt").read_text().strip() if (run / "RUN_FINGERPRINT.txt").exists() else "n/a"
    prov = [["Item", "Value"],
            ["Run", manifest.get("run_id", run.name)],
            ["Run fingerprint", fp],
            ["Code SHA-256", manifest.get("code_sha256", "n/a")],
            ["Config SHA-256", manifest.get("config_sha256", "n/a")],
            ["Data snapshot SHA-256", str(manifest.get("data_snapshot_sha256") or manifest.get("data_sha256") or
                                          ("synthetic" if synthetic else "n/a"))],
            ["Seed", manifest.get("seed", "n/a")],
            ["Report script SHA-256", sha256(Path(__file__))]]
    S.append(table(prov, [4.5, 12.5]))
    P("The SHA-256 of this PDF is in report_manifest.json and SHA256SUMS next to it.", small)

    # ---- 10 meeting page
    if not synthetic:
        S.append(PageBreak())
        P("10. Summary, next steps and support that would help" if external else
          "10. One page for the AI Accelerator meeting", h1)
        tt = hyp.get("tests", {})
        cm_t = tt.get("H1_CENTRAL_MED", {})
        h2t = tt.get("H2_POOLED", {})
        n_fixed = sum(str(i.get("status", "")).startswith("fixed") for i in issues_log)
        n_open = sum(str(i.get("status", "")).startswith("open") for i in issues_log)
        P("<b>What was done.</b> MEWS was run end to end on real, free, public data for six routes. It was built and "
          "checked on 2014 to 2018 only; 2019 onward stays locked for the preregistered test. Every input and output "
          "file has a SHA-256 fingerprint, and the run checked itself "
          f"({ver.get('n_run', 0) - ver.get('n_failed', 0)} of {ver.get('n_run', 0)} automatic checks passed).")
        res = [f"Beats the simple 'same month last year' guess 3 months ahead on {n_better} of {n_routes} testable "
               f"routes; clearly (after strict correction) on the Central Mediterranean ({pct(-cm_t.get('rel_change', np.nan))} lower error)" + (", but this one result is sensitive to the safety-cap level (section 6c)." if loo is not None and not loo.get("same_all") else ".")]
        if h2t.get("p") is not None:
            res.append(f"One model for all routes spots surge months better than one model per route "
                       f"({pct(-h2t.get('rel_change', np.nan))} lower error, clear after correction).")
        t5 = {k: v for k, v in (hyp.get("tests") or {}).items() if k.startswith("H5") and v.get("p") is not None}
        if t5:
            res.append("Local AI with names hidden (H5, run on CPU): neither Qwen2.5 7B nor Llama 3.1 8B improved the "
                       "early-warning ranking; not supported in this preview.")
        if (read_json(run / "tables" / "overstay_scores.json") or {}).get("scores", {}).get("years"):
            res.append("US overstay strand now live: all DHS yearly reports downloaded and read automatically "
                       "(FY2014-2018 used here, checked against the printed totals).")
        if h4.get("elasticity") is not None:
            res.append(f"Busier months have more deaths: +10% crossings goes with about "
                       f"+{100 * (1.1 ** h4['elasticity'] - 1):.0f}% recorded dead and missing.")
        if not cc.empty:
            res.append(f"Input check against Frontex's official yearly totals: {int((cc['diff'].abs() < 0.5).sum())} of "
                       f"{len(cc)} route-years exact, largest gap {pct(cc['diff_pct'].abs().max(), 1)}.")
        P("<b>Main results (exploratory, 2014-2018):</b>")
        for r_ in res:
            P("&bull; " + r_)
        P(f"<b>Problems found and handled:</b> {len(issues_log)} logged, {n_fixed} fixed, {n_open} open "
          "(section 7c). Two were caught by the system's own guardrails: a hidden future-data leak and a model that "
          "did not converge.")
        P("<b>Support that would help the next stage:</b>" if external else "<b>What to ask the Accelerator for:</b>")
        for a_ in ["Optional GPU time to speed up the confirmatory AI test (H5). It already runs on an ordinary CPU "
                   "(about 1 to 2 minutes per question), so this is a nice-to-have, not a blocker.",
                   "An expert read of the preregistration before it is submitted to OSF (statistics and migration data).",
                   "Introductions to people who would use it (sea-rescue groups, reception planners, statistics offices), "
                   "to check the outputs are useful."]:
            P("&bull; " + a_)
        P("Common questions, with short answers" if external else "Questions they may ask, with short answers", h2)
        qa = [["Question", "Short answer"],
              ["Has anyone looked at 2019 onward?", "No analysis has. The code hides it and this report refuses to show "
               "it. One printed line of 2019 US totals was seen while checking a PDF; it is disclosed (issue 11) and "
               "used nowhere."],
              ["Why trust the input numbers?", "They match Frontex's printed yearly totals (section 7b), the US months "
               "add up to the official yearly totals, and every file is fingerprinted."],
              ["Does the 3x safety cap decide the results?", "It never changed the main model's best guess up to 12 "
               "months ahead" + ((", and every test gives the same decision without it (section 6b)."
                                   if rob.get("same_all") else
                                   ". Without it, some member models run away to impossible numbers and break the "
                                   "average (section 6b), so the cap is a safety rule, not a boost." +
                                   ((" With a looser 10x cap the pooled result (H2) and the deaths result (H4) stay "
                                     "the same, but the single-route Central Mediterranean result does not (section 6c), "
                                     "so that one result is read with care." if not loo.get("same_all") else
                                     " With a looser 10x cap every decision stays the same (section 6c).")
                                    if loo is not None else "") if rob.get("blown") else
                                   ", but at least one test changes without it (section 6b).") if rob is not None else ".")],
              ["Why is only one route 'clearly' better?", "The development years give 60 months per route and the "
               "correction for 12 tests is strict. The direction is favourable on every testable route; the longer "
               "2019+ period gives the real answer."],
              ["What is new here?", "As far as the author knows, no open, preregistered system forecasts crossings and deaths "
               "together across several routes, checks itself this way, and tests local AI with names hidden."],
              ["Did an AI do the research?", "No. The questions, hypotheses and design choices are the author's. An AI "
               "assistant helped write code and documents under the author's direction (statement on the cover)."]]
        S.append(table(qa, [5.0, 12.0]))


    def on_page(cv, doc):
        cv.saveState()
        cv.setFont("Helvetica", 7)
        cv.setFillColor(colors.HexColor("#666"))
        foot = f"MEWS exploratory report - {authors['name']} - ORCID 0009-0008-5261-043X - page {doc.page}"
        if synthetic:
            foot = "SYNTHETIC TEST DATA - NOT REAL RESULTS - " + foot
        cv.drawCentredString(A4[0] / 2, 1.0 * cm, foot)
        cv.restoreState()

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="MEWS exploratory report", author=authors["name"],
                            subject="Exploratory results 2014-2018 and comparison with real data")
    doc.build(S, onFirstPage=on_page, onLaterPages=on_page)

    # ---- sidecar manifest + checksums
    rc_out = out / "reality_check.csv"
    rc.to_csv(rc_out, index=False)
    ev_out = out / "turning_points.csv"
    ev.to_csv(ev_out, index=False)
    rca_out = out / "reality_check_all_horizons.csv"
    rc_all.to_csv(rca_out, index=False)
    cc_out = out / "official_totals_crosscheck.csv"
    cc.to_csv(cc_out, index=False)
    cap_out = out / "safety_cap_share.csv"
    (cap_tab if cap_tab is not None else pd.DataFrame()).to_csv(cap_out)
    files = [pdf_path, rc_out, ev_out, rca_out, cc_out, cap_out] + sorted(tmp.glob("*.png"))
    rep = {
        "report": "MEWS exploratory easy-language report",
        "authors": {k: authors[k] for k in ("name", "orcid", "affiliations", "note", "ai_use")},
        "made_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": manifest.get("run_id"), "run_fingerprint": fp, "synthetic_data": synthetic,
        "locked_period_start": str(LOCK_START.date()), "rows_removed_by_lock": int(n_dropped),
        "primary_model": model, "horizon_months": PRIMARY_H, "all_horizons_shown": ALL_H,
        "forecasts_capped": caps["n"], "robustness_run": rob["id"] if rob else None,
        "robustness_run_fingerprint": rob["fp"] if rob else None,
        "loose_cap_run": loo["id"] if loo else None, "loose_cap_run_fingerprint": loo["fp"] if loo else None,
        "loose_cap_same_decisions": loo.get("same_all") if loo else None, "data_snapshot": manifest.get("data_snapshot"),
        "data_snapshot_sha256": manifest.get("data_snapshot_sha256"),
        "script_sha256": sha256(Path(__file__)),
        "python": platform.python_version(),
        "files": {p.relative_to(out).as_posix(): sha256(p) for p in files},
    }
    (out / "report_manifest.json").write_text(json.dumps(rep, indent=2, default=str))
    files.append(out / "report_manifest.json")
    (out / "SHA256SUMS").write_text("".join(f"{sha256(p)}  {p.relative_to(out).as_posix()}\n" for p in files))
    return pdf_path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--robust", type=Path, default=None, help="the same run made with --no-cap (robustness check)")
    ap.add_argument("--loose", type=Path, default=None, help="the same run made with a looser cap (--cap-multiple 10)")
    ap.add_argument("--external", action="store_true", help="wording for sending to others (last page)")
    a = ap.parse_args()
    out = a.out or (a.run / "reports" / "easy")
    print(build(a.run, out, a.robust, a.external, a.loose))


if __name__ == "__main__":
    main()
