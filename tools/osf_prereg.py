# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Build the OSF registration draft from prereg/preregistration.md and upload its files, checked by SHA-256.

    python tools/osf_prereg.py preview                              # print the 24 answers as JSON
    OSF_TOKEN=... python tools/osf_prereg.py draft FILE [FILE ...]  # make a no-project draft, upload files, verify
    OSF_TOKEN=... python tools/osf_prereg.py results [--description DESC.txt] TITLE SUMMARY.txt FILE [FILE ...]
                                                                    # results deposit draft (Open-Ended)

Template: OSF "Secondary Data Preregistration" (version 3). Every answer is copied from the plan; nothing is
invented. The script never submits: the author reviews the draft on OSF and submits it (a registration cannot be
undone). Used on 2026-12-14 for https://osf.io/24w5n. The token is read from the environment only.
Outside the code fingerprint.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API, FILES = "https://api.osf.io/v2", "https://files.osf.io/v1"
SCHEMA = "64775783798e08000a70407e"  # Secondary Data Preregistration, version 3
CC_BY = "563c1cf88c5e4a3877f9e96a"
SUBJECTS = ["584240da54be81056cecac48", "584240da54be81056cecac6a", "584240da54be81056cecaad8",
            "584240d954be81056ceca9a1", "584240d954be81056ceca973", "584240da54be81056cecaad3"]
TITLE = ("An open, preregistered multi-route early-warning and policy-scenario system for irregular migration and "
         "migrant deaths (MEWS, study 1)")
TAGS = ["migration", "irregular migration", "forecasting", "early warning", "migrant deaths", "preregistration",
        "open science", "secondary data", "MEWS", "KP26 Research Lab"]
DESC = ("Preregistration of MEWS study 1: forecasts of monthly irregular crossings and recorded migrant deaths on six routes "
 "(UK Channel; Central, Eastern and Western Mediterranean; Western Balkans; US southwest land border) from open data, with "
 "12 confirmatory tests (H1-H5, one Holm family) on target months from 2019-01 onward. Release 0.2.5; code fingerprint "
 "e4c76cb1...1659; data snapshot 20261125T120000Z (e792ee5d...6cf1). Code: https://github.com/keyur140/MEWS\n\n"
 "Author: KEYUR SHAILESHKUMAR PATEL, ORCID https://orcid.org/0009-0008-5261-043X. Affiliations: 1) MSc Artificial "
 "Intelligence student, Department of Computer Science, Brunel University London, UK; 2) KP26 Research Lab, London, UK. "
 "Conducted independently; not an official Brunel University London project.\n\n"
 "Use of AI tools: the research questions, hypotheses and design choices are the author's. The code and draft documents "
 "were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author.")


def responses(src: str) -> dict:
    """The 24 template answers, copied from the plan text."""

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

    PLAN = ("Full plan: preregistration.md (version 0.2.5, SHA-256 "
            "284e1b93a82a329ada4907078d1f3c4579634e9bb7daf5949dd818687b663684), attached to this registration. "
            "Section numbers below refer to it.")

    r = {}
    r["72-2"] = join(sec("1.2"), PLAN)
    r["72-4"] = sec("1.3")
    r["72-7"] = join("Sources (section 3.1):", sec("3.1"), "Units (section 3.3):", sec("3.3"))
    r["72-9"] = "The dataset is publicly available"
    r["72-14"] = ("All sources are open and downloaded by the registered code (python -m mews fetch); "
                  "source URLs and terms are listed in docs/data_cards/README.md of the attached release.")
    r["72-16"] = ("Frozen snapshot 20261125T120000Z; snapshot fingerprint (SHA-256 of its SHA256SUMS file) "
                  "e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1")
    r["72-18"] = "25 November 2026 (snapshot 20261125T120000Z, frozen; used unchanged for the confirmatory run)"
    r["72-20"] = join("Data freeze and integrity (section 3.2):", sec("3.2"),
                      "Locked period (section 2.2):", sec("2.2"))
    r["72-24"] = join("Predictors, all known at the forecast origin (section 4.2):", sec("4.2"),
                      "Variable-level documentation for every source is in docs/data_cards/README.md of the attached release.")
    r["72-29"] = ("None. This is an observational, secondary analysis (section 2.1: " + sec("2.1") +
                  ") Policy events enter only as dated step indicators (config/policy_events.yaml); nothing is manipulated.")
    r["72-33"] = join("Outcomes (section 4.1):", sec("4.1"), "Surge definition (section 4.3):", sec("4.3"),
                      "Early-warning ranking, H5 (section 4.4):", sec("4.4"))
    r["72-35"] = join("Missing data (section 5.7):", sec("5.7"), "Data exclusion (section 5.6):", sec("5.6"))
    r["72-37"] = ("Route-month: a monthly series per route (six routes, section 3.3). For H5, the unit is the "
                  "origin-to-destination pair at each decision month (section 4.4). All data are aggregate; there are "
                  "no individuals.")
    r["72-39"] = ("No observations are removed as outliers (section 5.6). Forecasts are bounded by the registered safety "
                  "cap: no forecast quantile of any model may exceed 3 times the highest monthly count observed on that "
                  "route up to the forecast origin; the number of capped forecasts is reported, and the 10x cap result is "
                  "shown beside it as a sensitivity check without changing any decision (sections 5.2 and 6.5).")
    r["72-41"] = "None. The data are complete public series (aggregate counts), not a sample, so no weights are used."
    r["72-44"] = ("Exploratory results on 2014-2018 target months only (no 2019 or later data) are public in the code "
                  "repository https://github.com/keyur140/MEWS and in the attached final exploratory report. Nothing on the "
                  "locked period (2019 onward) has been published, presented or analysed.")
    r["72-46"] = join("Prior knowledge (section 2.3):", sec("2.3"),
                      "Changes made before registration, and a disclosure (section 6.5):", sec("6.5"))
    r["72-49"] = join("Forecasting design (5.1):", sec("5.1"), "Models (5.2):", sec("5.2"),
                      "Scores (5.3):", sec("5.3"), "Statistical tests (5.4):", sec("5.4"))
    r["72-51"] = ("Effects are reported as differences in expected score (WIS, scaled WIS, Brier score, 1 - NDCG@25) between "
                  "the compared models, as relative skill, and for H4 as the elasticity of dead and missing with respect to "
                  "crossings; each with a 95% moving-block bootstrap interval (section 5.5). For H3 on land routes the "
                  "equivalence margin is +/-5% relative WIS difference.")
    r["72-53"] = sec("3.4")
    r["72-55"] = sec("5.5")
    r["72-57"] = ("Rules fixed in advance (sections 5.2, 5.4, 5.5, 5.9): tests that cannot be computed (for example a route "
                  "with fewer than 10 paired forecasts) are reported as not testable and leave the Holm family; a negative "
                  "long-run variance estimate is replaced with Bartlett weights; a model fit that fails is logged and the run "
                  "records the fallback in logs/audit.jsonl; an AI answer that is invalid gets one retry, and after a second "
                  "failure rung B's order is kept for that month (difference 0); an AI call that fails with a server error is "
                  "retried up to 3 times and logged; any failed verification check is shown on every report page, listed as a "
                  "deviation, and no confirmatory claim is made from that run.")
    r["72-59"] = join("Guardrails and verification run on every run (5.9):", sec("5.9"))
    r["72-61"] = join("Exploratory and robustness analyses, not confirmatory (5.8):", sec("5.8"),
                      "Live monthly forecasts after the registered test, descriptive only (5.10):", sec("5.10"),
                      "Ethics (6.1): " + sec("6.1"), "Deviations (6.2): " + sec("6.2"),
                      "Conflicts of interest and funding (6.3): " + sec("6.3"), "Materials (6.4): " + sec("6.4"),
                      "Use of AI tools (6.6): " + sec("6.6"))
    return r


def _call(method, url, body=None, data=None, ctype="application/vnd.api+json"):
    payload = data if data is not None else (json.dumps(body).encode() if body else None)
    req = urllib.request.Request(url, method=method, data=payload,
                                 headers={"Authorization": "Bearer " + os.environ["OSF_TOKEN"], "Content-Type": ctype})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def make_draft(src: str, files: list[Path]) -> str:
    d = _call("POST", f"{API}/draft_registrations/", {"data": {"type": "draft_registrations",
        "attributes": {"registration_responses": responses(src)}, "relationships": {
            "registration_schema": {"data": {"type": "registration-schemas", "id": SCHEMA}},
            "provider": {"data": {"type": "registration-providers", "id": "osf"}}}}})["data"]
    did = d["id"]
    node = d["relationships"]["branched_from"]["links"]["related"]["href"].rstrip("/").split("/")[-1]
    # OSF ignores title, tags and licence on create, so they are set in a second call
    _call("PATCH", f"{API}/draft_registrations/{did}/", {"data": {"type": "draft_registrations", "id": did, "attributes": {
        "title": TITLE, "description": DESC, "category": "project", "tags": TAGS,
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
    print(f"draft https://osf.io/registries/drafts/{did}/  ({len(files) - bad} of {len(files)} files match)")
    return did


OPEN_ENDED = "6afb9b928dd335a001daa56c"  # Open-Ended Registration, version 4


def make_results_draft(title: str, summary: str, files: list[Path], tags: list[str], description: str = "") -> str:
    """A results deposit as its own registration (the pattern of the lab's other projects). Draft only."""
    blocks = _call("GET", f"{API}/schemas/registrations/{OPEN_ENDED}/schema_blocks/?page%5Bsize%5D=50")["data"]
    done = next(b["attributes"]["display_text"] for b in blocks if b["attributes"]["block_type"] == "select-input-option"
                and (b["attributes"].get("display_text") or "").startswith("Analyses in this plan have been conducted already"))
    for c in "<>&":
        summary = summary.replace(c, " ")
    d = _call("POST", f"{API}/draft_registrations/", {"data": {"type": "draft_registrations",
        "attributes": {"registration_responses": {"432-2": summary, "432-4": done}}, "relationships": {
            "registration_schema": {"data": {"type": "registration-schemas", "id": OPEN_ENDED}},
            "provider": {"data": {"type": "registration-providers", "id": "osf"}}}}})["data"]
    did = d["id"]
    node = d["relationships"]["branched_from"]["links"]["related"]["href"].rstrip("/").split("/")[-1]
    _call("PATCH", f"{API}/draft_registrations/{did}/", {"data": {"type": "draft_registrations", "id": did, "attributes": {
        "title": title, "description": (description or summary)[:1000] if len(description or summary) <= 1000
        else (description or summary)[:1000].rsplit(". ", 1)[0] + ".",
        "category": "data", "tags": tags,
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
        bad += a["extra"]["hashes"]["sha256"] != local
        print(f"{'OK ' if a['extra']['hashes']['sha256'] == local else 'BAD'} {local}  {f.name}")
    stored = _call("GET", f"{API}/draft_registrations/{did}/")["data"]["attributes"]["registration_responses"]
    print("summary stored word for word:", stored.get("432-2") == summary)
    print(f"draft https://osf.io/registries/drafts/{did}/  ({len(files) - bad} of {len(files)} files match)")
    return did


def main() -> int:
    src = Path("prereg/preregistration.md").read_text(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "draft":
        make_draft(src, [Path(p) for p in sys.argv[2:]])
    elif len(sys.argv) > 3 and sys.argv[1] == "results":  # results [--description FILE] TITLE SUMMARY_FILE FILE [FILE ...]
        args = sys.argv[2:]
        desc = ""
        if args[0] == "--description":
            desc, args = Path(args[1]).read_text(encoding="utf-8").strip(), args[2:]
        make_results_draft(args[0], Path(args[1]).read_text(encoding="utf-8").strip(), [Path(p) for p in args[2:]],
                           [t for t in TAGS if t != "preregistration"] + ["results"], desc)
    else:
        print(json.dumps(responses(src), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
