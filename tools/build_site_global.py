# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Build the public page of MEWS study 2 (the worldwide routes): site/global/index.html.

    python tools/build_site_global.py [--live live/global] [--out site/global] [--recent TARGETS.csv]

The page is built only from public files: the sealed issues, their scores and the ledger (live/global/), the
lock file with the OSF link (global/config/study2_lock.yaml), the route names (global/config/routes.yaml) and the
practice results (global/results/dev_all_years_20261215/). `--recent` takes the prepared targets table of the
newest download and stores the last 36 complete months per route as live/global/recent_observed.csv, so the page
can draw the official numbers next to the forecasts. One self-contained file, no outside requests.
Outside both code fingerprints: it only reads sealed files and never changes them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "global" / "results" / "dev_all_years_20261215"
SHORT = {"UK_CHANNEL": "UK: English Channel", "CENTRAL_MED": "Central Mediterranean", "EASTERN_MED": "Eastern Mediterranean",
         "WESTERN_MED": "Western Mediterranean", "WEST_AFRICAN_ATLANTIC": "Atlantic route to the Canary Islands",
         "WESTERN_BALKANS": "Western Balkans", "EASTERN_LAND_BORDER": "EU eastern land border",
         "US_SOUTHWEST": "US southwest land border", "MEXICO_SOUTHERN": "Mexico", "DARIEN_GAP": "Panama: Darién"}
QUESTIONS = [
    ["G1", "Does the worldwide model beat the simple \"same month last year\" guess?", "main question, tested alone"],
    ["G2", "Does adding a region level (Europe, the Americas, Africa-Asia) help?", "second family"],
    ["G3", "Do signals from neighbouring routes and dated policy shocks help?", "second family"],
    ["G4", "Does one worldwide model beat a separate model for each route?", "second family"],
    ["G5", "Do the 8-in-10 ranges hold more than 70% of the real numbers? (aim: 80% or more)", "second family"],
]


def _n(x, nd=0):
    return None if x is None or pd.isna(x) else (int(round(float(x))) if nd == 0 else round(float(x), nd))


def save_recent(targets_csv: Path, live: Path, months: int = 36) -> None:
    t = pd.read_csv(targets_csv, parse_dates=["month"]).dropna(subset=["crossings"]).sort_values(["corridor", "month"])
    t = t.groupby("corridor").tail(months)
    live.mkdir(parents=True, exist_ok=True)
    t.to_csv(live / "recent_observed.csv", index=False, date_format="%Y-%m-%d")


def load_issues(live: Path) -> list:
    out = []
    for kind in ("issues", "practice"):
        for d in sorted((live / kind).iterdir()) if (live / kind).exists() else []:
            if not (d / "SHA256SUMS").exists():
                continue
            man = json.loads((d / "issue_manifest.json").read_text(encoding="utf-8"))
            root = (d / "ISSUE_ROOT.txt").read_text(encoding="utf-8").strip().split(": ")[-1]
            fc = pd.read_csv(d / "forecasts.csv", parse_dates=["origin", "target_month"])
            rows = [[r["corridor"], r["model"], int(r["h"]), r["origin"].strftime("%Y-%m"), r["target_month"].strftime("%Y-%m"),
                     _n(r["q0.1"]), _n(r["q0.5"]), _n(r["q0.9"])] for _, r in fc.sort_values(["corridor", "model", "h"]).iterrows()]
            rec = d.parent / f"{d.name}_osf_registration.json"
            osf = (json.loads(rec.read_text(encoding="utf-8")).get("url") or "") if rec.exists() else ""
            out.append({"month": d.name, "practice": kind == "practice", "osf": osf.rstrip("/"), "sealed": man["sealed_utc"][:16].replace("T", " "),
                        "root": root, "code": man.get("code_sha256"), "primary": man.get("primary_model", "g_flat"),
                        "snapshot": man.get("snapshot"), "snapshot_sha": man.get("snapshot_sha256"),
                        "data_to": man.get("newest_data_month_by_route", {}), "expected": man.get("routes_expected", []),
                        "missing": man.get("routes_missing", []), "partial": bool(man.get("sealed_with_allow_partial")),
                        "left_out": [[x["corridor"], x["month"], x["why"]] for x in man.get("dropped_incomplete_months") or []],
                        "rows": rows})
    return sorted(out, key=lambda x: x["month"], reverse=True)


def load_scores(live: Path) -> list:
    f = live / "scores.csv"
    if not f.exists():
        return []
    s = pd.read_csv(f, parse_dates=["origin", "target_month"])
    return [[str(r["issue"]), r["corridor"], r["model"], int(r["h"]), r["target_month"].strftime("%Y-%m"), _n(r["y"]),
             _n(r["median"]), _n(r["lo80"]), _n(r["hi80"]), _n(r["wis"], 2), str(r["scored_with_data_fetched"])]
            for _, r in s.sort_values(["issue", "corridor", "model", "h"]).iterrows()]


def practice_results() -> dict:
    man = json.loads((DEV / "report_manifest.json").read_text(encoding="utf-8"))
    t = man["tests"]
    w = man["worldwide_vs_own_model"]
    pct = lambda x: _n(100 * x, 1)  # noqa: E731
    tests = {"G1": {"txt": f"{abs(pct(t['G1_BEATS_BENCHMARK']['typical_ratio_minus_1'])):.0f}% closer", "ok": bool(t["G1_BEATS_BENCHMARK"]["reject"])},
             "G2": {"txt": f"{abs(pct(t['G2_REGION_LEVEL']['typical_ratio_minus_1'])):.0f}% further", "ok": bool(t["G2_REGION_LEVEL"]["reject"])},
             "G3": {"txt": f"{abs(pct(t['G3_SIGNALS']['typical_ratio_minus_1'])):.1f}% closer", "ok": bool(t["G3_SIGNALS"]["reject"])},
             "G4": {"txt": f"{abs(pct(t['G4_BORROWING']['typical_ratio_minus_1'])):.0f}% closer with fallback months, "
                           f"{abs(pct(w['g4_real_own_model']['typical_ratio_minus_1'])):.0f}% further against real own-route models",
                    "ok": bool(t["G4_BORROWING"]["reject"])},
             "G5": {"txt": f"{100 * t['G5_HONEST_RANGES']['coverage']:.1f}% inside; the 80% aim just missed", "ok": bool(t["G5_HONEST_RANGES"]["reject"])}}
    # horizon table: the numbers of global/results/dev_all_years_20261215/README.md (typical error over all route-months)
    return {"tests": tests, "months": int(t["G1_BEATS_BENCHMARK"]["n"]), "routes": len(man["backtest"]["routes"]),
            "horizons": [[1, "61% closer", "54% closer", "80%"], [3, "38% closer", "34% closer", "80%"],
                         [6, "20% closer", "15% closer", "84%"], [12, "10% further", "18% further", "80%"]]}


def build(live: Path, out: Path) -> dict:
    lock = yaml.safe_load((ROOT / "global" / "config" / "study2_lock.yaml").read_text(encoding="utf-8")) or {}
    routes_cfg = yaml.safe_load((ROOT / "global" / "config" / "routes.yaml").read_text(encoding="utf-8"))["routes"]
    scored = lock.get("scored_routes") or list(SHORT)
    first, last = lock.get("first_scored_issue") or "2027-01", lock.get("last_scored_issue") or "2027-12"
    final = (pd.Period(last, freq="M") + 6).to_timestamp().strftime("%Y-%m-%d")
    recent = {}
    rf = live / "recent_observed.csv"
    if rf.exists():
        t = pd.read_csv(rf, parse_dates=["month"])
        recent = {c: [[m.strftime("%Y-%m"), _n(v)] for m, v in zip(g["month"], g["crossings"])] for c, g in t.groupby("corridor")}
    interim = None
    for name in ("TEST_RESULT.json", "TEST_INTERIM.json"):
        if (live / name).exists():
            interim = {"file": name, **json.loads((live / name).read_text(encoding="utf-8"))}
            break
    osf = (lock.get("osf_url") or "").rstrip("/")
    data = {"routes": {c: {"label": SHORT.get(c, routes_cfg.get(c, {}).get("label", c)), "long": routes_cfg.get(c, {}).get("label", c),
                           "region": routes_cfg.get(c, {}).get("region", "")} for c in scored},
            "issues": load_issues(live), "scores": load_scores(live), "recent": recent,
            "osf_url": osf, "doi": ("10.17605/OSF.IO/" + osf.split("/")[-1].upper()) if osf else "",
            "code_sha256": lock.get("code_sha256", ""), "first": first, "last": last, "final": final,
            "months": [str(p) for p in pd.period_range(first, last, freq="M")],
            "questions": QUESTIONS, "practice": practice_results(), "test": interim,
            "built_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    out.mkdir(parents=True, exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    js = json.dumps(data, separators=(",", ":"), sort_keys=True, default=str)
    (out / "data" / "site_data.json").write_text(js, encoding="utf-8")
    tpl = (Path(__file__).parent / "site_global_template.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(tpl.replace("/*__DATA__*/null", js.replace("</", "<\\/")), encoding="utf-8")
    data["site_data_sha256"] = hashlib.sha256(js.encode()).hexdigest()
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", type=Path, default=ROOT / "live" / "global")
    ap.add_argument("--out", type=Path, default=ROOT / "site" / "global")
    ap.add_argument("--recent", type=Path, help="prepared targets.csv of the newest download (stored as recent_observed.csv)")
    a = ap.parse_args()
    if a.recent:
        save_recent(a.recent, a.live)
    d = build(a.live, a.out)
    print(f"study-2 page written to {a.out}: {len(d['routes'])} routes, {len(d['issues'])} sealed issues, {len(d['scores'])} scores, "
          f"recent numbers for {len(d['recent'])} routes; data sha256 {d['site_data_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
