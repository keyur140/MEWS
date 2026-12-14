# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Figures, HTML report, PDF report and one-page country briefs for every run."""
from __future__ import annotations

import html
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PALETTE = ["#2a6fdb", "#e07b39", "#3a9e6b", "#b34a8f", "#7a6fd0", "#c9a227", "#5a5a5a"]


def _style():
    plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.25, "font.size": 9})


def author_line(a: dict) -> str:
    return f"{a['name']} (ORCID {a['orcid'].rsplit('/', 1)[-1]})"


def figures(run_dir: Path, panel: pd.DataFrame, latest: pd.DataFrame, summ: pd.DataFrame, cfg,
            press: pd.DataFrame | None, shap: dict | None) -> dict[str, Path]:
    _style()
    out = {}
    fig_dir = run_dir / "figures"
    qs = cfg["evaluation"]["quantiles"]
    # 1. corridor history + forecast fan
    import matplotlib.dates as mdates
    cors = list(panel["corridor"].unique())
    last_obs = panel.loc[panel["crossings"].notna(), "month"].max()  # exploratory runs hide the locked period
    fig, axes = plt.subplots(int(np.ceil(len(cors) / 2)), 2, figsize=(10, 2.6 * np.ceil(len(cors) / 2)), squeeze=False)
    for ax, c in zip(axes.flat, cors):
        p = panel[(panel["corridor"] == c) & (panel["month"] >= last_obs - pd.DateOffset(years=6))
                  & (panel["month"] <= last_obs)]
        ax.plot(p["month"], p["crossings"], color="#333", lw=1, label="observed")
        f = latest[latest["corridor"] == c].sort_values("target_month") if not latest.empty else pd.DataFrame()
        if not f.empty:
            ax.fill_between(f["target_month"], f["q0.025"], f["q0.975"], color=PALETTE[0], alpha=0.15, label="95%")
            ax.fill_between(f["target_month"], f["q0.1"], f["q0.9"], color=PALETTE[0], alpha=0.3, label="80%")
            ax.plot(f["target_month"], f["q0.5"], color=PALETTE[0], marker="o", ms=3, lw=1.2, label="median")
        ax.set_title(cfg["corridors"][c]["label"], fontsize=9, loc="left")
        ax.set_ylim(bottom=0)
        loc = mdates.AutoDateLocator(maxticks=7)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    for ax in list(axes.flat)[len(cors):]:
        ax.axis("off")
    axes.flat[0].legend(fontsize=7, frameon=False)
    fig.suptitle("Monthly crossings: last 6 observed years and forecasts from the latest month", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    out["fan"] = fig_dir / "forecast_fan.png"
    fig.savefig(out["fan"])
    plt.close(fig)
    # 2. skill by horizon
    if not summ.empty:
        s = summ[summ["model"] == cfg["models"]["primary_model"]]
        fig, ax = plt.subplots(figsize=(7, 3.4))
        for i, (c, g) in enumerate(s.groupby("corridor")):
            g = g.sort_values("h")
            ax.plot(g["h"], g["skill_vs_naive"], marker="o", color=PALETTE[i % len(PALETTE)], label=c)
        ax.axhline(0, color="#999", lw=1, ls="--")
        ax.set_xlabel("horizon (months ahead)")
        ax.set_ylabel("skill vs seasonal naive (1 - WIS ratio)")
        ax.set_title("How far ahead the primary model beats the simple benchmark (above 0 = better)", loc="left", fontsize=10)
        ax.legend(fontsize=7, frameon=False, ncol=2)
        fig.tight_layout()
        out["skill"] = fig_dir / "skill_by_horizon.png"
        fig.savefig(out["skill"])
        plt.close(fig)
        # 3. coverage
        h0 = cfg["evaluation"]["primary_horizon"]
        cv = summ[(summ["h"] == h0)].pivot_table(index="model", values=["cov80", "cov95"], aggfunc="mean")
        fig, ax = plt.subplots(figsize=(7, 3))
        x = np.arange(len(cv))
        ax.bar(x - 0.2, cv["cov80"], 0.4, color=PALETTE[0], label="80% interval")
        ax.bar(x + 0.2, cv["cov95"], 0.4, color=PALETTE[1], label="95% interval")
        ax.axhline(0.8, color=PALETTE[0], ls="--", lw=1)
        ax.axhline(0.95, color=PALETTE[1], ls="--", lw=1)
        ax.set_xticks(x, cv.index, rotation=20, fontsize=7)
        ax.set_ylim(0, 1)
        ax.set_title(f"Interval coverage at {h0} months (dashed = target)", loc="left", fontsize=10)
        ax.legend(fontsize=7, frameon=False)
        fig.tight_layout()
        out["coverage"] = fig_dir / "coverage.png"
        fig.savefig(out["coverage"])
        plt.close(fig)
    # 4. drivers
    if shap:
        top = sorted(shap.items(), key=lambda kv: -kv[1])[:15]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.barh([k for k, _ in top][::-1], [v for _, v in top][::-1], color=PALETTE[2])
        ax.set_title("What drives the forecasts: mean |SHAP| (LightGBM, primary horizon)", loc="left", fontsize=10)
        fig.tight_layout()
        out["drivers"] = fig_dir / "drivers_shap.png"
        fig.savefig(out["drivers"])
        plt.close(fig)
    # 5. pressure index
    if press is not None and not press.empty and press["pressure_index"].notna().any():
        pr = press.dropna(subset=["pressure_index"]).sort_values("pressure_index")
        fig, ax = plt.subplots(figsize=(7, max(3, 0.22 * len(pr))))
        cols = [PALETTE[1] if v > cfg["early_warning"]["pressure_z"] else "#9aa5b1" for v in pr["pressure_index"]]
        ax.barh(pr["iso3"], pr["pressure_index"], color=cols)
        ax.axvline(cfg["early_warning"]["pressure_z"], color=PALETTE[1], ls="--", lw=1)
        ax.set_title("Pressure index in origin countries (z-score; orange = above warning level)", loc="left", fontsize=10)
        fig.tight_layout()
        out["pressure"] = fig_dir / "pressure_index.png"
        fig.savefig(out["pressure"])
        plt.close(fig)
    return out


def _fmt(v, nd=3):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "–"
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    if isinstance(v, (float, np.floating)):
        return f"{v:.{nd}g}"
    return str(v)


def hypothesis_rows(tests: dict) -> list[list[str]]:
    rows = []
    for tid, r in tests.items():
        rows.append([tid, r.get("test", ""), _fmt(r.get("n")), _fmt(r.get("rel_change", r.get("elasticity"))),
                     _fmt(r.get("p")), _fmt(r.get("p_holm")), _fmt(r.get("reject"))])
    return rows


def extra_rows(extra: dict) -> dict[str, tuple[list, list]]:
    """Tables for the extra rigour section: MCS, robustness, PIT, seeds."""
    t = {}
    if extra.get("mcs"):
        t["Model Confidence Set (10%), primary horizon"] = (
            ["corridor", "models that cannot be beaten", "eliminated (in order)"],
            [[c, ", ".join(v["mcs"]), ", ".join(e["model"] for e in v["eliminated"])] for c, v in extra["mcs"].items()])
    if extra.get("robustness"):
        hs = [h for h in ("H1", "H2", "H3", "H4", "H5") if any(h in v["verdicts"] for v in extra["robustness"].values())]
        t["Robustness: is each hypothesis still supported?"] = (
            ["variant"] + hs, [[k] + [_fmt(v["verdicts"].get(h)) for h in hs] for k, v in extra["robustness"].items()])
    if extra.get("pit"):
        t["Calibration (PIT), primary horizon: ideal shares are 0.1 and 0.1"] = (
            ["model", "n", "share PIT < 0.1", "share PIT > 0.9", "chi2 (descriptive)"],
            [[r["model"], r["n"], _fmt(r["share_below_0.1"]), _fmt(r["share_above_0.9"]), _fmt(r["chi2_descriptive"])]
             for r in extra["pit"]])
    if extra.get("seed_stability"):
        t["Seed stability: pooled LightGBM WIS across extra seeds"] = (
            ["corridor", "mean WIS", "SD", "CV %"],
            [[r["corridor"], _fmt(r["mean"]), _fmt(r["std"]), _fmt(r["cv_pct"])] for r in extra["seed_stability"]])
    return t


def extra_html(extra: dict) -> str:
    out = []
    for title, (head, rows) in extra_rows(extra).items():
        h = "".join(f"<th>{html.escape(str(x))}</th>" for x in head)
        b = "".join("<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in r) + "</tr>" for r in rows)
        out.append(f"<h3>{html.escape(title)}</h3><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>")
    return "".join(out) or "<p>Not available in this run.</p>"


def guard_sections(ctx: dict) -> list[tuple[str, list, list, str]]:
    """Sections added by the guardrails: summaries, verification, audit, ranking ladder, H5, horizons, AI models."""
    out = []
    ver = ctx.get("verification") or {}
    if ver.get("checks"):
        out.append(("Triple verification (every run checks its own answers three ways)",
                    ["check", "layer", "what was checked", "result", "detail"],
                    [[c["id"], c["layer"], c["what"], "skipped" if c["passed"] is None else "pass" if c["passed"] else "FAIL",
                      c["detail"][:160]] for c in ver["checks"]], ""))
    lad = ctx.get("ladder")
    if lad is not None and len(lad):
        out.append(("Early-warning ranking ladder: which origin-destination pairs surge in the next 6 months?",
                    ["rung", "model", "decision months", "NDCG@25 (95% CI)", "average precision", "precision@10", "AI fallbacks"],
                    [[r["rung"], r["model"], r["decision_months"],
                      f"{_fmt(r['ndcg'])} ({_fmt(r['ndcg_ci95'][0])} to {_fmt(r['ndcg_ci95'][1])})", _fmt(r["ap"]),
                      _fmt(r["p_at_k"]), _fmt(r.get("fallbacks")) if r["rung"] == "C" else ""] for r in lad],
                    "Every rung ranks the same pairs with the same information. Rung C sees only computed facts, with every "
                    "name, code, route, year and month hidden. R is the mean of 20 seeded random orders."))
    h5 = [(k, v) for k, v in ctx.get("tests", {}).items() if k.startswith("H5")]
    if h5:
        out.append(("H5 in detail: does the blinded AI improve on gradient boosting?",
                    ["test", "decision months", "NDCG@25 AI", "NDCG@25 B", "gain (95% CI)", "AI fallbacks", "p (Holm)", "result"],
                    [[k, _fmt(v.get("n")), _fmt(v.get("mean_ndcg_model")), _fmt(v.get("mean_ndcg_benchmark")),
                      (f"{_fmt(v.get('ndcg_gain'))} ({_fmt((v.get('ci95_ndcg_gain') or [None, None])[0])} to "
                       f"{_fmt((v.get('ci95_ndcg_gain') or [None, None])[1])})") if v.get("ndcg_gain") is not None else "–",
                      _fmt(v.get("fallback_months")), _fmt(v.get("p_holm")),
                      v.get("note") or ("supported" if v.get("reject") else "not supported")] for k, v in h5], ""))
    fh = ctx.get("forecastable")
    if fh is not None and len(fh):
        out.append(("How far ahead is each route forecastable? (skill against the seasonal benchmark, 95% bootstrap CI)",
                    ["route", "months ahead", "skill", "95% CI", "forecastable horizon"],
                    [[r["corridor"], r["h"], _fmt(r["skill"]), f"{_fmt(r['skill_lo95'])} to {_fmt(r['skill_hi95'])}",
                      f"{r['forecastable_horizon']} months" if r["forecastable_horizon"] else "none proven"] for r in fh],
                    "The forecastable horizon is the longest horizon whose lower bound stays above 0 at that horizon and "
                    "every shorter one. Beyond it, numbers are outlooks, not forecasts."))
    llm = ctx.get("llm_status") or {}
    if llm:
        out.append(("Local AI models (Ollama, temperature 0, fixed seed)", ["model", "name", "available", "file digest (SHA-256)", "note"],
                    [[k, v.get("model"), _fmt(v.get("available")), str(v.get("digest") or "")[:30], str(v.get("reason") or "")[:80]]
                     for k, v in llm.items()], ""))
    ac = ctx.get("audit_counts") or {}
    out.append(("Audit trail (every fallback, failure and guard result; full list in logs/audit.jsonl)",
                ["kind", "count"], [[k, v] for k, v in sorted(ac.items())] or [["none", 0]], ""))
    return out


def verification_banner(ctx: dict) -> tuple[str, str]:
    ver = ctx.get("verification") or {}
    if not ver:
        return "", ""
    if ver.get("passed"):
        return "ok", f"Verification passed: {ver['n_run']} checks run, {ver['n_skipped']} skipped, 0 failed."
    return "fail", f"VERIFICATION FAILED: {', '.join(ver.get('failed', []))}. Do not use these results until this is resolved."


def html_report(run_dir: Path, ctx: dict) -> Path:
    a = ctx["authors"]
    synth = ctx["synthetic"]
    esc = html.escape

    def table(head, rows):
        h = "".join(f"<th>{esc(str(x))}</th>" for x in head)
        b = "".join("<tr>" + "".join(f"<td>{esc(str(x))}</td>" for x in r) + "</tr>" for r in rows)
        return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"

    figs = "".join(f'<figure><img src="../figures/{p.name}" alt="{esc(k)}"></figure>' for k, p in ctx["figures"].items())
    verd = "".join(f"<li><b>{h}</b>: {'supported' if v['supported'] else 'not supported'}. {esc(v['statement'])}</li>"
                   for h, v in ctx["verdicts"].items())
    banner = ('<div class="banner">SYNTHETIC TEST DATA. Nothing in this report is a research result.</div>'
              if synth else "")
    vk, vt = verification_banner(ctx)
    if vt:
        banner += f'<div class="{"vok" if vk == "ok" else "vfail"}">{esc(vt)}</div>'
    summaries = "".join(f"<p><b>{esc(n['id'])}</b> <span class='meta'>({esc(n['source'])}, number check: "
                        f"{'passed' if n['check']['ok'] else 'FAILED'})</span><br>{esc(n['text'])}</p>"
                        for n in ctx.get("narratives", []))
    guards_html = "".join(f"<h3>{esc(t)}</h3>{table(h, r)}" + (f"<p class='meta'>{esc(note)}</p>" if note else "")
                          for t, h, r, note in guard_sections(ctx))
    css = ("body{font-family:system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#1d1d1f}"
           "table{border-collapse:collapse;font-size:13px;margin:8px 0 20px}td,th{border:1px solid #ddd;padding:4px 8px}"
           "th{background:#f3f4f6}img{max-width:100%}.banner{background:#fde68a;padding:10px;font-weight:700}"
           ".vok{background:#dcfce7;padding:8px;margin:6px 0}.vfail{background:#fecaca;padding:8px;margin:6px 0;font-weight:700}"
           ".meta{color:#555;font-size:13px}")
    body = f"""<!doctype html><html><head><meta charset="utf-8"><title>MEWS run {esc(ctx['run_id'])}</title>
<style>{css}</style></head><body>{banner}
<h1>MEWS run report</h1>
<p class="meta">{esc(a['name'])} · ORCID <a href="{esc(a['orcid'])}">{esc(a['orcid'].rsplit('/',1)[-1])}</a><br>
{'<br>'.join(esc(x) for x in a['affiliations'])}<br><i>{esc(a['note'])}</i></p>
{f"<p class='meta'><b>Use of AI tools.</b> {esc(a['ai_use'])}</p>" if a.get('ai_use') else ''}
<p class="meta">Run {esc(ctx['run_id'])} · stage {esc(ctx['stage'])} · data snapshot SHA-256 {esc(str(ctx.get('data_sha')))}<br>
code SHA-256 {esc(ctx['code_sha'])} · licence: code AGPL-3.0 (commercial licence: COMMERCIAL.md), report CC BY 4.0</p>
<h2>Plain-language summary</h2>{summaries or '<p>Not available.</p>'}
<h2>Hypotheses ({esc(ctx['stage'])})</h2><ul>{verd}</ul>
{table(['test','method','n','effect','p','p (Holm)','significant'], hypothesis_rows(ctx['tests']))}
<h2>Accuracy summary (primary horizon)</h2>
{table(list(ctx['summary_head']), ctx['summary_rows'])}
<h2>Figures</h2>{figs}
<h2>Early warnings (origin to destination)</h2>
{table(['pair','months ahead','median','80% range','label','flag'], ctx['ew_rows']) if ctx['ew_rows'] else '<p>No origin-destination data in this run.</p>'}
<h2>Extra rigour checks (secondary)</h2>
{extra_html(ctx.get('extra', {}))}
<h2>Guardrails, ranking ladder and verification</h2>
{guards_html}
<h2>Data quality</h2><pre>{esc(json.dumps(ctx['quality'].get('series', {}), indent=1)[:6000])}</pre>
<h2>Limits</h2><ul><li>Official counts are detections, not all crossings.</li>
<li>Deaths data record only known incidents and undercount.</li>
<li>Scenarios are model-based what-ifs with stated assumptions, not predictions.</li>
<li>Outputs are totals by route and country; the system holds no data on individuals.</li></ul>
</body></html>"""
    p = run_dir / "reports" / "report.html"
    p.write_text(body, encoding="utf-8")
    return p


def pdf_report(run_dir: Path, ctx: dict) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    a = ctx["authors"]
    ss = getSampleStyleSheet()
    p = run_dir / "reports" / "report.pdf"

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        txt = f"MEWS run {ctx['run_id']} · {a['name']} · CC BY 4.0"
        if ctx["synthetic"]:
            txt = "SYNTHETIC TEST DATA - NOT RESULTS · " + txt
        canvas.drawString(1.5 * cm, 1 * cm, txt)
        canvas.drawRightString(A4[0] - 1.5 * cm, 1 * cm, str(doc.page))
        canvas.restoreState()

    def tbl(head, rows, widths=None):
        t = Table([head] + rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 7), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7),
                               ("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke)]))
        return t

    el = []
    if ctx["synthetic"]:
        el.append(Paragraph("<font color='#b45309'><b>SYNTHETIC TEST DATA. Nothing in this report is a research result.</b></font>", ss["Normal"]))
    vk, vt = verification_banner(ctx)
    if vt:
        el.append(Paragraph(f"<font color='{'#15803d' if vk == 'ok' else '#b91c1c'}'><b>{_x(vt)}</b></font>", ss["Normal"]))
    el += [Paragraph("MEWS run report", ss["Title"]),
           Paragraph(f"<b>{a['name']}</b> · ORCID {a['orcid']}", ss["Normal"])]
    el += [Paragraph(x, ss["Normal"]) for x in a["affiliations"]]
    el += [Paragraph(f"<i>{a['note']}</i>", ss["Normal"])]
    if a.get("ai_use"):
        el.append(Paragraph(f"<font size=8><b>Use of AI tools.</b> {_x(a['ai_use'])}</font>", ss["Normal"]))
    el += [Spacer(1, 8),
           Paragraph(f"Run {ctx['run_id']} · stage {ctx['stage']}<br/>Data snapshot SHA-256: {ctx.get('data_sha')}<br/>"
                     f"Code SHA-256: {ctx['code_sha']}", ss["Code"]), Spacer(1, 8),
           Paragraph("Plain-language summary", ss["Heading2"])]
    for n in ctx.get("narratives", []):
        el.append(Paragraph(f"<b>{_x(n['id'])}</b> <font size=7>({_x(n['source'])}, number check "
                            f"{'passed' if n['check']['ok'] else 'FAILED'})</font>: {_x(n['text'])}", ss["Normal"]))
    el.append(Paragraph("Hypotheses", ss["Heading2"]))
    for h, v in ctx["verdicts"].items():
        el.append(Paragraph(f"<b>{h}</b> ({'supported' if v['supported'] else 'not supported'}): {v['statement']}", ss["Normal"]))
    el += [Spacer(1, 6), tbl(["test", "method", "n", "effect", "p", "p Holm", "sig."], hypothesis_rows(ctx["tests"])),
           Paragraph("Accuracy at the primary horizon", ss["Heading2"]),
           tbl(list(ctx["summary_head"]), ctx["summary_rows"][:40])]
    for title, (head, rows) in extra_rows(ctx.get("extra", {})).items():
        el += [Paragraph(title, ss["Heading3"]), tbl(head, [[str(x) for x in r] for r in rows])]
    el.append(PageBreak())
    el.append(Paragraph("Guardrails, ranking ladder and verification", ss["Heading2"]))
    cell = ss["Normal"].clone("cell", fontSize=6.5, leading=8)
    for title, head, rows, note in guard_sections(ctx):
        block = [Paragraph(_x(title), ss["Heading3"]),
                 tbl([Paragraph(f"<b>{_x(str(h))}</b>", cell) for h in head],
                     [[Paragraph(_x(str(x)), cell) for x in r] for r in rows], _auto_widths(head, rows, 18 * cm))]
        if note:
            block.append(Paragraph(f"<i>{_x(note)}</i>", cell))
        el.append(KeepTogether(block) if len(rows) <= 30 else block[0])
        if len(rows) > 30:
            el += block[1:]
    for k, f in ctx["figures"].items():
        el += [PageBreak() if k == "fan" else Spacer(1, 6), Image(str(f), width=17 * cm, height=17 * cm * _ratio(f))]
    if ctx["ew_rows"]:
        el += [PageBreak(), Paragraph("Early warnings and outlooks (origin to destination)", ss["Heading2"]),
               tbl(["pair", "months", "median", "80% range", "label", "flag"], ctx["ew_rows"][:60])]
    if ctx.get("briefs"):
        for b in ctx["briefs"]:
            el += [PageBreak(), Paragraph(f"Country brief: {b['iso3']}", ss["Heading2"]),
                   Paragraph(f"Pressure index: {_fmt(b['pressure_index'], 2)} (z-score, higher = more pressure to leave)", ss["Normal"]),
                   Paragraph("Rising pressures: " + (", ".join(b["rising"]) or "none above threshold"), ss["Normal"]),
                   Spacer(1, 6), Paragraph("Options for governments, ranked by strength of evidence", ss["Heading3"])]
            rows = [[o["option"], o["evidence"], o["driver_label"]] for o in b["options"]] or [["No driver above threshold", "", ""]]
            el.append(tbl(["option", "evidence", "linked pressure"], rows, [10 * cm, 2.2 * cm, 4.8 * cm]))
            el.append(Paragraph("<i>Options are inputs for policy makers, not automated decisions. Evidence ratings "
                                "marked to_review need author review.</i>", ss["Normal"]))
    SimpleDocTemplate(str(p), pagesize=A4, title=f"MEWS run {ctx['run_id']}", author=a["name"],
                      leftMargin=1.5 * cm, rightMargin=1.5 * cm).build(el, onFirstPage=on_page, onLaterPages=on_page)
    return p


def _auto_widths(head, rows, total: float) -> list[float]:
    """Column widths in proportion to the longest text in each column (bounded), filling `total`."""
    w = []
    for j, h in enumerate(head):
        longest = max([len(str(h))] + [len(str(r[j])) for r in rows if j < len(r)])
        w.append(min(max(longest, 9), 48))
    return [total * x / sum(w) for x in w]


def _x(t: str) -> str:
    """Escape text for ReportLab paragraphs."""
    return html.escape(str(t), quote=False)


def _ratio(path: Path) -> float:
    from PIL import Image as PImage
    with PImage.open(path) as im:
        return im.height / im.width


def briefs(press: pd.DataFrame, policy_options: dict, out_dir: Path, authors: dict) -> list[dict]:
    from .recommend import options_for
    out_dir.mkdir(parents=True, exist_ok=True)
    res = []
    for _, r in press.sort_values("pressure_index", ascending=False).iterrows():
        opts = options_for(r, policy_options)
        rising = [o for o in ("conflict", "inflation", "unemployment", "gdp_pc_growth", "political_stability",
                              "rule_of_law", "food") if np.isfinite(r.get(o, np.nan)) and r.get(o) > 1.0]
        b = {"iso3": r["iso3"], "pressure_index": r["pressure_index"], "rising": rising, "options": opts}
        lines = [f"# Country brief: {r['iso3']}", "", f"{authors['name']} · {authors['orcid']}", "",
                 *([f"*Use of AI tools: {authors['ai_use']}*", ""] if authors.get("ai_use") else []),
                 f"Pressure index: {_fmt(r['pressure_index'], 2)}", "", "Rising pressures: " + (", ".join(rising) or "none"), "",
                 "| Option | Evidence | Linked pressure | References |", "| --- | --- | --- | --- |"]
        lines += [f"| {o['option']} | {o['evidence']} | {o['driver_label']} | {'; '.join(o['refs'])} |" for o in opts]
        (out_dir / f"brief_{r['iso3']}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        res.append(b)
    return res
