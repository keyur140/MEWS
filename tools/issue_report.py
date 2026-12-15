# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Plain-language report of one sealed issue: what its forecasts say (Markdown, and a colour PDF with --pdf).

    python tools/issue_report.py live/practice/2026-12 [--run RUN_DIR] [--pdf]

Writes live/reports/<tag>.md (and .pdf), where <tag> is practice-YYYY-MM or live-YYYY-MM. Every number is read from
the sealed files (forecasts.csv, forecasts_country_pairs.csv, early_warning.csv, issue_manifest.json); with --run,
the chart also shows the last three years of real numbers from that run's panel, for context. The report is not part
of the seal and can be remade at any time; the sealed folder is never changed. Outside the code fingerprint.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
REPO = "https://github.com/keyur140/MEWS"
DOI = "10.17605/OSF.IO/24W5N"
PAGE = "https://keyur140.github.io/MEWS/"  # the live page: this issue, every earlier one and the track record
ROUTES = {"UK_CHANNEL": "UK Channel (small boats)", "CENTRAL_MED": "Central Mediterranean",
          "EASTERN_MED": "Eastern Mediterranean", "WESTERN_MED": "Western Mediterranean",
          "WESTERN_BALKANS": "Western Balkans", "US_SOUTHWEST": "US southwest border"}
ORIGINS = {"AFG": "Afghanistan", "BGD": "Bangladesh", "COL": "Colombia", "EGY": "Egypt", "ERI": "Eritrea", "IND": "India",
           "IRN": "Iran", "IRQ": "Iraq", "MAR": "Morocco", "NGA": "Nigeria", "PAK": "Pakistan", "SDN": "Sudan", "SYR": "Syria",
           "TUN": "Tunisia", "TUR": "Türkiye", "VEN": "Venezuela"}
DESTS = {"AT": "Austria", "BE": "Belgium", "DE": "Germany", "EL": "Greece", "ES": "Spain", "FR": "France", "IT": "Italy",
         "NL": "Netherlands", "SE": "Sweden"}
HS = [1, 3, 6, 12, 24]


def n0(x: float) -> str:
    return f"{x:,.0f}"


def tag_of(folder: Path) -> tuple[str, bool]:
    practice = folder.parent.name == "practice"
    return f"{'practice' if practice else 'live'}-{folder.name}", practice


def load(folder: Path) -> dict:
    man = json.loads((folder / "issue_manifest.json").read_text(encoding="utf-8"))
    root = (folder / "ISSUE_ROOT.txt").read_text(encoding="utf-8").split("SHA-256 of SHA256SUMS:")[-1].strip()
    fc = pd.read_csv(folder / "forecasts.csv", parse_dates=["origin", "target_month"])
    od = pd.read_csv(folder / "forecasts_country_pairs.csv", parse_dates=["target_month"]) if (folder / "forecasts_country_pairs.csv").exists() else pd.DataFrame()
    ew = pd.read_csv(folder / "early_warning.csv", parse_dates=["target_month"]) if (folder / "early_warning.csv").exists() else pd.DataFrame()
    rec = folder.parent / f"{folder.name}_osf_registration.json"
    osf = json.loads(rec.read_text()) if rec.exists() else {}
    return {"man": man, "root": root, "fc": fc, "od": od, "ew": ew, "osf": osf}


def pair_name(o: str, d: str) -> str:
    return f"{ORIGINS.get(o, o)} to {DESTS.get(d, d)}"


def comparison(folder: Path, fc: pd.DataFrame) -> list[str]:
    """Last issue against this one, and what happened to earlier forecasts (from the sealed files and the checked scores)."""
    live = folder.parent.parent
    earlier = sorted((d for k in ("issues", "practice") for d in ((live / k).iterdir() if (live / k).exists() else [])
                      if d.is_dir() and (d / "SHA256SUMS").exists() and d.name < folder.name), key=lambda d: d.name)
    L = ["", "## Last time and now", ""]
    if not earlier:
        return L + ["This is the first sealed issue, so there is no earlier issue to compare with yet. From the next issue "
                    "this part shows the last forecast next to the new one, and each earlier forecast next to the real number."]
    prev = earlier[-1]
    pf = pd.read_csv(prev / "forecasts.csv", parse_dates=["origin", "target_month"])
    a, b = pf[pf["h"] == 3].set_index("corridor"), fc[fc["h"] == 3].set_index("corridor")
    pname = f"{prev.name}{' (practice)' if prev.parent.name == 'practice' else ''}"
    L += [f"**Last forecast against the new one, 3 months ahead.** Each issue looks 3 months ahead from its own newest data, "
          "so the two forecasts are for different months; the change shows where the outlook moved.", "",
          f"| Route | Last issue ({pname}) | Its 8-in-10 range | This issue ({folder.name}) | Its 8-in-10 range | Change |", "|---|---|---|---|---|---|"]
    for c in [c for c in ROUTES if c in b.index]:
        y = b.loc[c]
        if c in a.index:
            x = a.loc[c]
            ch = (y["q0.5"] - x["q0.5"]) / x["q0.5"] if x["q0.5"] else float("nan")
            word = "" if ch != ch else ("higher" if ch > 0.2 else "lower" if ch < -0.2 else "about the same")
            L.append(f"| {ROUTES[c]} | **{n0(x['q0.5'])}** for {x['target_month']:%b %Y} | {n0(x['q0.1'])} to {n0(x['q0.9'])} | "
                     f"**{n0(y['q0.5'])}** for {y['target_month']:%b %Y} | {n0(y['q0.1'])} to {n0(y['q0.9'])} | "
                     f"{'' if ch != ch else f'{word} ({ch:+.0%})'} |")
        else:
            L.append(f"| {ROUTES[c]} | no forecast | | **{n0(y['q0.5'])}** for {y['target_month']:%b %Y} | {n0(y['q0.1'])} to {n0(y['q0.9'])} | |")
    twice = []
    for _, y in fc.sort_values(["corridor", "h"]).iterrows():
        for d in reversed(earlier):
            ef = pd.read_csv(d / "forecasts.csv", parse_dates=["origin", "target_month"])
            m = ef[(ef["corridor"] == y["corridor"]) & (ef["target_month"] == y["target_month"])]
            if len(m):
                twice.append((y, m.iloc[0], d))
                break
    if twice:
        L += ["", "**Same month, forecast twice.** Months that an earlier issue and this issue both forecast.", "",
              "| Route | For month | Earlier forecast | From issue | New forecast | Change |", "|---|---|---|---|---|---|"]
        for y, x, d in twice:
            ch = (y["q0.5"] - x["q0.5"]) / x["q0.5"] if x["q0.5"] else float("nan")
            L.append(f"| {ROUTES.get(y['corridor'], y['corridor'])} | {y['target_month']:%b %Y} | **{n0(x['q0.5'])}** "
                     f"({n0(x['q0.1'])} to {n0(x['q0.9'])}), {int(x['h'])} mo ahead | {d.name} | **{n0(y['q0.5'])}** "
                     f"({n0(y['q0.1'])} to {n0(y['q0.9'])}), {int(y['h'])} mo ahead | {'' if ch != ch else f'{ch:+.0%}'} |")
    sc = [pd.read_csv(f, parse_dates=["target_month"]) for d in earlier
          for f in [live / "scores" / f"scores_{d.parent.name}_{d.name}.csv"] if f.exists()]
    sc = pd.concat(sc, ignore_index=True) if sc else pd.DataFrame()
    L += ["", "**What happened to earlier forecasts.**", ""]
    if sc.empty:
        return L + ["No earlier forecast is old enough to be checked yet (a forecast for a month is checked with official data "
                    "fetched three months after that month)."]
    sc = sc.sort_values(["target_month", "corridor", "h"], ascending=[False, True, True])
    L += [f"{int(sc['inside80'].sum())} of {len(sc)} checked forecasts fell inside their 8-in-10 range (aim: 8 in 10). Newest "
          f"months first{'; the 40 newest are shown' if len(sc) > 40 else ''}. Misses are shown as clearly as hits.", "",
          "| Route | Month | From issue | Ahead | Forecast | 8-in-10 range | Real number | Forecast off by | Simple guess off by | Result |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in sc.head(40).iterrows():
        res = "inside the range" if r["inside80"] else ("**higher than the range**" if r["y"] > r["q0.9"] else "**lower than the range**")
        be = r["abs_err_benchmark"]
        L.append(f"| {ROUTES.get(r['corridor'], r['corridor'])} | {r['target_month']:%b %Y} | {r['issue']}{' (practice)' if r['practice'] else ''} | "
                 f"{int(r['h'])} mo | {n0(r['q0.5'])} | {n0(r['q0.1'])} to {n0(r['q0.9'])} | **{n0(r['y'])}** | {n0(r['abs_err'])} | "
                 f"{'n/a' if be != be else n0(be)} | {res} |")
    return L


def markdown(folder: Path, d: dict) -> str:
    tag, practice = tag_of(folder)
    man, fc, ew, od = d["man"], d["fc"], d["ew"], d["od"]
    sealed = pd.Timestamp(man["sealed_utc"]).strftime("%Y-%m-%d %H:%M UTC")
    osf_url = d["osf"].get("url")
    L = [f"# MEWS issue {folder.name}: what the sealed forecasts say", "",
         "**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · KP26 Research Lab, London, UK  ",
         f"**Issue:** {folder.name}, {'PRACTICE issue (never counted)' if practice else 'counted live issue'} · newest data month "
         f"{man['newest_data_month']} · sealed {sealed}  ",
         f"**Preregistration:** https://doi.org/{DOI}" + (f" · **This issue on OSF:** {osf_url}" if osf_url else ""), "",
         f"*Made by `tools/issue_report.py` from the sealed files. Every number below comes from this issue's files; nothing is typed by hand.*", "",
         "> **In easy words:** once a month MEWS seals forecasts of irregular border crossings on six routes before the real "
         "numbers exist, so nobody can change them later. This report says what the sealed forecasts expect. It is **not** a "
         "result yet: each forecast is checked against the official number only once that number is settled (from the first "
         "day of the third month after the target month).", ""]
    if practice:
        L += ["> **Practice note:** this is the rehearsal issue. It is never counted. It shows that the monthly routine works "
              "from start to end; counted issues start in January 2027, the month after the registered test.", ""]
    L += ["## Highlights", ""]
    h3 = fc[fc["h"] == 3].set_index("corridor")
    for c in [c for c in ROUTES if c in h3.index]:
        r = h3.loc[c]
        L.append(f"- **{ROUTES[c]}**, {r['target_month']:%B %Y} (3 months after its newest data month, {r['origin']:%b %Y}): about "
                 f"**{n0(r['q0.5'])}** people, 8-in-10 range {n0(r['q0.1'])} to {n0(r['q0.9'])}.")
    if len(ew):
        fl = ew[ew["flag"].astype(str).str.lower() == "true"]
        L.append(f"- Early-warning list: **{fl['corridor'].nunique()}** of {ew['corridor'].nunique()} origin-to-destination pairs "
                 "flagged as a possible surge (above that pair's own surge line) in the next 6 to 24 months.")
    L += comparison(folder, fc)
    lo = man.get("months_left_out") or []
    if lo:
        L += ["", "## Months left out because they were not complete yet", "",
              "The rule of complete months (chosen by the author before the first counted issue): a route's newest month is "
              "left out while it is still in progress, or while it shows 0 after 12 months above 0 (not reported yet). That "
              "route's forecasts then start from its newest complete month.", "",
              "| Route | Month | Number as published | Why it was left out |", "|---|---|---|---|"]
        for x in lo:
            v = x.get("value_as_published")
            L.append(f"| {ROUTES.get(x['route'], x['route'])} | {pd.Timestamp(x['month'] + '-01'):%B %Y} | "
                     f"{'' if v is None else n0(v)} | {x['reason']} |")
    L += ["", "## Seal", "", "| Item | Value |", "|---|---|",
          f"| SHA-256 of SHA256SUMS (the seal) | `{d['root']}` |",
          f"| Code fingerprint (the registered code) | `{man['code_sha256']}` |",
          f"| Data snapshot fingerprint | `{man.get('data_snapshot_sha256')}` |",
          f"| Run | `{man['run_id']}` |",
          f"| GitHub release | [{tag}]({REPO}/releases/tag/{tag}) |",
          f"| OSF registration | {osf_url or 'listed here once registered'} |",
          f"| Live page (this issue, every earlier issue and the track record) | {PAGE} |", "",
          "Check it yourself: download the release zip, unzip it and run `sha256sum -c SHA256SUMS` inside the folder, or run "
          "`python tools/live_issue.py verify` in the repository.", "",
          "## Route forecasts", "",
          "Middle number and ranges of the main model (people per month). \"Checked from\" is the first day the forecast may be "
          "checked under the registered vintage rule.", "",
          "| Route | Months ahead | Target month | Middle | 8-in-10 range | 95-in-100 range | Checked from |", "|---|---|---|---|---|---|---|"]
    for c in [c for c in ROUTES if c in set(fc["corridor"])]:
        for _, r in fc[fc["corridor"] == c].sort_values("h").iterrows():
            chk = (r["target_month"] + pd.DateOffset(months=3)).strftime("%Y-%m-%d")
            L.append(f"| {ROUTES[c]} | {int(r['h'])} | {r['target_month']:%b %Y} | {n0(r['q0.5'])} | {n0(r['q0.1'])} to {n0(r['q0.9'])} | "
                     f"{n0(r['q0.025'])} to {n0(r['q0.975'])} | {chk} |")
    if len(ew):
        L += ["", "## Early-warning list (origin to destination, asylum applications)", "",
              "Pairs whose forecast is above their own surge line (their 90th percentile so far). A flag means \"get ready\", "
              "not \"it will happen\". Pairs marked *outlook* have no proven skill in the registered test.", "",
              "| Pair | Months ahead | Target month | Middle | 8-in-10 range | Surge line | Kind |", "|---|---|---|---|---|---|---|"]
        fl = ew[ew["flag"].astype(str).str.lower() == "true"].sort_values(["h", "corridor"])
        for _, r in fl.iterrows():
            L.append(f"| {pair_name(r['origin_iso3'], r['destination'])} | {int(r['h'])} | {r['target_month']:%b %Y} | {n0(r['q0.5'])} | "
                     f"{n0(r['q0.1'])} to {n0(r['q0.9'])} | {n0(r['surge_threshold'])} | {'forecast' if r['label'] == 'forecast' else 'outlook'} |")
        if fl.empty:
            L.append("| none flagged | | | | | | |")
    if len(od):
        L += ["", f"All {od['corridor'].nunique()} country pairs, 6, 12 and 24 months ahead, are in `forecasts_country_pairs.csv` of the sealed issue."]
    L += ["", "## Safety", "",
          "Monthly totals per route or country pair only; never individuals and never places where people are. Humanitarian "
          f"early warning only ({REPO}/blob/main/RESPONSIBLE_USE.md).", "",
          "*Use of AI tools: the research questions, hypotheses and design choices are the author's. The code and documents were "
          "written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author.*", ""]
    return "\n".join(L)


def pdf(folder: Path, d: dict, md_text: str, out: Path, run: Path | None) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    import exploratory_report as er
    tag, practice = tag_of(folder)
    man, fc = d["man"], d["fc"]
    hist = None
    if run is not None and (run / "tables" / "panel.csv").exists():
        hist = pd.read_csv(run / "tables" / "panel.csv", parse_dates=["month"])[["month", "corridor", "crossings"]]
    import tempfile
    figs = Path(tempfile.mkdtemp(prefix="mews_issue_report_"))
    routes = [c for c in ROUTES if c in set(fc["corridor"])]
    fig, axes = plt.subplots(3, 2, figsize=(7.4, 6.4), dpi=150)
    for ax, c in zip(axes.ravel(), routes):
        g = fc[fc["corridor"] == c].sort_values("target_month")
        col = er.ROUTE_COLORS.get(c, "#2a78d6")
        if hist is not None:
            hh = hist[(hist["corridor"] == c) & hist["crossings"].notna()]
            hh = hh[hh["month"] > g["origin"].max() - pd.DateOffset(months=36)]
            ax.plot(hh["month"], hh["crossings"], color="#d94801", lw=1.3, marker="o", ms=1.6, label="real numbers")
        ax.fill_between(g["target_month"], g["q0.1"], g["q0.9"], color=col, alpha=0.3, lw=0, label="8-in-10 range")
        ax.plot(g["target_month"], g["q0.5"], color=col, lw=1.8, marker="o", ms=3, label="sealed middle forecast")
        ax.set_title(ROUTES[c], fontsize=8.5, loc="left")
        ax.tick_params(labelsize=6.5)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e5e9ee", lw=0.6)
    for ax in axes.ravel()[len(routes):]:
        ax.axis("off")
    h, lab = axes.ravel()[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, fontsize=7, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fan = figs / "route_fans.png"
    fig.savefig(fan)
    plt.close(fig)

    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.4, leading=13, spaceAfter=5)
    small = ParagraphStyle("s", parent=body, fontSize=7.8, leading=10, textColor=colors.HexColor("#444444"))
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceAfter=6, textColor=colors.HexColor("#0b2545"))
    title = ParagraphStyle("t", parent=h1, fontSize=19, leading=24, alignment=TA_CENTER, textColor=colors.white)
    sub = ParagraphStyle("sub", parent=body, alignment=TA_CENTER, textColor=colors.white)
    easy = ParagraphStyle("e", parent=body, backColor=colors.HexColor("#eef4fb"), borderColor=colors.HexColor("#2a78d6"),
                          borderWidth=0.8, borderPadding=7, spaceBefore=12, spaceAfter=14)
    warn = ParagraphStyle("w", parent=easy, backColor=colors.HexColor("#fff4e5"), borderColor=colors.HexColor("#eda100"))
    tc = ParagraphStyle("tc", parent=body, fontSize=7.4, leading=9.2, spaceAfter=0)

    def table(rows, widths):
        t = Table([[Paragraph(str(x), tc) for x in r] for r in rows], colWidths=[w * cm for w in widths], repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c5ccd3")),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d6e6f7")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f9fc")]),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        return t

    S: list = []
    head = Table([[[Paragraph(f"MEWS issue {folder.name}", title),
                    Paragraph("What the sealed forecasts say" + (" &middot; PRACTICE, never counted" if practice else ""), sub)]]],
                 colWidths=[17 * cm], rowHeights=[2.6 * cm])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0b2545")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    S += [head, Spacer(1, 0.3 * cm)]
    S.append(Paragraph(f"<b>KEYUR SHAILESHKUMAR PATEL</b> · ORCID 0009-0008-5261-043X · KP26 Research Lab, London, UK<br/>"
                       f"Newest data month {man['newest_data_month']} · sealed {pd.Timestamp(man['sealed_utc']):%Y-%m-%d %H:%M UTC} · "
                       f"preregistration https://doi.org/{DOI}" + (f" · this issue on OSF {d['osf']['url']}" if d["osf"].get("url") else ""), small))
    S.append(Paragraph("<b>In easy words.</b> Once a month MEWS seals forecasts of irregular border crossings on six routes before "
                       "the real numbers exist, so nobody can change them later. These are the sealed forecasts. They are not results "
                       "yet: each one is checked against the official number only once that number is settled.", easy))
    if practice:
        S.append(Paragraph("<b>Practice issue.</b> This rehearses the monthly routine from start to end and is never counted. "
                           "Counted issues start in January 2027, the month after the registered test.", warn))
    lo = man.get("months_left_out") or []
    if lo:
        items = "; ".join(f"{ROUTES.get(x['route'], x['route'])} {pd.Timestamp(x['month'] + '-01'):%B %Y} "
                          f"({'still in progress in the daily file' if 'daily file' in x['reason'] else 'shown as 0, not reported yet'})"
                          for x in lo)
        S.append(Paragraph(f"<b>Months left out because they were not complete yet:</b> {items}. Those routes' forecasts start "
                           "from their newest complete month (the rule of complete months, chosen by the author before the first "
                           "counted issue).", warn))
    S.append(Image(str(fan), width=16 * cm, height=16 * cm * 6.4 / 7.4))
    S.append(Paragraph("Dark line: the sealed middle forecast; shaded: its 8-in-10 range (the 95-in-100 range is in the table)"
                       + ("; orange: the real numbers of the last three years (context only, from the run's panel)." if hist is not None else "."), small))
    S.append(PageBreak())
    S.append(Paragraph("Route forecasts (people per month)", h1))
    rows = [["Route", "Ahead", "Target", "Middle", "8-in-10 range", "95-in-100 range", "Checked from"]]
    for c in routes:
        for _, r in fc[fc["corridor"] == c].sort_values("h").iterrows():
            rows.append([ROUTES[c], int(r["h"]), f"{r['target_month']:%b %Y}", n0(r["q0.5"]), f"{n0(r['q0.1'])} to {n0(r['q0.9'])}",
                         f"{n0(r['q0.025'])} to {n0(r['q0.975'])}", (r["target_month"] + pd.DateOffset(months=3)).strftime("%Y-%m-%d")])
    S.append(table(rows, [4.0, 1.2, 1.8, 1.7, 3.0, 3.1, 2.2]))
    ew = d["ew"]
    if len(ew):
        fl = ew[ew["flag"].astype(str).str.lower() == "true"].sort_values(["h", "corridor"])
        S.append(Spacer(1, 0.3 * cm))
        S.append(Paragraph("Early-warning list", h1))
        S.append(Paragraph("Origin-to-destination pairs (asylum applications) whose forecast is above their own surge line. A flag "
                           "means 'get ready', not 'it will happen'. <i>Outlook</i> pairs have no proven skill in the registered test.", body))
        rows = [["Pair", "Ahead", "Target", "Middle", "8-in-10 range", "Surge line", "Kind"]]
        for _, r in fl.iterrows():
            rows.append([pair_name(r["origin_iso3"], r["destination"]), int(r["h"]), f"{r['target_month']:%b %Y}", n0(r["q0.5"]),
                         f"{n0(r['q0.1'])} to {n0(r['q0.9'])}", n0(r["surge_threshold"]), "forecast" if r["label"] == "forecast" else "outlook"])
        if len(rows) == 1:
            rows.append(["none flagged", "", "", "", "", "", ""])
        S.append(table(rows, [4.6, 1.2, 1.8, 1.6, 3.0, 2.0, 2.8]))
    S.append(Spacer(1, 0.3 * cm))
    S.append(KeepTogether([Paragraph("Seal", h1),
                           table([["Item", "Value"], ["SHA-256 of SHA256SUMS (the seal)", d["root"]], ["Code fingerprint (registered)", man["code_sha256"]],
                                  ["Data snapshot fingerprint", man.get("data_snapshot_sha256") or ""], ["Run", man["run_id"]],
                                  ["GitHub release", f"{REPO}/releases/tag/{tag}"], ["OSF registration", d["osf"].get("url") or "listed once registered"]],
                                 [5.0, 12.0])]))
    S.append(Paragraph("Monthly totals only; never individuals and never places where people are. Humanitarian early warning only. "
                       "Use of AI tools: the research questions, hypotheses and design choices are the author's; the code and documents "
                       "were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author.", small))

    def foot(cnv, doc):
        cnv.saveState()
        cnv.setFont("Helvetica", 6.8)
        cnv.setFillColor(colors.HexColor("#777777"))
        cnv.drawCentredString(A4[0] / 2, 1.0 * cm, f"MEWS {tag} · KEYUR SHAILESHKUMAR PATEL · KP26 Research Lab · page {doc.page}")
        cnv.restoreState()
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                      title=f"MEWS {tag}", author="KEYUR SHAILESHKUMAR PATEL").build(S, onFirstPage=foot, onLaterPages=foot)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--run", type=Path, help="the run that made the issue (for the real numbers shown as context)")
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / "live" / "reports")
    a = ap.parse_args()
    folder = a.folder.resolve()
    d = load(folder)
    tag, _ = tag_of(folder)
    a.out.mkdir(parents=True, exist_ok=True)
    md = markdown(folder, d)
    (a.out / f"{tag}.md").write_text(md, encoding="utf-8")
    print(a.out / f"{tag}.md")
    if a.pdf:
        print(pdf(folder, d, md, a.out / f"{tag}.pdf", a.run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
