# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Deposit one sealed live issue on OSF as its own public registration (OSF no longer creates projects).

    python tools/osf_register_issue.py live/practice/2026-12 --practice [--draft-only]
    python tools/osf_register_issue.py live/practice/2026-12 --practice --submit-draft DRAFT_ID
    python tools/osf_register_issue.py live/global/practice/2026-12 --practice --study2      (worldwide routes, study 2)

Steps: ask OSF whether this issue (same title and seal) is already registered, and stop if it is; make a draft
(template "Open-Ended Registration", no project), upload every file of the sealed folder and its plain-language
report (live/reports/<tag>.*), check every upload by SHA-256, fill the summary (seal, link to the preregistration),
set CC BY 4.0, subjects and tags, check the summary is stored word for word, then submit it as public at once.
--draft-only stops before submitting, so the author can look at the draft first; --submit-draft submits a draft
made earlier. OSF emails the author an approval link; without a click it approves itself after 48 hours.
Writes <month>_osf_registration.json next to the issue folder (outside it, so the sealed folder never changes).
The token is read from OSF_TOKEN and never printed. Pattern of the lab's EARLY-ACT KP26 routine. Outside the code
fingerprint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API, FILES = "https://api.osf.io/v2", "https://files.osf.io/v1"
SCHEMA = "6afb9b928dd335a001daa56c"          # Open-Ended Registration
CC_BY = "563c1cf88c5e4a3877f9e96a"           # CC-By Attribution 4.0 International
MAIN_DOI = "10.17605/OSF.IO/24W5N"
STUDY2_DOI = "10.17605/OSF.IO/4TH9D"         # study 2 (worldwide routes), registered 2026-12-15
SUBJECTS = ["584240da54be81056cecac48", "584240da54be81056cecac6a", "584240da54be81056cecaad8",   # same as osf.io/24w5n
            "584240d954be81056ceca9a1", "584240d954be81056ceca973", "584240da54be81056cecaad3"]
NOT_YET = ("Data does not yet exist. No part of the data that will be used for this analysis plan exists, "
           "and no part will be generated until after this plan is registered.")


def call(method: str, url: str, body: dict | None = None, data: bytes | None = None,
         ctype: str = "application/vnd.api+json") -> dict:
    tok = os.environ.get("OSF_TOKEN") or sys.exit("OSF_TOKEN is not set.")
    payload = data if data is not None else (json.dumps(body).encode() if body is not None else None)
    rq = urllib.request.Request(url, data=payload, method=method, headers={"Authorization": f"Bearer {tok}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(rq, timeout=600) as r:
            b = r.read()
            return json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"OSF {method} {url.split('?')[0]} failed ({e.code}): {e.read().decode('utf-8', 'ignore')[:400]}")


def title_for(month: str, practice: bool, study2: bool = False) -> str:
    kind = "practice issue (never counted)" if practice else "live issue"
    if study2:
        return f"MEWS worldwide {kind} {month}: sealed forecasts of irregular border crossings on 10 routes (study 2)"
    return f"MEWS {kind} {month}: sealed forecasts of irregular border crossings on six routes"


def already_registered(title: str, seal: str) -> list[str]:
    """Ids of the author's OSF registrations (oldest first) with this title and this seal, not withdrawn."""
    url, hits = f"{API}/users/me/registrations/?page%5Bsize%5D=100", []
    while url:
        d = call("GET", url)
        for r in d["data"]:
            at = r["attributes"]
            if at.get("title") == title and not at.get("withdrawn") and seal in json.dumps(at.get("registration_responses") or {}):
                hits.append((at.get("date_registered") or "", r["id"]))
        url = d["links"].get("next")
    return [i for _, i in sorted(hits)]


def ensure_folder(node: str, parent: str, name: str) -> str:
    """Path of folder `name` under `parent` in the draft's storage, made if missing."""
    q = f"{FILES}/resources/{node}/providers/osfstorage{parent}"
    for x in call("GET", q).get("data", []):
        if x["attributes"]["kind"] == "folder" and x["attributes"]["name"] == name:
            return x["attributes"]["path"]
    return call("PUT", f"{q}?kind=folder&name={urllib.parse.quote(name)}")["data"]["attributes"]["path"]


def upload(node: str, parent: str, f: Path) -> dict:
    raw = f.read_bytes()
    local = hashlib.sha256(raw).hexdigest()
    a = call("PUT", f"{FILES}/resources/{node}/providers/osfstorage{parent}?kind=file&name={urllib.parse.quote(f.name)}",
             data=raw, ctype="application/octet-stream")["data"]["attributes"]
    remote = a["extra"]["hashes"]["sha256"]
    if remote != local:
        sys.exit(f"SHA-256 differs after upload: {f.name}")
    print(f"OK {local}  {parent.strip('/') + '/' if parent != '/' else ''}{f.name}")
    return {"name": f.name, "folder": parent, "sha256": local}


def summary_for(folder: Path, month: str, practice: bool, reports: list[Path]) -> str:
    man = json.loads((folder / "issue_manifest.json").read_text(encoding="utf-8"))
    root = (folder / "ISSUE_ROOT.txt").read_text(encoding="utf-8").split("SHA-256 of SHA256SUMS:")[-1].strip()
    kind = "practice issue (never counted)" if practice else "live issue"
    s = (f"Sealed forecasts of the MEWS {kind} for {month}: monthly irregular border crossings on six routes (UK Channel; "
         "Central, Eastern and Western Mediterranean; Western Balkans; US southwest land border), 1, 3, 6, 12 and 24 months "
         "ahead, plus origin-to-destination asylum outlooks and the early-warning list, made from data up to "
         f"{str(man.get('newest_data_month', man.get('last_data_month', '')))[:7]} before the outcome numbers exist. "
         f"Preregistered study: https://doi.org/{MAIN_DOI}. Author: KEYUR SHAILESHKUMAR PATEL, ORCID 0009-0008-5261-043X, "
         "KP26 Research Lab, London, UK. "
         f"Seal: SHA-256 of SHA256SUMS {root}. Code fingerprint {man.get('code_sha256')} (the registered code); "
         f"data snapshot fingerprint {man.get('data_snapshot_sha256')}. Every file is listed with its SHA-256 in SHA256SUMS. "
         "These files are never changed. They are checked later under the registered vintage rule (a forecast for month T "
         "only with data fetched from the first day of T + 3 months; https://github.com/keyur140/MEWS, docs/LIVE_PROTOCOL.md). "
         "Live page with this issue, every earlier issue and the track record: https://keyur140.github.io/MEWS/ . "
         "Monthly totals only, never anything about a person.")
    if practice:
        s += " Practice issue: it rehearses the monthly routine and is never counted; counted issues start in January 2027."
    if reports:
        s += " The folder report holds a plain-language report made from these sealed files by tools/issue_report.py; it is not part of the seal."
    for c in "<>&":
        s = s.replace(c, " ")
    return s, root


def summary_study2(folder: Path, month: str, practice: bool) -> tuple[str, str]:
    """Summary of a sealed study-2 issue (live/global/...), every value read from its manifest and seal."""
    man = json.loads((folder / "issue_manifest.json").read_text(encoding="utf-8"))
    root = (folder / "ISSUE_ROOT.txt").read_text(encoding="utf-8").split("SHA-256 of SHA256SUMS:")[-1].strip()
    kind = "practice issue (never counted)" if practice else "live issue"
    by = man.get("newest_data_month_by_route") or {}
    missing = man.get("routes_missing") or []
    s = (f"Sealed forecasts of the MEWS study 2 {kind} for {month}: monthly irregular border crossings on {len(by)} of the 10 "
         "scored routes on three continents (UK Channel; Central, Eastern and Western Mediterranean; Western Balkans; "
         "Atlantic route to the Canary Islands; EU eastern land border; US southwest land border; Mexico; Panama, Darien), "
         "every registered model, 1, 3, 6, 12 and 24 months ahead, made from official data up to "
         f"{max(by.values()) if by else ''} before the outcome numbers exist. "
         f"Preregistered study: https://doi.org/{STUDY2_DOI}. Author: KEYUR SHAILESHKUMAR PATEL, ORCID 0009-0008-5261-043X, "
         "KP26 Research Lab, London, UK. "
         f"Seal: SHA-256 of SHA256SUMS {root}. Code fingerprint {man.get('code_sha256')} (the registered study-2 code); "
         f"data snapshot {man.get('snapshot')}, fingerprint {man.get('snapshot_sha256')}. "
         f"Routes without a fresh forecast in this issue: {', '.join(missing) if missing else 'none'}. "
         "Every file is listed with its SHA-256 in SHA256SUMS. These files are never changed. They are checked later under the "
         "registered vintage rule (a forecast for month T only with data fetched from the first day of T + 3 months; "
         "https://github.com/keyur140/MEWS, global/prereg/preregistration_study2.md, section 5.3). "
         "Live page with this issue, every earlier issue and the track record: https://keyur140.github.io/MEWS/global/ . "
         "Monthly totals only, never anything about a person.")
    if practice:
        s += " Practice issue: it rehearses the monthly routine and is never counted; the counted issues are 2027-01 to 2027-12."
    for c in "<>&":
        s = s.replace(c, " ")
    return s, root


def record_path(folder: Path) -> Path:
    return folder.parent / f"{folder.name}_osf_registration.json"


def submit(draft: str, out: dict, rec: Path) -> None:
    r = call("POST", f"{API}/registrations/", {"data": {"type": "registrations", "attributes": {
        "draft_registration": draft, "registration_choice": "immediate"}}})["data"]
    out.update(registration=r["id"], url=f"https://osf.io/{r['id']}/",
               submitted_utc=r["attributes"].get("date_registered") or r["attributes"].get("date_created"))
    rec.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"submitted: https://osf.io/{r['id']}/ (public after approval; approves itself within 48 hours)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--practice", action="store_true")
    ap.add_argument("--draft-only", action="store_true", help="make and check the draft, do not submit")
    ap.add_argument("--submit-draft", help="submit this draft (made earlier with --draft-only)")
    ap.add_argument("--study2", action="store_true", help="the folder is a study-2 issue (live/global/...): worldwide routes")
    a = ap.parse_args()
    folder = a.folder.resolve()
    month = folder.name
    rec = record_path(folder)
    tag = f"{'practice' if a.practice else 'live'}-{month}"
    reports = sorted((ROOT / "live" / "reports").glob(f"{tag}.*")) if (ROOT / "live" / "reports").exists() and not a.study2 else []
    summary, seal = summary_study2(folder, month, a.practice) if a.study2 else summary_for(folder, month, a.practice, reports)
    title = title_for(month, a.practice, a.study2)
    old = already_registered(title, seal)
    if old:
        print(f"already registered on OSF: https://osf.io/{old[0]}/ ({len(old)} found); nothing submitted")
        rec.write_text(json.dumps({"issue": month, "practice": a.practice, "registration": old[0],
                                   "url": f"https://osf.io/{old[0]}/", "found_on_osf": old}, indent=1) + "\n", encoding="utf-8")
        return 0
    if a.submit_draft:
        prev = json.loads(rec.read_text()) if rec.exists() else {"issue": month, "practice": a.practice}
        if prev.get("draft") not in (None, a.submit_draft):
            sys.exit(f"{rec} names another draft ({prev.get('draft')})")
        stored = call("GET", f"{API}/draft_registrations/{a.submit_draft}/")["data"]["attributes"]
        if stored.get("title") != title or seal not in json.dumps(stored.get("registration_responses") or {}):
            sys.exit("the draft does not hold this issue's title and seal; nothing submitted")
        prev["draft"] = a.submit_draft
        submit(a.submit_draft, prev, rec)
        return 0
    answers = {"432-2": summary, "432-4": NOT_YET}
    d = call("POST", f"{API}/draft_registrations/", {"data": {"type": "draft_registrations", "relationships": {
        "registration_schema": {"data": {"type": "registration-schemas", "id": SCHEMA}},
        "provider": {"data": {"type": "registration-providers", "id": "osf"}}}}})["data"]
    draft = d["id"]
    node = d["relationships"]["branched_from"]["links"]["related"]["href"].rstrip("/").split("/")[-1]
    print(f"draft {draft} (files in draft node {node})")
    desc = summary if len(summary) <= 1000 else summary[:1000].rsplit(". ", 1)[0] + "."
    call("PATCH", f"{API}/draft_registrations/{draft}/", {"data": {"id": draft, "type": "draft_registrations",
         "attributes": {"title": title, "description": desc, "category": "data",
                        "tags": ["MEWS", "sealed forecast", "practice issue" if a.practice else "live issue", month,
                                 "irregular migration", "early warning", "KP26 Research Lab"] + (["study 2", "worldwide"] if a.study2 else []),
                        "node_license": {"year": month[:4], "copyright_holders": ["KEYUR SHAILESHKUMAR PATEL"]},
                        "registration_responses": answers},
         "relationships": {"license": {"data": {"type": "licenses", "id": CC_BY}}}}})
    call("PATCH", f"{API}/draft_registrations/{draft}/relationships/subjects/", {"data": [{"type": "subjects", "id": i} for i in SUBJECTS]})
    done = [upload(node, "/", f) for f in sorted(p for p in folder.iterdir() if p.is_file())]
    if reports:
        rdir = ensure_folder(node, "/", "report")
        done += [upload(node, rdir, f) for f in reports]
    stored = call("GET", f"{API}/draft_registrations/{draft}/")["data"]["attributes"]["registration_responses"]
    bad = [k for k, v in answers.items() if stored.get(k) != v]
    if bad:
        sys.exit(f"answers not stored word for word: {bad}")
    print(f"{len(done)} files uploaded and checked by SHA-256; answers stored word for word")
    out = {"issue": month, "practice": a.practice, "draft": draft, "draft_url": f"https://osf.io/registries/drafts/{draft}/",
           "title": title, "files": done}
    if a.draft_only:
        rec.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        print(f"draft only, not submitted: https://osf.io/registries/drafts/{draft}/")
        return 0
    submit(draft, out, rec)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
