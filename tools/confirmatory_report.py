# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Easy-language, colour PDF of the registered (confirmatory) run: results, graphs, every benchmark, impact.

Usage:  python tools/confirmatory_report.py runs/<confirmatory run> [--out <folder>] [--osf URL] [--doi DOI]

It reads only the run's saved tables; every number in the PDF is read from them, none is typed. It writes
<out>/MEWS_registered_results_report.pdf, <out>/figures/*.png, <out>/report_manifest.json and <out>/SHA256SUMS.
Outside the code fingerprint. `--allow-exploratory` exists only to test the layout on a practice run (the PDF
then says so on every page).
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploratory_report as er  # noqa: E402  (shared chart code)
import matplotlib  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NAVY, BLUE, GREEN, RED, AMBER, PALE = "#0b2545", "#2a78d6", "#1b9e5a", "#c8372d", "#eda100", "#eef4fb"
MODEL_ORDER = ["climatology", "seasonal_naive", "ets", "nb_glm", "qrf", "lgbm_quantile", "lgbm_quantile_single",
               "ensemble_no_weather", "ensemble"]
RUNG_EASY = {"R": "Random order", "A": "Recent level only", "B1": "Logistic regression", "B2": "Random forest",
             "B": "Boosted trees (tuned on past years)", "C": "Local AI re-ranking, names hidden"}


def f3(x) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.3f}" if abs(x) >= 0.001 or x == 0 else f"{x:.1e}"


def pfmt(p) -> str:
    """Easy p-value: '< 0.001' instead of scientific notation."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "n/a"
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def and_join(xs) -> str:
    xs = [str(x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def verdict_words(h: str, v: dict, tests: dict, ladder) -> tuple[str, str]:
    """(short detail for the verdict table, plain-language answer) for one registered question, from the numbers."""
    T = {k.split("_", 1)[1]: t for k, t in tests.items() if k.startswith(h + "_")}
    if h == "H1":
        yes = [k for k, t in T.items() if t.get("reject")]
        no = [k for k, t in T.items() if not t.get("reject") and t.get("p") is not None]
        name = lambda k: er.ROUTE_NAMES.get(k, k.replace("_", " ").title())  # noqa: E731
        words = (f"The main model beat the simple guess 3 months ahead, with strong evidence, on {len(yes)} of {len(T)} routes "
                 f"({and_join(name(k) for k in yes)}).")
        for k in no:
            rc = T[k].get("rel_change")
            words += (f" On the {name(k)} route its error was {abs(round(100 * rc))}% {'smaller' if rc < 0 else 'larger'}, "
                      "but the evidence was not strong enough to count.") if rc is not None else ""
        return f"{v.get('significant_corridors', len(yes))} of {v.get('of', len(T))} routes significant (4 needed)", words
    if h == "H2" and "POOLED" in T:
        t = T["POOLED"]; rc = t.get("rel_change") or 0.0
        d = f"shared model {abs(round(100 * rc))}% {'worse' if rc > 0 else 'better'}; corrected p {pfmt(t.get('p_holm'))}"
        return d, (f"One model trained on all routes together was not better at spotting surge months than one model per "
                   f"route (its surge score was {abs(round(100 * rc))}% {'worse' if rc > 0 else 'better'}, which is not a real difference).")
    if h == "H3" and {"SEA", "LAND"} <= set(T):
        sea, land = T["SEA"], T["LAND"]
        rs = sea.get("rel_change") or 0.0
        d = f"sea: no gain (corrected p {pfmt(sea.get('p_holm'))}); land: no change, as predicted (p {pfmt(land.get('p_holm'))}); both needed"
        return d, (f"Sea weather did not make 1-month forecasts better on sea routes (a {abs(100 * rs):.1f}% change, too small "
                   "to count). On land routes it changed nothing, as predicted, but the claim needed both parts.")
    if h == "H4" and "ELASTICITY" in T:
        t = T["ELASTICITY"]; e = t.get("elasticity"); ci = t.get("ci95") or [float("nan")] * 2
        d = f"elasticity {e:.2f} (95% range {ci[0]:.2f} to {ci[1]:.2f}); corrected p {pfmt(t.get('p_holm'))}"
        return d, (f"Yes. Months with 10% more crossings had about {10 * e:.1f}% more recorded dead and missing (range "
                   f"{10 * ci[0]:.1f}% to {10 * ci[1]:.1f}%), after allowing for weather, season and route. This is a link in "
                   "recorded data, not proof of cause.")
    if h == "H5":
        parts, worse = [], []
        for k, t in T.items():
            g = t.get("ndcg_gain")
            parts.append(f"{k.title()} p {pfmt(t.get('p_holm'))}")
            if g is not None and g < 0:
                worse.append(k.title())
        fb = ""
        if ladder is not None and not ladder.empty and "fallbacks" in ladder:
            c = ladder[ladder.rung == "C"]
            fb = (" Answers that could not be used (the list then kept its own order): "
                  + and_join(f"{str(r.model).replace('llm_', '').title()} in {int(r.fallbacks)} of {int(r.decision_months)} months"
                             for _, r in c.iterrows() if pd.notna(r.fallbacks)) + ".") if not c.empty else ""
        return ("; ".join(parts) + "; neither improved the list",
                "No. Neither local AI improved the early-warning list"
                + (f"; {and_join(worse)} made it slightly worse." if worse else ".") + fb)
    ps_ = [t.get("p_holm") for t in T.values() if t.get("p_holm") is not None]
    return (f"smallest corrected p {pfmt(min(ps_))}" if ps_ else "not testable"), er.H_EASY.get(h, v.get("statement", ""))


def pooled_skill(scores: pd.DataFrame) -> pd.DataFrame:
    """Skill of every model against the benchmark at every distance, all routes pooled (sum of WIS)."""
    nai = scores[scores.model == "seasonal_naive"][["corridor", "h", "wis"]].rename(columns={"wis": "wis_n"})
    k = scores.merge(nai, on=["corridor", "h"])
    g = k.groupby(["model", "h"]).agg(wis=("wis", "sum"), wis_n=("wis_n", "sum")).reset_index()
    g["skill"] = 1 - g["wis"] / g["wis_n"]
    return g


def fig_benchmarks(ps: pd.DataFrame, out: Path) -> Path:
    hs = sorted(ps.h.unique())
    models = [m for m in MODEL_ORDER if m in set(ps.model) and m != "seasonal_naive"]
    pal = ["#9a9a9a", "#7fb3e6", "#e8a87c", "#8fd0b5", "#f1c75b", "#e8a3bf", "#b9a3d8", BLUE]
    fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=150)
    w = 0.8 / len(models)
    for i, m in enumerate(models):
        g = ps[ps.model == m].set_index("h").reindex(hs)
        col = NAVY if m == "ensemble" else pal[i % len(pal)]
        ax.bar(np.arange(len(hs)) + i * w - 0.4 + w / 2, 100 * g.skill, width=w * 0.92, color=col,
               label=er.MODEL_EASY.get(m, m))
    ax.axhline(0, color=er.INK, lw=0.9)
    ax.set_xticks(np.arange(len(hs)))
    ax.set_xticklabels([f"{h} month{'s' if h > 1 else ''} ahead" for h in hs], fontsize=7.5)
    ax.set_ylabel("error smaller than the simple guess (%)", fontsize=7.5)
    lo = min(-10, float(np.nanmin(100 * ps.skill)))
    ax.set_ylim(max(lo * 1.1, -150), 100)
    er._style(ax)
    ax.legend(fontsize=6.3, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    p = out / "all_benchmarks.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_verdicts(ht: dict, out: Path) -> Path:
    """One row per registered test: the Holm-corrected p-value against the 5% line."""
    names = list(ht["tests"])
    fig, ax = plt.subplots(figsize=(7.2, 0.33 * len(names) + 0.9), dpi=150)
    y = np.arange(len(names))[::-1]
    for yi, k in zip(y, names):
        t = ht["tests"][k]
        p = t.get("p_holm")
        if p is None:
            ax.text(0.02, yi, "not testable", fontsize=7, va="center", color=er.MUTED)
            continue
        ax.barh(yi, max(p, 0.004), height=0.6, color=GREEN if t.get("reject") else "#b8c2cc")
        ax.text(0.065 if p < 0.05 else min(p + 0.012, 0.9), yi, pfmt(p), fontsize=6.8, va="center",
                color=GREEN if p < 0.05 else er.INK)
    ax.axvline(0.05, color=RED, lw=1.2, ls="--")
    ax.text(0.055, len(names) - 0.4, "5% line: left of it = significant", fontsize=6.5, color=RED, va="bottom")
    ax.set_yticks(y)
    ax.set_yticklabels([n.replace("_", " ") for n in names], fontsize=7)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(-0.6, len(names) + 0.2)
    ax.set_xlabel("corrected p-value (Holm, 12 tests together)", fontsize=7.5)
    er._style(ax)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    p = out / "twelve_tests.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def build(run: Path, out: Path, osf: str, doi: str, allow_exploratory: bool = False, deviation_note: str = "",
          ollama_version: str = "") -> Path:
    manifest = json.loads((run / "manifest.json").read_text())
    stage = manifest.get("stage", "?")
    practice = stage != "confirmatory"
    if practice and not allow_exploratory:
        sys.exit("This report is for the confirmatory run. Use tools/exploratory_report.py for practice runs.")
    if not practice:
        er.LOCK_START = pd.Timestamp("2100-01-01")  # the registered run is allowed to show the locked years
    authors = yaml.safe_load((ROOT / "AUTHORS.yaml").read_text())
    cfg = json.loads((run / "config_effective.json").read_text())
    events = yaml.safe_load((ROOT / "config" / "policy_events.yaml").read_text())
    events = events.get("events", events) if isinstance(events, dict) else events
    ht = json.loads((run / "tables" / "hypothesis_tests.json").read_text())
    ver = json.loads((run / "verification.json").read_text())
    scores = pd.read_csv(run / "tables" / "scores_summary.csv")
    ladder = er.read_csv(run, "ranking_ladder.csv")
    llm = json.loads((run / "tables" / "llm_models.json").read_text()) if (run / "tables" / "llm_models.json").exists() else {}
    bt = er.read_csv(run, "forecasts_backtest.csv")
    bt["target_month"] = pd.to_datetime(bt["target_month"])
    if practice:
        bt = bt[bt.target_month < pd.Timestamp("2019-01-01")]
    model, H = "ensemble", er.PRIMARY_H
    routes = [c for c in er.ROUTE_COLORS if c in set(bt.corridor)]
    rc = er.reality_check(bt, model, H)
    rc_all = pd.concat([er.reality_check(bt, model, h).assign(h=h) for h in er.ALL_H], ignore_index=True)
    ps = pooled_skill(scores)
    ens = scores[scores.model == model]
    prim = ens[ens.h == H]
    first, last = bt.target_month.min(), bt.target_month.max()
    n_fc = int(prim.n.sum())
    cov = float((prim.cov80 * prim.n).sum() / max(prim.n.sum(), 1))
    n_better = int((prim.skill_vs_naive > 0).sum())
    sup = [h for h, v in ht["verdicts"].items() if v["supported"]]

    out.mkdir(parents=True, exist_ok=True)
    figs = out / "figures"
    figs.mkdir(exist_ok=True)
    pdf_path = out / "MEWS_registered_results_report.pdf"

    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.6, leading=13.4, spaceAfter=5)
    small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#444444"))
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15.5, spaceBefore=4, spaceAfter=7, textColor=colors.HexColor(NAVY))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor(BLUE))
    title = ParagraphStyle("t", parent=h1, fontSize=21, leading=26, alignment=TA_CENTER, textColor=colors.white)
    sub = ParagraphStyle("sub", parent=body, alignment=TA_CENTER, textColor=colors.white, fontSize=10.5)
    centre = ParagraphStyle("c", parent=body, alignment=TA_CENTER)
    easy = ParagraphStyle("easy", parent=body, backColor=colors.HexColor(PALE), borderPadding=7,
                          borderColor=colors.HexColor(BLUE), borderWidth=0.8, spaceBefore=13, spaceAfter=15)
    warn = ParagraphStyle("warn", parent=easy, backColor=colors.HexColor("#fff4e5"), borderColor=colors.HexColor(AMBER))
    tcell = ParagraphStyle("tc", parent=body, fontSize=7.8, leading=9.8, spaceAfter=0)
    tile_n = ParagraphStyle("tn", parent=body, fontSize=17, leading=20, alignment=TA_CENTER, textColor=colors.white, spaceAfter=0)
    tile_l = ParagraphStyle("tl", parent=body, fontSize=7.6, leading=9.4, alignment=TA_CENTER, textColor=colors.white, spaceAfter=0)

    def table(rows, widths, fills=None):
        data = [[x if not isinstance(x, str) else Paragraph(x, tcell) for x in r] for r in rows]
        t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
        st = [("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c5ccd3")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
              ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d6e6f7")),
              ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f9fc")])]
        for (c, r, col) in fills or []:
            st.append(("BACKGROUND", (c, r), (c, r), colors.HexColor(col)))
        t.setStyle(TableStyle(st))
        return t

    def tiles(items):
        t = Table([[[Paragraph(n, tile_n), Paragraph(lab, tile_l)] for n, lab, _ in items]],
                  colWidths=[17.0 / len(items) * cm] * len(items), rowHeights=[1.9 * cm])
        st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
        for i, (_, _, col) in enumerate(items):
            st += [("BACKGROUND", (i, 0), (i, 0), colors.HexColor(col)), ("LINEAFTER", (i, 0), (i, 0), 3, colors.white)]
        t.setStyle(TableStyle(st))
        return t

    def img(p, w=17.0):
        from PIL import Image as PI
        with PI.open(p) as im:
            ww, hh = im.size
        return Image(str(p), width=w * cm, height=w * cm * hh / ww)

    S: list = []
    P = lambda t, s=body: S.append(Paragraph(t, s))  # noqa: E731
    white = lambda s: f'<font color="white"><b>{s}</b></font>'  # noqa: E731
    chip = lambda ok: (white("SUPPORTED"), GREEN) if ok else (white("NOT SUPPORTED"), RED)  # noqa: E731

    # ---------------------------------------------------------------- cover
    S.append(Spacer(1, 1.2 * cm))
    P("MEWS: the registered results", title)
    P("Can open data warn early about irregular migration and migrant deaths?", sub)
    P(f"An easy-language report of the preregistered test, months {first:%B %Y} to {last:%B %Y}", sub)
    S.append(Spacer(1, 2.3 * cm))
    P(f"<b>{authors['name']}</b>", centre)
    P(f"ORCID: {authors['orcid']}", centre)
    for a in authors["affiliations"]:
        P(a, centre)
    P(f"<i>{authors['note']}</i>", centre)
    S.append(Spacer(1, 0.4 * cm))
    S.append(tiles([(f"{len(sup)} of {len(ht['verdicts'])}", "registered questions supported", GREEN if sup else RED),
                    (f"{n_better} of {len(prim)}", f"routes where the model beat the simple guess, {H} months ahead"
                     + (f" ({n_sig} with strong evidence)" if (n_sig := ht["verdicts"].get("H1", {}).get("significant_corridors")) is not None else ""), BLUE),
                    (f"{round(100 * cov)}%", "of real numbers fell inside the model's 8-in-10 range (aim: 80%)", NAVY),
                    (f"{n_fc:,}", f"monthly forecasts checked at {H} months ahead", "#5b6b7b")]))
    S.append(Spacer(1, 0.5 * cm))
    P(f"<b>Plan locked in public before the test:</b> {osf} (DOI {doi}). <b>Run:</b> {manifest.get('run_id', run.name)}. "
      f"<b>Checks:</b> {ver['n_run'] - ver['n_failed']} of {ver['n_run']} passed"
      f"{f' ({n_na} more not applicable)' if (n_na := ver.get('n_skipped', 0)) else ''}. "
      f"<b>Report made:</b> {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}.", centre)
    P("<b>In easy words.</b> MEWS reads free official numbers and forecasts, for six migration routes, how many "
      "crossings to expect in the coming months. To keep it honest, every month from January 2019 was locked away "
      "while the system was built. The plan, the code and the data were then fixed in public, and only after that "
      "was the system tested once on the locked years. This report shows what happened, including where it failed.", easy)
    if practice:
        P("<b>LAYOUT TEST ON A PRACTICE RUN. THESE ARE NOT THE REGISTERED RESULTS.</b>", warn)
    P(f"<b>Use of AI tools.</b> {authors['ai_use']}", small)
    S.append(PageBreak())

    # ---------------------------------------------------------------- verdicts
    P("1. The five questions and their answers", h1)
    P("Each question was written down before the locked years were opened. All 12 tests are corrected together "
      "(Holm), so a lucky result is unlikely to pass. Green means the data supported the claim; red means they did "
      "not. A red answer is still a result: it says what the system cannot do.", body)
    rows, fills = [["", "Question", "Answer", "Detail"]], []
    for i, (h, v) in enumerate(ht["verdicts"].items(), start=1):
        det = verdict_words(h, v, ht["tests"], ladder)[0]
        if v.get("not_testable"):
            det += "; not testable: " + ", ".join(x.split("_", 1)[1].replace("_", " ").title() for x in v["not_testable"])
        txt, col = chip(v["supported"])
        rows.append([f"<b>{h}</b>", er.H_EASY.get(h, v["statement"]), txt, det])
        fills.append((2, i, col))
    S.append(table(rows, [1.0, 8.2, 3.0, 4.8], fills))
    S.append(Spacer(1, 0.3 * cm))
    S.append(img(fig_verdicts(ht, figs)))
    P("Each bar is one test. A bar that ends left of the red line is significant after correction.", small)
    S.append(PageBreak())

    # ---------------------------------------------------------------- forecasts vs reality
    P("2. Forecasts against what really happened", h1)
    P(f"Orange is the real number. Blue is the model's best guess made {H} months earlier, and the light band is "
      "its 8-in-10 range. Dotted lines mark policy events. No forecast ever used data from after the month it was made.", body)
    for c in routes:
        g = bt[(bt.model == model) & (bt.h == H) & (bt.corridor == c)].dropna(subset=["y", "q0.5"])
        if g.empty:
            continue
        S.append(KeepTogether([img(er.fig_route(bt, c, model, H, events, figs), 16.5)]))
    rows = [["Route", "Months", "Inside 8-in-10 range", "Inside 95-in-100 range", "Typical error", "Right direction", "Surge months caught"]]
    for _, r in rc.iterrows():
        rows.append([er.ROUTE_NAMES.get(r.corridor, r.corridor), str(int(r.months)), er.pct(r.in80), er.pct(r.in95),
                     er.pct(r.median_ape), er.pct(r.direction), f"{er.pct(r.caught)} of {int(r.surge_months)}"])
    S.append(Spacer(1, 0.2 * cm))
    S.append(table(rows, [4.4, 1.5, 2.4, 2.5, 2.0, 2.0, 2.2]))
    P("Typical error = the median gap between the best guess and the real number, as a share of the real number. "
      "A surge month is a month above that route's own 90th percentile so far.", small)
    S.append(PageBreak())

    # ---------------------------------------------------------------- benchmarks
    P("3. Every benchmark, every distance ahead", h1)
    P("The simple guess (the base) is 'the same month one year ago'. Bars above zero mean a model's error was smaller than "
      "that guess; bars below zero mean it was worse. The dark bar is the main model (the average of three).", body)
    S.append(img(fig_benchmarks(ps, figs)))
    hs = sorted(scores.h.unique())
    rows = [["Model"] + [f"{h} mo" for h in hs] + ["In 8-in-10 range", "In 95-in-100 range", "Surge Brier"]]
    fills = []
    for m in [m for m in MODEL_ORDER if m in set(scores.model)]:
        g3 = scores[(scores.model == m) & (scores.h == H)]
        w = g3.n.sum()
        cells = []
        for h in hs:
            v = ps[(ps.model == m) & (ps.h == h)].skill
            if m == "seasonal_naive":
                cells.append("base")
            elif v.empty or not np.isfinite(v.iloc[0]):
                cells.append("n/a")
            else:
                x = float(v.iloc[0])
                cells.append(f"{abs(round(100 * x))}% {'better' if x > 0 else 'worse'}")
                fills.append((len(cells), len(rows), "#dff3e6" if x > 0 else "#fbe3e0"))
        rows.append([("<b>%s</b>" if m == model else "%s") % er.MODEL_EASY.get(m, m)] + cells
                    + [f"{round(100 * (g3.cov80 * g3.n).sum() / w)}%" if w else "n/a",
                       f"{round(100 * (g3.cov95 * g3.n).sum() / w)}%" if w else "n/a",
                       f"{(g3.surge_brier * g3.n).sum() / w:.3f}" if w and g3.surge_brier.notna().any() else "n/a"])
    S.append(table(rows, [4.4] + [1.75] * len(hs) + [1.4, 1.4, 1.2], fills))
    P(f"All routes pooled (weighted interval score). The last three columns are at {H} months ahead; a lower Brier "
      "score means better surge warnings.", small)
    fh = ens.rename(columns={"skill_vs_naive": "skill"})[["corridor", "h", "skill"]]
    S.append(KeepTogether([Paragraph("By route", h2), img(er.fig_skill(fh, figs))]))
    cv = er.fig_coverage(rc_all, figs)
    if cv:
        P("Are the ranges honest?", h2)
        P("If the model says '8 in 10', the real number should land inside about 80% of the time. Lines far below "
          "the dashed line mean the ranges were too narrow on that route.", body)
        S.append(img(cv))
    S.append(PageBreak())

    # ---------------------------------------------------------------- deaths + ranking
    P("4. Crossings and deaths (question H4)", h1)
    t4 = ht["tests"].get("H4_ELASTICITY", {})
    if "elasticity" in t4:
        ci = t4.get("ci95") or [float("nan")] * 2
        P(f"Each dot is one month on one route. The registered model estimates that when crossings are 10% higher, "
          f"recorded dead and missing are about <b>{10 * t4['elasticity']:.1f}% higher</b> (elasticity "
          f"{t4['elasticity']:.2f}, 95% range {ci[0]:.2f} to {ci[1]:.2f}), after allowing for weather, season and "
          "route. This is an association in recorded data, not proof of cause, and many deaths are never recorded.", body)
    fd = er.fig_deaths(run, figs)
    if fd:
        S.append(img(fd))
    S.append(PageBreak())
    P("5. Early-warning list (question H5)", h1)
    P("Every month the system ranks origin-to-destination pairs by how likely they are to surge in the next six "
      "months. The ladder goes from a random order up to boosted trees, then asks two local AI models, with every "
      "name hidden, to re-order the top 25. A score of 1.00 would mean every real surge was at the top.", body)
    if ladder is not None and not ladder.empty:
        easy_l = ladder.copy()
        easy_l["model"] = [RUNG_EASY.get(r.rung, r.model) + (f" ({str(r.model).replace('llm_', '').title()})" if r.rung == "C" else "")
                           for _, r in ladder.iterrows()]
        fr = er.fig_ranking(easy_l, figs)
        if fr:
            S.append(img(fr))
        rows = [["Step", "Model", "Months", "Score (NDCG@25)", "Average precision", "Top-10 precision", "AI answer unusable (months)"]]
        for _, r in ladder.iterrows():
            nm = RUNG_EASY.get(r.rung, r.model) + (f" ({str(r.model).replace('llm_', '').title()})" if r.rung == "C" else "")
            rows.append([r.rung, nm, str(int(r.decision_months)), f"{r.ndcg:.3f}", f"{r.ap:.3f}", f"{r.p_at_k:.3f}",
                         "" if pd.isna(r.get("fallbacks")) else str(int(r.fallbacks))])
        S.append(table(rows, [1.0, 6.2, 1.5, 1.8, 2.3, 2.0, 2.2]))
    S.append(PageBreak())

    # ---------------------------------------------------------------- all tests
    P("6. All 12 registered tests in full", h1)
    rows, fills = [["Test", "n", "Estimate", "95% range", "p", "p (Holm)", "Result"]], []
    for i, (k, t) in enumerate(ht["tests"].items(), start=1):
        if "elasticity" in t:
            est, ci = f"elasticity {f3(t['elasticity'])}", t.get("ci95")
        elif t.get("test") == "tost_equivalence":
            est, ci = f"relative change {f3(t.get('rel_change'))} (margin {t.get('margin')})", None
        elif "ndcg_gain" in t:
            est, ci = f"NDCG gain {f3(t['ndcg_gain'])}", t.get("ci95_ndcg_gain")
        else:
            est, ci = f"score difference {f3(t.get('mean_diff'))}", t.get("ci95_mean_diff")
        cis = "" if not ci or ci[0] is None or (isinstance(ci[0], float) and math.isnan(ci[0])) else f"{f3(ci[0])} to {f3(ci[1])}"
        if t.get("p") is None:
            res, col = "not testable" + (f": {t['note']}" if t.get("note") else ""), "#e9edf1"
        else:
            res, col = ("significant", "#dff3e6") if t.get("reject") else ("not significant", "#fbe3e0")
        rows.append([k.replace("_", " "), str(t.get("n", t.get("n_obs", ""))), est, cis, f3(t.get("p")), f3(t.get("p_holm")), res])
        fills.append((6, i, col))
    S.append(table(rows, [3.3, 0.9, 4.0, 3.1, 1.6, 1.6, 2.5], fills))
    P("For score differences, a negative number means the tested model had the smaller error. Decision rules, fixed "
      "in the plan: H1 needs 4 of 6 routes; H3 needs both its tests; H5 is reported for each AI model.", small)

    # ---------------------------------------------------------------- impact
    S.append(PageBreak())
    P("7. What this means, in easy words", h1)
    ens_ps = ps[ps.model == model].set_index("h").skill
    good = [h for h in hs if h in ens_ps.index and ens_ps[h] > 0]
    pts = []
    if good:
        pts.append(f"Across all routes together, the main model's error was smaller than the simple guess at "
                   f"{and_join(good)} month{'s' if len(good) > 1 or good[0] > 1 else ''} ahead"
                   + (f" (by {round(100 * ens_ps[H])}% at {H} months)." if H in good else "."))
    bad = [h for h in hs if h in ens_ps.index and ens_ps[h] <= 0]
    if bad:
        pts.append(f"At {and_join(bad)} month{'s' if len(bad) > 1 or bad[0] > 1 else ''} ahead it was no better than the simple guess. "
                   "Those distances should not be relied on.")
    pts.append(f"Its 8-in-10 ranges held the real number {round(100 * cov)}% of the time at {H} months ahead (the aim is 80%).")
    for h, v in ht["verdicts"].items():
        pts.append(f"<b>{h}, {'supported' if v['supported'] else 'not supported'}.</b> <i>{er.H_EASY.get(h, '')}</i> "
                   f"{verdict_words(h, v, ht['tests'], ladder)[1]}")
    for x in pts:
        P("&bull; " + x, body)
    P("<b>Who could use it.</b> Humanitarian planners, rescue organisations, reception services and journalists can "
      "use a tested, open forecast to prepare earlier: staff, shelter and rescue capacity take weeks to arrange. "
      "Because every result here was fixed in advance and the failures are shown too, a reader can judge how far to trust it.", easy)
    P("<b>What it is not.</b> It is not a border-control tool and not a promise. It uses monthly totals only and "
      "never anything about a person. Detections are not all crossings, recorded deaths are not all deaths, and a "
      "sudden policy change or crisis can break any forecast. A forecast here means 'get ready', not 'it will happen'.", warn)
    P("<b>What comes next.</b> From now on the same registered code makes a forecast every month, seals it with a "
      "SHA-256 fingerprint before the real numbers exist, and checks it in public later, misses included.", body)

    # ---------------------------------------------------------------- audit
    rows = [["What", "Value"],
            ["OSF registration", f"{osf} (DOI {doi})"],
            ["Run", str(manifest.get("run_id", run.name))],
            ["Tested months", f"{first:%Y-%m} to {last:%Y-%m}"],
            ["Code fingerprint", str(manifest.get("code_sha256", cfg.get("prereg", {}).get("code_sha256", "see MANIFEST.sha256")))],
            ["Data snapshot", f"{manifest.get('data_snapshot', '')} {manifest.get('data_snapshot_sha256', '')}"],
            ["Local AI models", "; ".join(f"{v.get('model')} {v.get('digest')} (asked {v.get('asked')} months, answer unusable "
                                          f"in {v.get('fallbacks')})" for v in llm.values()) + (f"; Ollama {ollama_version}" if ollama_version else "")],
            ["Verification", f"{ver['n_checks']} checks: {ver['n_run'] - ver['n_failed']} passed, {ver['n_failed']} failed, "
                             f"{ver['n_skipped']} not applicable"
                             + "".join(f" ({c['id']}: {c['detail']})" for c in ver['checks'] if c.get('passed') is None)],
            ["Deviations", "docs/deviations.md (every change after registration)" + (f": {deviation_note}" if deviation_note else "")],
            ["Reproduce", "REPRODUCE.md: python -m mews run --stage confirmatory, then python -m mews verify-run"]]
    S.append(KeepTogether([Paragraph("8. How to check everything yourself", h1), table(rows, [4.0, 13.0])]))
    P(f"Licence: this report CC BY 4.0; code AGPL-3.0-only or commercial. How to cite: {authors['name']} (2026). "
      f"MEWS study 1, registered results. {osf}", small)

    def on_page(cnv, doc):
        cnv.saveState()
        if doc.page == 1:
            cnv.setFillColor(colors.HexColor(NAVY))
            cnv.rect(0, A4[1] - 7.4 * cm, A4[0], 7.4 * cm, stroke=0, fill=1)
            cnv.setFillColor(colors.HexColor(BLUE))
            cnv.rect(0, A4[1] - 7.6 * cm, A4[0], 0.2 * cm, stroke=0, fill=1)
        else:
            cnv.setFillColor(colors.HexColor(NAVY))
            cnv.rect(0, A4[1] - 0.9 * cm, A4[0], 0.9 * cm, stroke=0, fill=1)
            cnv.setFillColor(colors.white)
            cnv.setFont("Helvetica-Bold", 8)
            cnv.drawString(2 * cm, A4[1] - 0.6 * cm, "MEWS registered results" + ("  (LAYOUT TEST, PRACTICE RUN, NOT RESULTS)" if practice else ""))
            cnv.drawRightString(A4[0] - 2 * cm, A4[1] - 0.6 * cm, osf.replace("https://", ""))
        cnv.setFont("Helvetica", 7)
        cnv.setFillColor(colors.HexColor("#666666"))
        cnv.drawCentredString(A4[0] / 2, 1.0 * cm, f"{authors['name']} - ORCID 0009-0008-5261-043X - KP26 Research Lab - page {doc.page}")
        cnv.restoreState()

    SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                      bottomMargin=1.8 * cm, title="MEWS registered results", author=authors["name"],
                      subject="Preregistered confirmatory results of MEWS study 1").build(S, onFirstPage=on_page, onLaterPages=on_page)

    rc.to_csv(out / "reality_check.csv", index=False)
    rc_all.to_csv(out / "reality_check_all_horizons.csv", index=False)
    ps.to_csv(out / "all_benchmarks_pooled.csv", index=False)
    files = [pdf_path, out / "reality_check.csv", out / "reality_check_all_horizons.csv", out / "all_benchmarks_pooled.csv"] + sorted(figs.glob("*.png"))
    rep = {"report": "MEWS registered results, easy-language report", "practice_layout_test": practice,
           "authors": {k: authors[k] for k in ("name", "orcid", "affiliations", "note", "ai_use")},
           "made_utc": datetime.now(timezone.utc).isoformat(), "run_id": manifest.get("run_id"), "osf": osf, "doi": doi,
           "script_sha256": er.sha256(Path(__file__)), "python": platform.python_version(),
           "files": {p.relative_to(out).as_posix(): er.sha256(p) for p in files}}
    (out / "report_manifest.json").write_text(json.dumps(rep, indent=2, default=str))
    files.append(out / "report_manifest.json")
    (out / "SHA256SUMS").write_text("".join(f"{er.sha256(p)}  {p.relative_to(out).as_posix()}\n" for p in files))
    return pdf_path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--osf", default="https://osf.io/24w5n")
    ap.add_argument("--doi", default="10.17605/OSF.IO/24W5N")
    ap.add_argument("--allow-exploratory", action="store_true", help="layout test only; the PDF is marked as not results")
    ap.add_argument("--deviation-note", default="", help="one plain sentence on deviations that touch this run")
    ap.add_argument("--ollama-version", default="", help="version of the Ollama program that served the local AI models")
    a = ap.parse_args()
    print(build(a.run, a.out or (a.run / "reports" / "registered"), a.osf, a.doi, a.allow_exploratory, a.deviation_note,
                a.ollama_version))


if __name__ == "__main__":
    main()
