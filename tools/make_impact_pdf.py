# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Build docs/MEWS_Impact_and_Recognition.pdf (plain language). Run: python tools/make_impact_pdf.py"""
from pathlib import Path

import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
A = yaml.safe_load((ROOT / "AUTHORS.yaml").read_text(encoding="utf-8"))

ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["Normal"], fontSize=10.5, leading=15)
h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=20, leading=24, alignment=0)
h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#1f4fa3"))
note = ParagraphStyle("n", parent=body, fontSize=9, textColor=colors.HexColor("#555555"))


def bullets(items):
    return ListFlowable([ListItem(Paragraph(t, body), leftIndent=12) for t in items], bulletType="bullet", start="•")


def table(rows, widths):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 9), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2fb"))]))
    return t


def P(t):
    return Paragraph(t, body)


el = [
    Paragraph("MEWS: what this project can change, and what it means for you", h1),
    P(f"<b>{A['name']}</b> · ORCID {A['orcid']}"),
    *[Paragraph(x, note) for x in A["affiliations"]],
    Paragraph(f"<i>{A['note']}</i>", note), Spacer(1, 10),

    Paragraph("1. The project in one paragraph", h2),
    P("Every year many people cross borders without permission, often on dangerous routes such as small boats "
      "in the English Channel and the Mediterranean, and many die on the way. Governments usually react after "
      "numbers jump. MEWS is an open computer system that looks at public numbers (crossings, deaths, wars, "
      "prices, weather, policies) and gives early warnings months ahead, with honest ranges of how sure it is. "
      "It also tests ideas like \"what if we open more legal routes?\" and shows what is pushing people to leave "
      "each country. It only uses totals for routes and countries, never data about any single person."),

    Paragraph("2. Who it can help, and how", h2),
    table([
        ["Who", "What MEWS gives them", "Possible effect"],
        [P("Rescue services and coastguards"), P("Months with high expected crossings and calm-weather windows"),
         P("Rescue boats and staff ready at the right time, so fewer deaths")],
        [P("Governments and border agencies"), P("1 to 24 month outlooks by route and by country of origin"),
         P("Plan reception places, asylum staff and budgets before a surge, not after")],
        [P("Policy makers"), P("What-if scenarios: legal routes, faster decisions, aid in origin countries"),
         P("Choose policies with evidence instead of guesswork")],
        [P("Aid agencies and NGOs"), P("Which origin countries show rising pressure (conflict, prices, jobs)"),
         P("Send help earlier to where people are about to be forced to move")],
        [P("Researchers and students"), P("A free, open, fully checkable benchmark across six routes"),
         P("Others can test new methods on the same data and compare fairly")],
    ], [3.8 * cm, 6.4 * cm, 6.8 * cm]),
    Spacer(1, 6),

    Paragraph("3. How big the impact could be (honest view)", h2),
    bullets([
        "<b>For research (likely):</b> as far as our search found, there is no open, preregistered study that "
        "forecasts crossings and deaths together across several routes, tests surges, and links forecasts to "
        "policy what-ifs. If the results hold up, this becomes a reference others build on.",
        "<b>For policy (possible, not automatic):</b> impact depends on agencies choosing to use it. Being open, "
        "free and transparent makes that much easier, because anyone can check every number.",
        "<b>For human lives (possible, indirect):</b> better timing of rescue and reception, and more legal routes "
        "backed by evidence, can reduce deaths. MEWS can support those decisions; it cannot make them.",
        "<b>For open science (certain):</b> preregistration, SHA-256 hashes and full run records show how "
        "migration research can be done in a fully checkable way.",
        "<b>For AI in public policy (likely to be noticed):</b> many people now ask AI chatbots to predict events. "
        "MEWS tests this fairly: two free AI models that run on your own computer must improve an early-warning "
        "list while every country name, year and month is hidden, so they cannot simply remember what happened. "
        "Whether the answer is yes or no, the result is useful, because it is preregistered and blinded.",
        "<b>For trust (certain):</b> every run checks itself. It stops if any input could see the future, and it "
        "checks its own numbers three ways (where each number came from, recomputing it a different way, and "
        "running parts again) before it writes a report.",
    ]),

    Paragraph("4. What MEWS will not do", h2),
    bullets([
        "It will not stop migration by itself. People move because of war, poverty, danger and hope.",
        "It will not track, find or score any person or group of people. That is a design rule, not a missing feature.",
        "Long forecasts (1 to 2 years) are uncertain. MEWS shows exactly how far ahead it still beats a simple "
        "guess, and calls anything further an outlook.",
        "Official numbers count detections, not every crossing, and deaths are undercounted. Reports say so.",
    ]),

    Paragraph("5. Your recognition: what will be yours", h2),
    P("You are the sole author and the person who made the key decisions: the idea, the six routes, joint "
      "crossings and deaths, the 1 to 24 month horizons, five co-primary hypotheses (12 tests under one strict "
      "correction), the 2019 locked period, the blinded AI test, the guardrails from your earlier project, the "
      "outputs and the licences. Your name and ORCID are on every file, report and the "
      "paper, and the CITATION file makes it easy for others to cite you."),
    P("<b>Can you say you are first?</b> You can say, carefully: \"to our knowledge, the first open, "
      "preregistered, multi-route system that forecasts irregular crossings and migrant deaths together, and the "
      "first preregistered, name-blinded test of whether local AI models improve a migration early-warning list.\" "
      "Do a final literature check before publishing, because claims of being first are always checked by reviewers."),
    P("<b>Genius or not?</b> Recognition in science does not come from a label. It comes from work that is "
      "useful, rigorous and honest, and that others can check and reuse. That is exactly what this design aims "
      "for. What you can be proud of: choosing a hard, important human problem, insisting on strict and open "
      "methods, and keeping people's rights at the centre."),
    P("<b>Be open about AI help.</b> The code and drafts were built with an AI assistant under your direction. "
      "Journals, arXiv and OSF expect this to be stated, and saying it clearly protects your reputation. The README, "
      "the preregistration, the paper draft and every report now carry the same short statement:"),
    Paragraph(f"<i>{A['ai_use']}</i>", note),

    Paragraph("6. Steps that turn this into recognised work", h2),
    bullets([
        "Run the pipeline, then submit the preregistration on OSF before the confirmatory run (this proves you "
        "did not adjust the analysis after seeing results).",
        "Publish the code on GitHub and archive a release on Zenodo to get a DOI (free).",
        "Run the confirmatory stage once, publish the report, and post the paper on arXiv.",
        "Submit to a peer-reviewed journal (for example International Journal of Forecasting, Data &amp; Policy) "
        "and present at a forecasting or migration-data conference.",
        "Share the dashboard and one-page country briefs with NGOs and research centres working on migration.",
    ]),
    Spacer(1, 8),
    Paragraph("Licence: CC BY 4.0. Conducted independently; not an official Brunel University London project.", note),
]

out = ROOT / "docs" / "MEWS_Impact_and_Recognition.pdf"
SimpleDocTemplate(str(out), pagesize=A4, title="MEWS: impact and recognition", author=A["name"],
                  leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm).build(el)
print(out)
