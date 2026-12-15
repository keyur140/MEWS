# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Study-2 monthly routine: sealed forecasts for the global routes, and their scoring.

  python global/live_global.py fingerprint
  python global/live_global.py issue --month YYYY-MM --targets TARGETS.csv --panel PANEL.csv [--practice] [--allow-partial]
      (exit code 4 = not sealed because a scored route has no fresh forecast and --allow-partial was not given)
  python global/live_global.py verify
  python global/live_global.py score --targets TARGETS.csv --fetched YYYY-MM-DD
  python global/live_global.py ledger
  python global/live_global.py ready                  (exit 0 only if study 2 is registered and the code matches)
  python global/live_global.py test [--interim]      (the registered G1-G5 analysis of the scored issues)

A sealed issue (live/global/issues/YYYY-MM/) is never made again or changed. A practice issue
(live/global/practice/) is never counted. Without --practice the tool refuses to run until the study-2
registration is written into global/config/study2_lock.yaml and the code matches it.
Scoring rule (same as study 1): a forecast for month T is scored only with data fetched on or after the
first day of T + 3 months, and the first valid score is kept for ever.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
LIVE = ROOT / "live" / "global"
FP_GLOBS = ["global/config/*.yaml", "global/mews_global/*.py", "global/*.py"]
NOT_IN_FP = {"study2_lock.yaml"}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fingerprint() -> tuple[str, dict[str, str]]:
    """Study-2 code fingerprint: every study-2 code and settings file, plus the study-1 code fingerprint
    (study 2 runs the study-1 model code, so a change there changes this too)."""
    from mews.integrity import code_fingerprint
    files = {p.relative_to(ROOT).as_posix(): _sha(p.read_bytes()) for g in FP_GLOBS for p in sorted(ROOT.glob(g))
             if p.is_file() and p.name not in NOT_IN_FP}
    files["<study-1 code fingerprint>"] = code_fingerprint()[0]
    text = "".join(f"{h}  {n}\n" for n, h in sorted(files.items()))
    return _sha(text.encode()), files


def lock() -> dict:
    return yaml.safe_load((HERE / "config" / "study2_lock.yaml").read_text(encoding="utf-8")) or {}


def issue_dir(month: str, practice: bool, base: Path = LIVE) -> Path:
    pd.Period(month, freq="M")
    return base / ("practice" if practice else "issues") / month


def seal(fc: pd.DataFrame, month: str, practice: bool, meta: dict, base: Path = LIVE) -> Path:
    out = issue_dir(month, practice, base)
    if out.exists():
        raise SystemExit(f"{out} already exists: a sealed issue is never made again or changed")
    if fc.empty or (fc["target_month"] <= fc["origin"]).any():
        raise SystemExit("no forecasts, or a forecast is not in the future of its own data: not sealing")
    newest = fc["origin"].max()
    if not practice and newest < pd.Timestamp(month + "-01") - pd.DateOffset(months=6):
        raise SystemExit(f"newest data month {newest:%Y-%m} is more than 6 months before the issue month {month}")
    out.mkdir(parents=True)
    fc.sort_values(["h", "corridor", "model"]).to_csv(out / "forecasts.csv", index=False, date_format="%Y-%m-%d")
    (out / "issue_manifest.json").write_text(json.dumps({
        "study": "MEWS study 2 (global)", "issue_month": month, "practice": practice,
        "sealed_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "code_sha256": fingerprint()[0],
        "newest_data_month_by_route": {c: f"{m:%Y-%m}" for c, m in fc.groupby("corridor")["origin"].max().items()},
        "forecast_rows": int(len(fc)), **meta,
        "note": "Aggregate monthly totals per route only." + (" PRACTICE issue: never counted." if practice else "")},
        indent=1), encoding="utf-8")
    names = sorted(p.name for p in out.iterdir())
    sums = "".join(f"{_sha((out / n).read_bytes())}  {n}\n" for n in names)
    (out / "SHA256SUMS").write_text(sums, encoding="utf-8")
    root = _sha(sums.encode())
    (out / "ISSUE_ROOT.txt").write_text(f"MEWS global {'PRACTICE ' if practice else ''}issue {month}\nSHA-256 of SHA256SUMS: {root}\n", encoding="utf-8")
    print(f"sealed {out}  root {root}")
    return out


def verify_issue(d: Path) -> list[str]:
    bad, sums = [], (d / "SHA256SUMS").read_text(encoding="utf-8")
    for line in sums.splitlines():
        h, n = line.split("  ", 1)
        if not (d / n).exists() or _sha((d / n).read_bytes()) != h:
            bad.append(f"{d.name}/{n}")
    if _sha(sums.encode()) not in (d / "ISSUE_ROOT.txt").read_text():
        bad.append(f"{d.name}/ISSUE_ROOT.txt")
    return bad


def all_issues(base: Path = LIVE, kinds=("issues", "practice")) -> list[Path]:
    return sorted(p for k in kinds if (base / k).exists() for p in (base / k).iterdir() if (p / "SHA256SUMS").exists())


def guard_registered() -> dict:
    lk = lock()
    if not lk.get("osf_url"):
        raise SystemExit("blocked: study 2 is not registered yet (global/config/study2_lock.yaml has no osf_url)")
    if lk.get("code_sha256") != fingerprint()[0]:
        raise SystemExit("blocked: the code is not the registered study-2 code (fingerprint differs from study2_lock.yaml)")
    return lk


def score(targets: pd.DataFrame, fetched: str, base: Path = LIVE, quantiles=None) -> pd.DataFrame:
    """Score every sealed forecast that is old enough; keep earlier scores unchanged (first valid score wins).
    targets: columns corridor, month, crossings."""
    from mews import metrics
    fetched_d = pd.Timestamp(fetched)
    store = base / "scores.csv"
    old = pd.read_csv(store, parse_dates=["origin", "target_month"]) if store.exists() else pd.DataFrame()
    done = set(zip(old["issue"], old["corridor"], old["model"], old["h"])) if not old.empty else set()
    t = targets.dropna(subset=["crossings"]).rename(columns={"month": "target_month", "crossings": "y"})
    rows = []
    for d in all_issues(base):
        if verify_issue(d):
            raise SystemExit(f"seal check failed for {d}: not scoring anything")
        fc = pd.read_csv(d / "forecasts.csv", parse_dates=["origin", "target_month"])
        qcols = [c for c in fc.columns if c.startswith("q")]
        qs = quantiles or [float(c[1:]) for c in qcols]
        m = fc.merge(t[["corridor", "target_month", "y"]], on=["corridor", "target_month"])
        m = m[m["target_month"] + pd.DateOffset(months=3) <= fetched_d]
        issue = ("practice/" if d.parent.name == "practice" else "") + d.name
        m = m[[(issue, c, mo, h) not in done for c, mo, h in zip(m["corridor"], m["model"], m["h"])]]
        if m.empty:
            continue
        Q, y = m[qcols].to_numpy(float), m["y"].to_numpy(float)
        r = m[["corridor", "model", "h", "origin", "target_month", "y"]].copy()
        r.insert(0, "issue", issue)
        r["median"], r["lo80"], r["hi80"] = Q[:, qs.index(0.5)], Q[:, qs.index(0.1)], Q[:, qs.index(0.9)]
        r["wis"], r["cov80"] = metrics.wis(y, Q, qs), metrics.coverage(y, Q, qs, 0.8)
        r["scored_with_data_fetched"] = fetched
        rows.append(r)
    new = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    allr = pd.concat([old, new], ignore_index=True) if not new.empty else old
    if not new.empty:
        base.mkdir(parents=True, exist_ok=True)
        allr.to_csv(store, index=False, date_format="%Y-%m-%d")
    print(f"{len(new)} new scores, {len(allr)} in total")
    return allr


def ledger(base: Path = LIVE) -> pd.DataFrame:
    """One row per sealed issue: month, kind, seal fingerprint, routes, seal status. Feeds the public page."""
    rows = []
    for d in all_issues(base):
        man = json.loads((d / "issue_manifest.json").read_text())
        root = (d / "ISSUE_ROOT.txt").read_text().strip().split(": ")[-1]
        rows.append({"issue": d.name, "kind": d.parent.name, "sealed_utc": man["sealed_utc"], "seal_root_sha256": root,
                     "routes": len(man["newest_data_month_by_route"]), "forecast_rows": man["forecast_rows"],
                     "code_sha256": man["code_sha256"], "seal_ok": not verify_issue(d)})
    out = pd.DataFrame(rows)
    if not out.empty:
        base.mkdir(parents=True, exist_ok=True)
        out.to_csv(base / "LEDGER.csv", index=False)
    return out


def test_table(scores: pd.DataFrame, first: str, last: str, h: int = 3) -> pd.DataFrame:
    """The registered analysis table: real (not practice) issues first..last, horizon h.

    1. Truly future only: a forecast counts only if its target month had not ended when its issue was sealed
       (target month >= issue month; an issue is always sealed inside its own month).
    2. If a route's newest data month did not move between two issues, the same forecast would be counted
       twice: only the earliest issue keeps it.
    3. Forecasts are aligned by issue month (one time point per issue), so the 12 scored issues give at most
       12 points for each test."""
    s = scores[~scores["issue"].astype(str).str.startswith("practice/") & (scores["h"] == h)].copy()
    s = s[(s["issue"] >= first) & (s["issue"] <= last)]
    issue_month = pd.PeriodIndex(s["issue"], freq="M").to_timestamp()
    s = s[pd.to_datetime(s["target_month"]).to_numpy() >= issue_month.to_numpy()]
    s = s.sort_values("issue").drop_duplicates(["corridor", "model", "h", "origin"], keep="first")
    s["true_origin"] = s["origin"]
    s["origin"] = pd.PeriodIndex(s["issue"], freq="M").to_timestamp()
    return s


def registered_test(base: Path = LIVE, interim: bool = False, today: dt.date | None = None) -> dict:
    """G1 to G5 on the scored issues, exactly as registered. Before the final analysis date (first day of
    the 6th month after the last scored issue) it refuses unless --interim, and an interim result says so."""
    from mews_global import gtests, study2
    lk = guard_registered()
    first, last = lk["first_scored_issue"], lk["last_scored_issue"]
    final_date = (pd.Period(last, freq="M") + 6).to_timestamp().date()
    today = today or dt.date.today()
    if today < final_date and not interim:
        raise SystemExit(f"the registered analysis runs on or after {final_date}; use --interim for a labelled preview")
    st = study2.settings()
    sc = pd.read_csv(base / "scores.csv", parse_dates=["origin", "target_month"])
    t = test_table(sc, first, last, st["primary_horizon"])
    expected = [str(p) for p in pd.period_range(first, last, freq="M")]
    sealed = {d.name for d in all_issues(base, ("issues",))}
    res = gtests.run_registered(t, st, lk["scored_routes"], lk["short_history_routes"])
    out = {"status": "INTERIM (not the registered result)" if today < final_date else "REGISTERED RESULT",
           "run_on": str(today), "final_analysis_date": str(final_date), "osf_url": lk["osf_url"],
           "code_sha256": fingerprint()[0], "issues_expected": expected,
           "issues_missing": [m for m in expected if m not in sealed],
           "scored_forecasts_primary": int(((t["model"] == st["primary_model"]) & t["corridor"].isin(lk["scored_routes"])).sum()),
           "tests": res}
    base.mkdir(parents=True, exist_ok=True)
    (base / ("TEST_INTERIM.json" if today < final_date else "TEST_RESULT.json")).write_text(json.dumps(out, indent=1, default=str))
    return out


def missing_routes(fc: pd.DataFrame, expected: list[str], model: str, h: int) -> list[str]:
    """Expected routes without a complete forecast of `model` at horizon `h` in this issue."""
    q = [c for c in fc.columns if c.startswith("q")]
    ok = fc[(fc["model"] == model) & (fc["h"] == h)].dropna(subset=q)
    return sorted(set(expected) - set(ok["corridor"]))


def make_issue(month: str, targets_csv: Path, panel_csv: Path, practice: bool, base: Path = LIVE,
               allow_partial: bool = False, now: dt.datetime | None = None) -> Path:
    """Seal the issue of `month`. Only inside that month (UTC). Without allow_partial the issue is sealed only
    if every expected route has a fresh forecast of the primary model at the primary horizon (exit code 4
    otherwise, nothing written), so that a source that is down for a few days does not cost a route its month;
    the last runs of the month use allow_partial and seal what there is, listing the missing routes."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if month != f"{now:%Y-%m}":
        raise SystemExit(f"an issue can only be sealed inside its own month (UTC): asked {month}, now {now:%Y-%m}")
    if issue_dir(month, practice, base).exists():
        raise SystemExit("this month is already sealed")
    lk = {} if practice else guard_registered()
    import run_study2 as r2
    from mews_global import study2
    cfg, st = r2.load_config_study2(), study2.settings()
    if st["primary_model"] not in study2.VARIANTS:
        raise SystemExit("blocked: primary_model is not fixed in global/config/study2.yaml")
    panel = pd.read_csv(panel_csv, parse_dates=["month"])
    fc = study2.issue_forecasts(panel, cfg, st, cfg["project"]["seed"])
    expected = sorted(cfg["corridors"]) if practice else sorted(lk["scored_routes"])
    missing = missing_routes(fc, expected, st["primary_model"], st["primary_horizon"]) if not fc.empty else expected
    if missing and not allow_partial:
        print(f"not sealed: no fresh forecast for {missing}; a later run this month tries again (or seals with --allow-partial)")
        raise SystemExit(4)
    rep = panel_csv.parent / "prepare_report.json"
    prep = json.loads(rep.read_text(encoding="utf-8")) if rep.exists() else {}
    meta = {"primary_model": st["primary_model"], "snapshot": prep.get("snapshot", "not recorded"),
            "snapshot_sha256": prep.get("snapshot_sha256", "not recorded"), "panel_sha256": _sha(panel_csv.read_bytes()),
            "targets_sha256": _sha(targets_csv.read_bytes()), "routes_expected": expected, "routes_missing": missing,
            "sealed_with_allow_partial": bool(allow_partial), "osf_url": lk.get("osf_url", ""),
            "dropped_incomplete_months": prep.get("dropped_months", "not recorded")}
    return seal(fc, month, practice, meta, base)


def main() -> int:
    ap = argparse.ArgumentParser(description="MEWS study-2 monthly routine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fingerprint")
    a = sub.add_parser("issue")
    a.add_argument("--month", required=True); a.add_argument("--targets", type=Path, required=True)
    a.add_argument("--panel", type=Path, required=True); a.add_argument("--practice", action="store_true")
    a.add_argument("--allow-partial", action="store_true")
    sub.add_parser("verify")
    s = sub.add_parser("score"); s.add_argument("--targets", type=Path, required=True); s.add_argument("--fetched", required=True)
    sub.add_parser("ledger")
    sub.add_parser("ready")
    tt = sub.add_parser("test"); tt.add_argument("--interim", action="store_true")
    args = ap.parse_args()
    if args.cmd == "fingerprint":
        print(fingerprint()[0])
    elif args.cmd == "issue":
        make_issue(args.month, args.targets, args.panel, args.practice, allow_partial=args.allow_partial)
    elif args.cmd == "verify":
        bad = [b for d in all_issues() for b in verify_issue(d)]
        print(f"{len(all_issues())} sealed issues checked, {len(bad)} problems" + ("".join("\n  " + b for b in bad)))
        return 1 if bad else 0
    elif args.cmd == "score":
        score(pd.read_csv(args.targets, parse_dates=["month"]), args.fetched)
    elif args.cmd == "ledger":
        print(ledger().to_string(index=False))
    elif args.cmd == "ready":
        try:
            lk = guard_registered()
        except SystemExit as e:
            print(e)
            return 1
        print(f"ready: registered at {lk['osf_url']}, code matches")
    elif args.cmd == "test":
        r = registered_test(interim=args.interim)
        print(json.dumps({k: v for k, v in r.items() if k != "tests"}, indent=1))
        for k, v in r["tests"].items():
            print(f"{k}: p={v.get('p')} p_holm={v.get('p_holm')} reject={v.get('reject')} n={v.get('n')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
