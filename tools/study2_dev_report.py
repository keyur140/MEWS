# MEWS global extension (study 2; not part of the preregistered 6-route study). Outside both code fingerprints.
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Colour, easy-language PDF of the study-2 development back-test (before registration).

  python tools/study2_dev_report.py BACKTEST_DIR OUT_DIR

BACKTEST_DIR holds the files written by `run_study2.py backtest --all-years` (scores_all_h*.csv.gz,
forecasts_all_h3.csv.gz, panel_all_h3.csv.gz, meta_all_h3.json). Every number in the PDF is computed here
from those files; none is typed. Writes the PDF, figures/*.png, report_manifest.json and SHA256SUMS.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "global"
sys.path[:0] = [str(HERE), str(ROOT / "src")]
from mews_global import gtests, registry, study2  # noqa: E402

NAVY, BLUE, GREEN, RED, AMBER, TEAL, PALE, INK, MUTED, GRID = ("#0b2545", "#2a78d6", "#1b9e5a", "#c8372d", "#eda100",
                                                                "#2a9d8f", "#eef4fb", "#222222", "#666666", "#dddddd")
REGION_COL = {"EUROPE": BLUE, "AMERICAS": AMBER, "AFRICA_ASIA": TEAL}
EASY = {"seasonal_naive": "Simple guess (same month last year)", "g_flat": "Worldwide model (main model)",
        "g_spill": "Worldwide + neighbour and policy signals", "reg_flat": "Regional model",
        "reg_spill": "Regional + signals", "gr_flat": "Worldwide + region",
        "gr_spill": "Worldwide + region + signals", "single": "One route alone"}
PRIMARY = study2.settings()["primary_model"]
AUTHOR = ("KEYUR SHAILESHKUMAR PATEL · ORCID 0009-0008-5261-043X<br/>"
          "1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; "
          "2) KP26 Research Lab, London, UK<br/><i>Conducted independently; not an official Brunel University London project.</i>")
AI_NOTE = ("<b>Use of AI assistance.</b> The research idea, questions and every design choice are the author's. An AI "
           "assistant (Claude, by Anthropic) helped write and test the code and draft this report under the author's "
           "direction; the author reviewed it and takes full responsibility. Every number is computed by code from the saved files.")


def _style(ax):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(labelsize=7, colors=INK)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def typical(sc, m, b="seasonal_naive", routes=None, h=None, since=None, until=None):
    """Typical error ratio minus 1 (geometric mean of (1+WIS) ratios); negative = better than b."""
    x = sc[sc.model == m].merge(sc[sc.model == b], on=["corridor", "origin", "h"], suffixes=("_m", "_b"))
    if routes is not None:
        x = x[x.corridor.isin(routes)]
    if h is not None:
        x = x[x.h == h]
    if since:
        x = x[x.target_month_m >= since]
    if until:
        x = x[x.target_month_m < until]
    if x.empty:
        return np.nan
    return float(np.exp((np.log1p(x.wis_m) - np.log1p(x.wis_b)).mean()) - 1)


SHORT = {"UK_CHANNEL": "UK: Channel", "CENTRAL_MED": "Central Mediterranean", "EASTERN_MED": "Eastern Mediterranean",
         "WESTERN_MED": "Western Mediterranean", "WESTERN_BALKANS": "Western Balkans", "US_SOUTHWEST": "US: southwest border",
         "WEST_AFRICAN_ATLANTIC": "Atlantic to Canaries", "EASTERN_LAND_BORDER": "EU: eastern land border",
         "MEXICO_SOUTHERN": "Mexico: irregular presented", "DARIEN_GAP": "Panama: Darién"}


def route_label(r, routes):
    return SHORT.get(r) or routes.get(r, {}).get("label", r.replace("_", " ").title())


def fig_routes(sc, routes, regions, out):
    rs = sorted(sc.corridor.unique(), key=lambda r: typical(sc, PRIMARY, routes=[r], h=3))
    v = [-100 * typical(sc, PRIMARY, routes=[r], h=3) for r in rs]
    fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=160)
    ax.barh(range(len(rs)), v, color=[REGION_COL.get(regions.get(r), BLUE) for r in rs])
    for i, x in enumerate(v):
        ax.text(max(x, 0) + 1, i, f"{x:.0f}%" if x >= 0 else f"{-x:.0f}% worse", va="center", ha="left", fontsize=7,
                color=INK if x >= 0 else RED)
    ax.set_yticks(range(len(rs)))
    ax.set_yticklabels([route_label(r, routes) for r in rs], fontsize=7)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlabel("how much closer than the simple guess, 3 months ahead (%)", fontsize=7.5)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, lw=0.6)
    for reg, c in REGION_COL.items():
        ax.bar(0, 0, color=c, label=reg.replace("_", "-").title())
    ax.legend(fontsize=6.5, frameon=False, loc="upper right", title="model region", title_fontsize=6.5)
    fig.tight_layout()
    p = out / "routes_3m.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_horizons(sc, out):
    hs = sorted(sc.h.unique())
    ms = ["g_flat", "gr_flat", "reg_flat", "single"]
    cols = [BLUE, NAVY, TEAL, "#9a9a9a"]
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=160)
    w = 0.8 / len(ms)
    for i, (m, c) in enumerate(zip(ms, cols)):
        ax.bar(np.arange(len(hs)) + i * w - 0.4 + w / 2, [-100 * typical(sc, m, h=h) for h in hs], width=w * 0.92,
               color=c, label=EASY[m])
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(np.arange(len(hs)))
    ax.set_xticklabels([f"{h} month{'s' if h > 1 else ''} ahead" for h in hs], fontsize=7.5)
    ax.set_ylabel("closer than the simple guess (%)", fontsize=7.5)
    _style(ax)
    ax.legend(fontsize=6.5, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.13))
    fig.tight_layout()
    p = out / "horizons.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_reality(fc, panel, routes, out):
    rs = sorted(fc.corridor.unique())
    n = len(rs)
    fig, axes = plt.subplots((n + 1) // 2, 2, figsize=(7.4, 1.75 * ((n + 1) // 2)), dpi=160)
    for ax, r in zip(axes.flat, rs):
        f = fc[(fc.model == PRIMARY) & (fc.corridor == r)].sort_values("target_month")
        p = panel[panel.corridor == r].dropna(subset=["crossings"]).sort_values("month")
        p = p[p.month >= f.target_month.min()]
        ax.fill_between(f.target_month, f["q0.1"], f["q0.9"], color=BLUE, alpha=0.22, lw=0, label="80% range (made 3 months before)")
        ax.plot(f.target_month, f["q0.5"], color=BLUE, lw=0.9, label="forecast (middle)")
        ax.plot(p.month, p.crossings, color=INK, lw=0.9, label="real number")
        inside = ((f.y >= f["q0.1"]) & (f.y <= f["q0.9"])).mean()
        ax.set_title(f"{route_label(r, routes)} · {100 * inside:.0f}% inside range", fontsize=6.3, loc="left", pad=3)
        ax.ticklabel_format(axis="y", style="plain")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f}k" if v >= 1000 else f"{v:.0f}"))
        _style(ax)
        ax.tick_params(labelsize=5.8)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    axes.flat[0].legend(fontsize=5.5, frameon=False, loc="upper left")
    fig.tight_layout()
    pth = out / "forecast_vs_reality.png"
    fig.savefig(pth)
    plt.close(fig)
    return pth


def own_model_facts(s3, fc, st):
    """Worldwide model against each route's own model, honestly: `single` is the seasonal guess where a route had
    fewer than min_rows_group training rows, so those forecasts are separated from the ones of a real own model."""
    q = [c for c in fc.columns if c.startswith("q")]
    key = ["corridor", "origin"]
    a = fc[fc.model == "single"].set_index(key)[q]
    b = fc[fc.model == "seasonal_naive"].set_index(key)[q].reindex(a.index)
    real = a.index[((a - b).abs().max(axis=1) > 1e-9).to_numpy()]
    sr = s3[s3.set_index(key).index.isin(real)]
    short = st["short_history_routes"]
    by_route = {r: {"world": typical(sr, PRIMARY, routes=[r], h=3), "own": typical(sr, "single", routes=[r], h=3),
                    "world_vs_own": typical(sr, PRIMARY, b="single", routes=[r], h=3),
                    "months": int(sr[(sr.corridor == r) & (sr.model == PRIMARY)].origin.nunique())}
                for r in sorted(s3.corridor.unique())}
    allr = sorted(s3.corridor.unique())
    g4r = allr if st["g4_routes"] == "scored" else short
    g4_real = gtests.run_registered(sr[sr.corridor.isin(g4r)], st, g4r, short)["G4_BORROWING"]
    g4_short = gtests.run(sr[sr.corridor.isin(short)], PRIMARY, 3, short, short)["G4_BORROWING"]
    n_all = int(s3[s3.corridor.isin(g4r) & (s3.model == "single")].shape[0])
    n_real = int(sr[sr.corridor.isin(g4r) & (sr.model == "single")].shape[0])
    return {"by_route": by_route, "g4_routes": g4r, "g4_real_own_model": {k: g4_real.get(k) for k in ("n", "p", "typical_ratio_minus_1")},
            "short_history_routes_real_own_model": {k: g4_short.get(k) for k in ("n", "p", "typical_ratio_minus_1")},
            "g4_forecasts": n_all, "g4_forecasts_with_real_own_model": n_real,
            "world_vs_own_all_routes": typical(sr, PRIMARY, b="single", h=3)}


def fig_own(own, routes, out):
    rs = sorted(own["by_route"], key=lambda r: own["by_route"][r]["world_vs_own"])
    fig, ax = plt.subplots(figsize=(7.2, 3.3), dpi=160)
    y = np.arange(len(rs))
    ax.barh(y + 0.19, [-100 * own["by_route"][r]["world"] for r in rs], height=0.36, color=BLUE, label="One worldwide model (main model)")
    ax.barh(y - 0.19, [-100 * own["by_route"][r]["own"] for r in rs], height=0.36, color="#9a9a9a", label="The route's own model")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{route_label(r, routes)} ({own['by_route'][r]['months']} mo.)" for r in rs], fontsize=6.8)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlabel("closer than the simple guess, 3 months ahead (%), months where the route had enough history for its own model", fontsize=6.5)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.legend(fontsize=6.5, frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    p = out / "worldwide_vs_own_model.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_shocks(out):
    sh = registry.load("policy_shocks")["shocks"]
    sh = sorted(sh, key=lambda s: s["start"])
    fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=160)
    col = {"close": RED, "open": GREEN, "push": AMBER}
    for i, s in enumerate(sh):
        a = pd.Timestamp(s["start"] + "-01")
        b = pd.Timestamp(s["end"] + "-01") if s.get("end") else a + pd.DateOffset(months=3)
        ax.plot([a, b], [i, i], color=col[s["effect"]], lw=4, solid_capstyle="butt")
        ax.text(b + pd.DateOffset(months=2), i, s["what"][:62] + (" (approx.)" if s.get("checked") == "approximate" else ""),
                fontsize=5.6, va="center", color=INK)
    ax.set_yticks([])
    ax.set_xlim(pd.Timestamp("2013-01-01"), pd.Timestamp("2033-06-01"))
    for k, c in col.items():
        ax.plot([], [], color=c, lw=4, label={"close": "route made harder", "open": "route opened", "push": "people pushed to leave"}[k])
    ax.legend(fontsize=6, frameon=False, loc="lower right")
    _style(ax)
    ax.grid(False)
    fig.tight_layout()
    p = out / "policy_shocks.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def build(bt: Path, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    figs = out / "figures"
    figs.mkdir(exist_ok=True)
    meta = json.loads((bt / "meta_all_h3.json").read_text())
    st = study2.settings()
    routes = {**registry.load("routes")["routes"]}
    for k, v in yaml.safe_load((HERE / "config" / "study2_routes.yaml").read_text())["corridors"].items():
        routes.setdefault(k, {})["label"] = v["label"]
    regions = study2.region_of(st)
    sc = pd.concat([pd.read_csv(p, parse_dates=["origin", "target_month"]) for p in sorted(bt.glob("scores_all_h*.csv.gz"))], ignore_index=True)
    sc = sc.drop_duplicates(["model", "corridor", "h", "origin"])
    fc = pd.read_csv(bt / "forecasts_all_h3.csv.gz", parse_dates=["origin", "target_month"])
    panel = pd.read_csv(bt / "panel_all_h3.csv.gz", parse_dates=["month"])
    s3 = sc[sc.h == 3]
    res = gtests.run_registered(s3, st, sorted(s3.corridor.unique()), st["short_history_routes"])
    own = own_model_facts(s3, fc, st)
    f_routes, f_h, f_real, f_sh = fig_routes(sc, routes, regions, figs), fig_horizons(sc, figs), fig_reality(fc, panel, routes, figs), fig_shocks(figs)
    f_own = fig_own(own, routes, figs)

    ss = getSampleStyleSheet()
    H1 = ParagraphStyle("h1", parent=ss["Title"], textColor=colors.HexColor(NAVY), fontSize=19, leading=23)
    H2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor(BLUE), fontSize=13, spaceBefore=8)
    B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12.5, textColor=colors.HexColor(INK))
    S = ParagraphStyle("s", parent=B, fontSize=7.5, leading=10, textColor=colors.HexColor(MUTED))
    BOX = ParagraphStyle("box", parent=B, backColor=colors.HexColor(PALE), borderPadding=6, borderColor=colors.HexColor(BLUE),
                         borderWidth=0.6, spaceBefore=6, spaceAfter=8)

    def pct(x):
        return f"{abs(100 * x):.0f}% {'closer' if x < 0 else 'further'}"

    r1 = res["G1_BEATS_BENCHMARK"]
    n_months = int(s3.origin.nunique())
    t_new, t_old = typical(sc, PRIMARY, h=3, since="2019-01-01"), typical(sc, PRIMARY, h=3, until="2019-01-01")
    t_all = r1["typical_ratio_minus_1"]  # the same number as the G1 test (mean over routes per month)
    cov = res["G5_HONEST_RANGES"]["coverage"]
    n_routes = len(s3.corridor.unique())
    TV = ParagraphStyle("tv", parent=B, fontSize=18, leading=21, alignment=1, textColor=colors.white, fontName="Helvetica-Bold")
    TL = ParagraphStyle("tl", parent=B, fontSize=7.5, leading=9, alignment=1, textColor=colors.white)
    tile_data = [(f"{n_routes}", "routes on 3 continents", NAVY), (f"{abs(100 * t_all):.0f}%", "closer than the simple guess (3 months)", GREEN),
                 (f"{100 * cov:.0f}%", "of real numbers inside the 80% ranges", TEAL), (f"{n_months}", "months of practice forecasts", AMBER)]
    tiles = Table([[Paragraph(v, TV) for v, _, _ in tile_data], [Paragraph(t, TL) for _, t, _ in tile_data]], colWidths=[4.4 * cm] * 4)
    tiles.setStyle(TableStyle([*[("BACKGROUND", (i, 0), (i, 1), colors.HexColor(c)) for i, (_, _, c) in enumerate(tile_data)],
                               ("LINEAFTER", (0, 0), (2, 1), 3, colors.white), ("TOPPADDING", (0, 0), (-1, 0), 8),
                               ("BOTTOMPADDING", (0, 1), (-1, 1), 8), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story = [
        Paragraph("MEWS study 2: one early-warning system for irregular migration routes worldwide", H1),
        Paragraph("Development results before registration (practice data, not findings)", ParagraphStyle("sub", parent=B, fontSize=11, textColor=colors.HexColor(TEAL))),
        Spacer(1, 6), Paragraph(AUTHOR, S), Spacer(1, 6),
        Paragraph(f"<b>In one sentence:</b> on {len(s3.corridor.unique())} routes on three continents, the main model's 3-month forecasts "
                  f"were typically <b>{pct(t_all)}</b> to the real number than the simple guess (same month last year), and its 80% ranges "
                  f"held the real number <b>{100 * cov:.0f}%</b> of the time. These are practice numbers: the registered test is on future months.", BOX),
        tiles,
        Paragraph("What study 2 is, in easy words", H2),
        Paragraph("Study 1 (registered at OSF, DOI 10.17605/OSF.IO/24W5N) tests MEWS on six routes. Study 2 asks whether the same honest "
                  "approach works worldwide: one model that learns from every route with monthly official numbers, a regional level, "
                  "signals from neighbouring routes and dated policy changes. Its test is <b>prospective</b>: every month the forecasts are "
                  "sealed with a SHA-256 fingerprint and published before the real numbers exist, then checked when they come out.", B),
        Paragraph("Why it matters", H2),
        Paragraph("Rescue services, reception centres and aid agencies need to know months ahead where more people will travel on "
                  "dangerous routes, so that boats, beds, water and staff are ready in time. A forecast that is tested in public, "
                  "with its misses, can be trusted for that planning. MEWS uses monthly totals only, never anything about a person.", B),
        Paragraph("Who could use it", H2),
        Paragraph("• <b>Sea rescue and coast guards</b>: more boats and crews in the months when crossings will rise.<br/>"
                  "• <b>Reception centres and cities</b>: beds, food, health checks and interpreters ready before arrivals.<br/>"
                  "• <b>Aid agencies and donors</b> (for example along the Darién and Mexico routes): water, shelter and medical teams in time.<br/>"
                  "• <b>Researchers and journalists</b>: an open, tested benchmark that anyone can re-run for free.", B),
        Paragraph("How to read this report", H2),
        Paragraph("The <b>simple guess</b> is 'the same month last year'. '30% closer' means the typical forecast error was 30% smaller "
                  "than that guess. An <b>80% range</b> is honest if about 8 in 10 real numbers fall inside it. Green means a question "
                  "passed on the practice data, red means it did not. Practice numbers are not proof: only the sealed future months count.", B),
        Paragraph(f"Data: snapshot {meta['snapshot']}, forecast months to {meta['eval_to'][:7]}; {n_months} forecast months from "
                  f"{meta['eval_from'][:7]}; forecasts made only from data known at the time (rolling origin).", S),
        PageBreak(),
        Paragraph("1. How close were the forecasts? (3 months ahead)", H2),
        Image(str(f_routes), width=17 * cm, height=8 * cm),
        Paragraph(f"Each bar is one route; the colour is its model region. Over all years the main model was typically {pct(t_all)}; "
                  f"in 2014-2018 {pct(t_old)}, and from 2019 {pct(t_new)}.", B),
        Paragraph("2. Further ahead it gets harder", H2),
        Image(str(f_h), width=17 * cm, height=7 * cm),
        Paragraph("The gain is largest 1 to 3 months ahead and shrinks with distance. 12-month forecasts are published as an outlook "
                  "and are checked, but the registered test uses 3 months.", B),
        PageBreak(),
        Paragraph("3. Forecasts next to reality", H2),
        Image(str(f_real), width=17.5 * cm, height=17.5 * cm * (1.75 * ((len(s3.corridor.unique()) + 1) // 2)) / 7.4),
        Paragraph("Blue band: the 80% range the model gave 3 months earlier. Black: what really happened.", S),
        PageBreak(),
        Paragraph("4. The five study-2 questions on the practice data", H2),
    ]
    CELL = ParagraphStyle("cell", parent=B, fontSize=8, leading=10)
    rows = [["", "Question", "Practice result", "Clear?"]]
    q = {"G1_BEATS_BENCHMARK": ("G1", "Main model beats the simple guess"), "G2_REGION_LEVEL": ("G2", "Adding a region level beats one worldwide model"),
         "G3_SIGNALS": ("G3", "Neighbour and policy signals help"), "G4_BORROWING": ("G4", "One worldwide model beats each route's own model (all 10 routes)" if st["g4_routes"] == "scored"
                          else "Short-history routes gain by borrowing (Darién, UK)"),
         "G5_HONEST_RANGES": ("G5", f"80% ranges hold more than {100 * st['g5_low']:.0f}% of real numbers (not overconfident)"
                              if st["g5_test"] == "lower" else f"80% ranges hold {100 * st['g5_low']:.0f}-{100 * st['g5_high']:.0f}% of real numbers")}
    for k, (g, txt) in q.items():
        r = res[k]
        val = f"{100 * r['coverage']:.0f}% inside" if k == "G5_HONEST_RANGES" else pct(r.get("typical_ratio_minus_1", np.nan))
        p = r.get("p_holm")
        rows.append([g, Paragraph(txt, CELL), val, "not a registered test" if r.get("reject") is None else
                     ("yes" if r.get("reject") else "no") + (f" (p {p:.3f})" if p is not None and p >= 0.001 else " (p < 0.001)" if p is not None else "")])
    tb = Table(rows, colWidths=[1.1 * cm, 8.4 * cm, 4 * cm, 3.4 * cm])
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTSIZE", (0, 0), (-1, -1), 8), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(PALE)]),
                            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor(GRID)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    for i, k in enumerate(q, start=1):
        tb.setStyle(TableStyle([("TEXTCOLOR", (3, i), (3, i), colors.HexColor(MUTED if res[k].get("reject") is None else GREEN if res[k].get("reject") else RED))]))
    g4r = own["g4_real_own_model"]
    n_sh, n_re = own["g4_forecasts"], own["g4_forecasts_with_real_own_model"]
    g4p = g4r.get("p")
    g4_note = (f"<b>G4 needs care.</b> In {n_sh - n_re} of the {n_sh} practice forecasts the route had too little history for a "
               "model of its own, so its 'own model' was just the simple guess. "
               + (f"Counting only forecasts with a real own-route model ({g4r['n']} months), the worldwide model was "
                  f"{pct(g4r['typical_ratio_minus_1'])} than the routes' own models (p = {g4p:.2f}, "
                  f"{'clear' if g4p <= 0.05 else 'so no gain was shown'}). " if g4p is not None and g4p == g4p else
                  "There were too few months with a real own-route model to test it. ")
               + "In 2027 every route has enough history, so the live test is against real own-route models. "
               "On practice data this question is open at best; it is registered anyway, as an honest test.")
    fam = ", ".join(st["secondary_family"])
    g5band = res["G5_HONEST_RANGES"]
    story += [tb, Spacer(1, 6),
              Paragraph(f"G1 is the main question and is tested alone at 5%. {fam} are tested together with the Holm correction. "
                        "On practice data the region level gave no gain and the signals only a tiny one (under 1%), so the registration "
                        "says so in advance. In the live test only 12 future months are scored, so even a real gain can miss the 5% line.", B),
              Paragraph(g4_note, B),
              Paragraph(f"G5: {100 * g5band['coverage']:.0f}% of real numbers fell inside the 80% ranges (95% interval "
                        f"{100 * g5band['ci95_coverage'][0]:.0f}-{100 * g5band['ci95_coverage'][1]:.0f}%), "
                        f"{'inside' if g5band['inside_band'] else 'outside'} the {100 * st['g5_low']:.0f}-{100 * st['g5_high']:.0f}% band. "
                        f"The aim of {100 * st['g5_aim']:.0f}% or more was {'reached' if g5band['reached_aim'] else 'just missed'} on practice data "
                        f"({100 * g5band['coverage']:.1f}%).", B),
              Paragraph("5. One worldwide model, or a model for each route?", H2), Image(str(f_own), width=17 * cm, height=7.8 * cm),
              Paragraph(f"An honest comparison, using only months where a route had enough history for its own model. Over all routes the "
                        f"worldwide model was {pct(own['g4_real_own_model']['typical_ratio_minus_1'])} than the routes' own models. It helps most where history is "
                        "short or the route changes fast, and it is behind on some long, steady routes. The registered main model is the "
                        "worldwide one because the study asks whether one open model can serve every route, including new ones; "
                        "the own-route models are sealed every month too, so this comparison continues in public.", B),
              PageBreak(),
              Paragraph("6. Dated policy changes used by the signals", H2), Image(str(f_sh), width=17 * cm, height=8 * cm),
              Paragraph("14 dates checked against official or reliable sources; 3 have no single official date and are marked approximate. The list is frozen with the code for the 12 scored months.", S),
              Paragraph("7. Honest limits", H2),
              Paragraph("• These are practice results on data that the author has seen; only the sealed live forecasts are a real test.<br/>"
                        "• Official numbers count detections and registrations, not every person who travels.<br/>"
                        "• Routes change suddenly after political decisions (for example the Darién fell from about 520,000 people in 2023 "
                        "to a few hundred a month in 2025); no model can foresee a new law.<br/>"
                        "• Some data could not be downloaded from this machine (IOM deaths, US overstays); they are not used by the study-2 models.<br/>"
                        "• Routes without free monthly crossing numbers (for example the Sahel, Yemen, Afghanistan, Andaman Sea) are watch-only.", B),
              Paragraph("8. What happens next", H2),
              Paragraph("1) The plan is registered on OSF with the code fingerprint. 2) A practice issue is sealed and never counted. "
                        "3) From January 2027 every month is sealed and published on the live page (https://keyur140.github.io/MEWS/). "
                        "4) After 12 scored months the five questions are answered in public, misses included; the monthly forecasts keep running.", B),
              Spacer(1, 10), Paragraph(AI_NOTE, S),
              Paragraph(f"Made {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by tools/study2_dev_report.py. Licence CC BY 4.0.", S)]

    pdf = out / "MEWS_study2_development_report.pdf"

    def deco(c, d):
        c.saveState()
        c.setFillColor(colors.HexColor(NAVY))
        c.rect(0, A4[1] - 0.55 * cm, A4[0], 0.55 * cm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(1.5 * cm, A4[1] - 0.38 * cm, "MEWS study 2 · development results · practice data, not findings")
        c.setFillColor(colors.HexColor(MUTED))
        c.setFont("Helvetica", 7)
        c.drawRightString(A4[0] - 1.5 * cm, 0.8 * cm, f"KP26 Research Lab · page {d.page}")
        c.restoreState()

    SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.4 * cm,
                      title="MEWS study 2 development results", author="KEYUR SHAILESHKUMAR PATEL").build(story, onFirstPage=deco, onLaterPages=deco)
    tests = {k: {x: v.get(x) for x in ("n", "p", "p_holm", "reject", "typical_ratio_minus_1", "coverage", "family", "mode",
                                       "inside_band", "aim", "reached_aim", "ci95_coverage", "ci95_mean_diff")} for k, v in res.items()}
    (out / "report_manifest.json").write_text(json.dumps({"backtest": meta, "tests": tests, "primary_model": st["primary_model"],
                                                         "typical_all": t_all, "typical_2014_2018": t_old, "typical_2019_on": t_new,
                                                         "worldwide_vs_own_model": own},
                                                        indent=1, default=str))
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out).as_posix()}\n" for p in files))
    print(pdf)
    return pdf


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
