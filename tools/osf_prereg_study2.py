# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Build the OSF registration draft for MEWS study 2 from global/prereg/preregistration_study2.md.

    python tools/osf_prereg_study2.py preview                               # print the template answers as JSON
    OSF_TOKEN=... python tools/osf_prereg_study2.py draft FILE [FILE ...]   # no-project draft, upload files, verify SHA-256

Same template and method as tools/osf_prereg.py (study 1, https://osf.io/24w5n). Every answer is copied from the plan;
nothing is invented. The script never submits: a registration cannot be undone, so the author reviews the draft and
decides. The token is read from the environment only. Outside both code fingerprints (the plan's own hash is quoted in
the answers, and the plan quotes the study-2 code fingerprint).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from osf_prereg import API, CC_BY, FILES, SCHEMA, SUBJECTS, _call  # noqa: E402

PLAN_PATH = Path("global/prereg/preregistration_study2.md")
TITLE = "One open, prospective early-warning model for irregular migration routes on three continents (MEWS, study 2)"
TAGS = ["migration", "irregular migration", "forecasting", "early warning", "prospective", "preregistration",
        "open science", "secondary data", "MEWS", "KP26 Research Lab"]


def plan_sha(src: str) -> str:
    return hashlib.sha256(src.encode("utf-8")).hexdigest()


def code_fp(src: str) -> str:
    m = re.search(r"Study-2 code fingerprint:\*\* `([0-9a-f]{64})`", src)
    if not m:
        raise SystemExit("the plan has no frozen study-2 code fingerprint yet (section 3.2)")
    return m.group(1)


def description(src: str) -> str:
    fp = code_fp(src)
    return ("Preregistration of MEWS study 2: one open forecasting model for monthly irregular crossings on 10 routes on three "
            "continents (UK Channel; Central, Eastern and Western Mediterranean; Western Balkans; Atlantic route to the Canary "
            "Islands; EU eastern land border; US southwest land border; Mexico; Panama, Darien). Prospective test: the 12 sealed "
            "monthly forecast issues 2027-01 to 2027-12, scored when the official numbers are published; G1 (main model beats "
            "the seasonal naive benchmark at 3 months) alone at 5%, G2-G5 one Holm family. Study-2 code fingerprint "
            f"{fp[:8]}...{fp[-4:]}; development snapshot 20261215T023722Z_study2 (ddfbe7d8...4ce8). Study 1: https://osf.io/24w5n. "
            "Code: https://github.com/keyur140/MEWS ; live page: https://keyur140.github.io/MEWS/\n\n"
            "Author: KEYUR SHAILESHKUMAR PATEL, ORCID https://orcid.org/0009-0008-5261-043X. Affiliations: 1) MSc Artificial "
            "Intelligence student, Department of Computer Science, Brunel University London, UK; 2) KP26 Research Lab, London, UK. "
            "Conducted independently; not an official Brunel University London project.\n\n"
            "Use of AI tools: the research questions, hypotheses and design choices are the author's. The code and draft documents "
            "were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author.")


def responses(src: str) -> dict:
    def sec(num):
        m = re.search(r"^#{2,3} " + re.escape(num) + r"\b[^\n]*\n(.*?)(?=^#{2,3} \d|\Z)", src, re.S | re.M)
        if not m:
            raise SystemExit("missing section " + num)
        return clean(m.group(1))

    def clean(t):
        t = t.replace("**", "").replace("`", "")
        t = re.sub(r"\*(\S[^*]*?)\*", r"\1", t)
        t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", t)
        t = re.sub(r"\n-{3,}\n", "\n", t)
        return t.strip()

    def join(*parts):
        return "\n\n".join(p for p in parts if p)

    plan = (f"Full plan: preregistration_study2.md (SHA-256 {plan_sha(src)}), attached to this registration. "
            "Section numbers below refer to it.")
    r = {}
    r["72-2"] = join(sec("1.2"), plan)
    r["72-4"] = sec("1.3")
    r["72-7"] = join("Sources (section 3.1):", sec("3.1"), "Routes (section 3.3):", sec("3.3"))
    r["72-9"] = "The dataset is publicly available"
    r["72-14"] = ("Free public official statistics, downloaded by the registered code (python global/run_study2.py fetch); "
                  "source URLs are in global/config/sources.yaml and docs/data_cards/README.md of the attached code.")
    r["72-16"] = ("Development snapshot 20261215T023722Z_study2, fingerprint (SHA-256 of its SHA256SUMS) "
                  "ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8. Confirmatory data: a new SHA-256 sealed "
                  "snapshot every month from January 2027; fingerprints are written in the sealed issues (live/global/).")
    r["72-18"] = ("Development data: 15 December 2026. Confirmatory data: downloaded every month from January 2027; a forecast "
                  "for month T is scored only with data downloaded on or after the first day of T + 3 months.")
    r["72-20"] = join("Data, code and integrity (section 3.2):", sec("3.2"),
                      "Blinding: the future is the hold-out (section 2.2):", sec("2.2"))
    r["72-24"] = join("Predictors, all known at the forecast origin (section 4.2):", sec("4.2"),
                      "Variable-level documentation: docs/data_cards/README.md and global/config/*.yaml of the attached code.")
    r["72-29"] = ("None. Observational, secondary analysis (section 2.1: " + sec("2.1") +
                  ") Policy shocks enter only as dated indicators (global/config/policy_shocks.yaml); nothing is manipulated.")
    r["72-33"] = join("Outcome (section 4.1):", sec("4.1"), "Scores and the vintage rule (section 5.3):", sec("5.3"))
    r["72-35"] = join("Missing data and exclusions (section 5.6):", sec("5.6"))
    r["72-37"] = ("Route-month: one monthly series per route (10 scored routes, section 3.3). In the tests the time point is "
                  "the issue month, each the mean over the routes in that issue (section 5.4). All data are aggregate; there "
                  "are no individuals.")
    r["72-39"] = ("No observations are removed as outliers. Months are dropped only by the complete-months rule (section 3.2), "
                  "and every dropped month is listed in the issue. Forecasts are bounded by the study-1 safety cap: no forecast "
                  "quantile may exceed 3 times the highest monthly count observed on that route up to the forecast origin "
                  "(section 5.2).")
    r["72-41"] = "None. The data are complete public series (aggregate counts), not a sample, so no weights are used."
    r["72-44"] = ("Development results on data to November 2026 are public in the code repository "
                  "https://github.com/keyur140/MEWS (global/results/), on its wiki and in the attached development report. "
                  "The confirmatory data (the months after each sealed forecast) do not exist yet.")
    r["72-46"] = join("Prior knowledge (section 2.3):", sec("2.3"), "Development and disclosure (section 6.5):", sec("6.5"))
    r["72-49"] = join("Forecasting design (5.1):", sec("5.1"), "Models (5.2):", sec("5.2"),
                      "Statistical tests (5.4):", sec("5.4"))
    r["72-51"] = ("G1 to G4: the typical error ratio exp(d) of the two compared models, where d is the mean difference in "
                  "log(1 + WIS), reported as 'x% closer' or 'x% further' (section 5.3). G5: the share of real numbers inside "
                  "the 80% ranges, with whether the aim of 80% or more was reached and whether it lies in the 70% to 90% band. "
                  "Each with a 95% moving-block bootstrap interval (6-month blocks, 2,000 resamples; section 5.4).")
    r["72-53"] = sec("3.4")
    r["72-55"] = join(sec("5.5"), "Stopping rule and analysis date (section 3.5):", sec("3.5"))
    r["72-57"] = ("Rules fixed in advance (sections 3.2, 5.1, 5.2, 5.4 to 5.6): a test with fewer than 10 time points is "
                  "reported as not testable and leaves the Holm family; a negative long-run variance estimate is replaced with Bartlett weights; a "
                  "regional model with fewer than 60 training rows is skipped (worldwide plus region then equals the worldwide "
                  "model) and an own-route model with fewer than 60 rows is the seasonal naive forecast; a route whose newest month is "
                  "more than 6 months older than the newest month of any route is skipped in that issue; a source whose table "
                  "does not match its printed totals is stopped and the route is skipped; incomplete months are dropped by the "
                  "complete-months rule; a forecast whose target month had already ended when its issue was sealed is published "
                  "but not counted; an issue is sealed only inside its own month and a missing issue is not made later; a "
                  "model fit that fails is logged and that model is missing for those forecasts; every missing route and "
                  "dropped month is listed.")
    r["72-59"] = join("Guardrails (5.8):", sec("5.8"))
    r["72-61"] = join("Exploratory analyses, not confirmatory (5.7):", sec("5.7"),
                      "Live forecasts after the test, descriptive (5.9):", sec("5.9"),
                      "Ethics (6.1): " + sec("6.1"), "Deviations (6.2): " + sec("6.2"),
                      "Conflicts of interest and funding (6.3): " + sec("6.3"), "Materials (6.4): " + sec("6.4"),
                      "Use of AI tools (6.6): " + sec("6.6"))
    return r


def make_draft(src: str, files: list[Path]) -> str:
    d = _call("POST", f"{API}/draft_registrations/", {"data": {"type": "draft_registrations",
        "attributes": {"registration_responses": responses(src)}, "relationships": {
            "registration_schema": {"data": {"type": "registration-schemas", "id": SCHEMA}},
            "provider": {"data": {"type": "registration-providers", "id": "osf"}}}}})["data"]
    did = d["id"]
    node = d["relationships"]["branched_from"]["links"]["related"]["href"].rstrip("/").split("/")[-1]
    _call("PATCH", f"{API}/draft_registrations/{did}/", {"data": {"type": "draft_registrations", "id": did, "attributes": {
        "title": TITLE, "description": description(src), "category": "project", "tags": TAGS,
        "node_license": {"copyright_holders": ["KEYUR SHAILESHKUMAR PATEL"], "year": "2026"}},
        "relationships": {"license": {"data": {"type": "licenses", "id": CC_BY}}}}})
    _call("PATCH", f"{API}/draft_registrations/{did}/relationships/subjects/",
          {"data": [{"type": "subjects", "id": i} for i in SUBJECTS]})
    bad = 0
    for f in files:
        raw = f.read_bytes()
        local = hashlib.sha256(raw).hexdigest()
        a = _call("PUT", f"{FILES}/resources/{node}/providers/osfstorage/?kind=file&name={urllib.parse.quote(f.name)}",
                  data=raw, ctype="application/octet-stream")["data"]["attributes"]
        remote = a["extra"]["hashes"]["sha256"]
        bad += remote != local
        print(f"{'OK ' if remote == local else 'BAD'} {remote}  {f.name}")
    stored = _call("GET", f"{API}/draft_registrations/{did}/")["data"]["attributes"]["registration_responses"]
    want = responses(src)
    print("answers stored word for word:", all(stored.get(k) == v for k, v in want.items()))
    print(f"draft https://osf.io/registries/drafts/{did}/  node {node}  ({len(files) - bad} of {len(files)} files match)")
    return did


def main() -> int:
    src = PLAN_PATH.read_text(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "draft":
        make_draft(src, [Path(p) for p in sys.argv[2:]])
    else:
        print(json.dumps(responses(src), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
