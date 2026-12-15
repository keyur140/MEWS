# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Live monthly routine (docs/LIVE_PROTOCOL.md). Outside the code fingerprint; uses the registered code unchanged.

  python tools/live_issue.py issue --month 2027-03 [--snapshot DIR] [--practice] [--no-llm]
      Runs the registered pipeline on a fresh snapshot and SEALS that month's forecasts in
      live/issues/2027-03/ (SHA256SUMS + ISSUE_ROOT.txt). A sealed month is never made again.
  python tools/live_issue.py seal RUN_DIR --month 2027-03 [--practice]
      Seals the forecasts of a run that already exists.
  python tools/live_issue.py score --targets data/processed/<snapshot>/targets.csv --fetched 2027-08-02
      Checks every sealed forecast whose month is old enough (2 full months, the vintage rule).
  python tools/live_issue.py verify
      Re-checks every seal.
  python tools/live_issue.py plan --month 2027-03
      Prints what the monthly workflow should do this month: mode=live (a counted issue), mode=practice (a practice
      issue, only before the first live month) or mode=none, with the reason. Exit code 0.
  python tools/live_issue.py ready [--month 2027-03]
      Says whether the live stage may start (exit code 0) or why not (exit code 3). With --month, also whether that
      month may get a counted issue. Used by the monthly workflow.

Complete months only (issue 30; the author's rule, chosen on 15 December 2026 before the first counted issue): a
route's newest month is left out of an issue if it is not complete yet, that is (1) still in progress, or not covered
to its last day, in a source made of daily rows (UK small boats), or (2) shown as exactly 0 while each of the 12
months before it is above 0 (a month the country has not reported yet). Every left-out month is listed in the issue
(issue_manifest.json, "months_left_out") and in its report. The same rule is applied to the numbers used for scoring.
The registered code itself is unchanged: the rule trims the input table before the registered pipeline reads it.

Refuses to make a counted issue before the study is registered on OSF, the registered (confirmatory)
run exists, and the code fingerprint equals the registered one. Counted issues start the month after the
registered test (docs/LIVE_PROTOCOL.md, order of the study, step 4); an earlier month can only be a practice issue.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
LIVE = ROOT / "live"
VINTAGE_MONTHS = 2
COPY = {"forecasts_latest.csv": "forecasts.csv", "od_latest.csv": "forecasts_country_pairs.csv",
        "early_warning.csv": "early_warning.csv"}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def issue_dir(month: str, practice: bool, base: Path = LIVE) -> Path:
    pd.Period(month, freq="M")  # validates YYYY-MM
    return base / ("practice" if practice else "issues") / month


DAILY_SOURCES = {"UK_CHANNEL": "uk_small_boats"}  # routes whose monthly totals are sums of daily rows (raw snapshot folder)
ZERO_LOOKBACK = 12  # months before a newest zero that must all be above 0 for the zero to count as "not reported yet"
RULE = "complete months only (issue 30; docs/LIVE_PROTOCOL.md)"


def daily_last_day(folder: Path) -> pd.Timestamp | None:
    """Newest date of the daily table that the harmoniser uses for a source: the same choice as the registered
    parse_uk (the readable table with the most rows that have a date and an arrivals number). None when the folder
    is missing or its table is not daily (one row per month), so the rule does not apply."""
    from mews.data.harmonise import _header_at, _read_any  # registered readers, used unchanged
    if not folder.exists():
        return None
    best = None
    for f in sorted(folder.glob("*")):
        if f.suffix.lower() not in (".ods", ".xlsx", ".csv"):
            continue
        try:
            sheets = _read_any(f)
        except Exception:  # noqa: BLE001  (the harmoniser reports unreadable files itself)
            continue
        for sname, raw in sheets.items():
            df = _header_at(raw, r"^date$") if sname != "csv" else raw
            if df is None:
                continue
            cols = {c.lower(): c for c in df.columns}
            dcol = cols.get("date")
            vcol = next((cols[c] for c in cols if re.search(r"migrants|people|arriv", c)), None)
            if not dcol or not vcol:
                continue
            d = pd.to_datetime(df[dcol], errors="coerce")
            v = pd.to_numeric(df[vcol], errors="coerce")
            d = d[d.notna() & v.notna()]
            if len(d) and (best is None or len(d) > best[0]):
                best = (len(d), d)
    if best is None:
        return None
    d = best[1]
    if d.dt.to_period("M").value_counts().median() <= 1:  # one row per month: not a daily table
        return None
    return d.max().normalize()


def complete_months(targets: pd.DataFrame, snapshot: Path | None) -> tuple[pd.DataFrame, list[dict]]:
    """Leave out each route's newest months that are not complete yet (see the module notes). Returns the trimmed
    table and one record per left-out month."""
    t = targets.copy()
    t["month"] = pd.to_datetime(t["month"])
    left: list[dict] = []
    drop = pd.Series(False, index=t.index)
    for route, folder in DAILY_SOURCES.items():  # (1) month in progress in a daily source
        last = daily_last_day(snapshot / folder) if snapshot is not None else None
        if last is None:
            continue
        sel = (t["corridor"] == route) & (t["month"] + pd.offsets.MonthEnd(0) > last)
        for i in t.index[sel]:
            m = t.at[i, "month"]
            covered = max(0, (last - m).days + 1)
            left.append({"route": route, "month": f"{m:%Y-%m}", "value_as_published": _num(t.at[i, "crossings"]),
                         "reason": f"not complete in the daily file, which ends on {last:%Y-%m-%d} ({covered} of {m.days_in_month} days)"})
        drop |= sel
    t = t[~drop]
    keep = []
    for route, g in t.groupby("corridor", sort=True):  # (2) newest months shown as 0 after 12 months above 0
        s = g.dropna(subset=["crossings"]).sort_values("month")
        zeros = []
        for _, r in s[::-1].iterrows():
            if r["crossings"] != 0:
                break
            zeros.append(r["month"])
        if zeros:
            first = min(zeros)
            before = s[(s["month"] < first) & (s["month"] >= first - pd.DateOffset(months=ZERO_LOOKBACK))]
            if len(before) == ZERO_LOOKBACK and (before["crossings"] > 0).all():
                for m in sorted(zeros):
                    left.append({"route": route, "month": f"{m:%Y-%m}", "value_as_published": 0,
                                 "reason": f"shown as 0 while each of the {ZERO_LOOKBACK} months before is above 0: not reported yet"})
                g = g[~g["month"].isin(zeros)]
        keep.append(g)
    out = pd.concat(keep).sort_index() if keep else t
    return out, sorted(left, key=lambda x: (x["route"], x["month"]))


def _num(x):
    return None if pd.isna(x) else (int(x) if float(x).is_integer() else float(x))


def seal(run: Path, month: str, practice: bool = False, base: Path = LIVE, left_out: list[dict] | None = None) -> Path:
    out = issue_dir(month, practice, base)
    if out.exists():
        raise SystemExit(f"{out} already exists: a sealed issue is never made again or changed")
    man = json.loads((run / "manifest.json").read_text())
    fc = pd.read_csv(run / "tables" / "forecasts_latest.csv", parse_dates=["origin", "target_month"])
    last = fc["origin"].max()  # newest data month over all routes (routes publish on different days, so each has its own origin)
    if (fc["target_month"] <= fc["origin"]).any():
        raise SystemExit("forecast table holds months that are not in the future of their own data: not sealing")
    if not practice and last < pd.Timestamp(month + "-01") - pd.DateOffset(months=6):
        raise SystemExit(f"newest data month {last:%Y-%m} is more than 6 months before the issue month {month}: fetch new data first")
    out.mkdir(parents=True)
    for src, dst in COPY.items():
        if (run / "tables" / src).exists():
            shutil.copy(run / "tables" / src, out / dst)
    (out / "issue_manifest.json").write_text(json.dumps({
        "issue_month": month, "practice": practice, "sealed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "run_id": man["run_id"], "stage": man["stage"], "synthetic_data": man.get("synthetic_data", False),
        "code_sha256": man["code_sha256"], "data_snapshot_sha256": man.get("data_snapshot_sha256"),
        "newest_data_month": f"{last:%Y-%m}", "forecast_rows": int(len(fc)),
        "newest_data_month_by_route": {c: f"{t:%Y-%m}" for c, t in fc.groupby("corridor")["origin"].max().items()},
        "complete_months_rule": RULE if left_out is not None else "not applied (sealed from an existing run)",
        "months_left_out": left_out if left_out is not None else [],
        "note": "Aggregate monthly totals per route or country pair only. PRACTICE issues are never counted." if practice
                else "Aggregate monthly totals per route or country pair only."}, indent=1), encoding="utf-8")
    names = sorted(p.name for p in out.iterdir())
    sums = "".join(f"{_sha(out / n)}  {n}\n" for n in names)
    (out / "SHA256SUMS").write_text(sums, encoding="utf-8")
    root = hashlib.sha256(sums.encode()).hexdigest()
    (out / "ISSUE_ROOT.txt").write_text(f"MEWS {'PRACTICE ' if practice else ''}issue {month}\nSHA-256 of SHA256SUMS: {root}\n", encoding="utf-8")
    print(f"sealed {out.relative_to(base.parent)}  root {root}")
    return out


def verify_issue(d: Path) -> list[str]:
    bad = []
    sums = (d / "SHA256SUMS").read_text(encoding="utf-8")
    for line in sums.splitlines():
        h, n = line.split("  ", 1)
        if not (d / n).exists() or _sha(d / n) != h:
            bad.append(f"{d.name}/{n}")
    if hashlib.sha256(sums.encode()).hexdigest() not in (d / "ISSUE_ROOT.txt").read_text():
        bad.append(f"{d.name}/ISSUE_ROOT.txt")
    return bad


def all_issues(base: Path = LIVE) -> list[Path]:
    return sorted(p for k in ("issues", "practice") if (base / k).exists() for p in (base / k).iterdir() if (p / "SHA256SUMS").exists())


def score(targets_csv: Path, fetched: str, base: Path = LIVE, snapshot: Path | None = None) -> pd.DataFrame:
    """Vintage rule: target month T is scored only with data fetched on or after the first day of T + 3 months.
    The first valid score of a forecast is kept and never replaced. Months that are not complete yet (the rule of
    complete months) are not used; they are scored at a later run once complete."""
    t = pd.read_csv(targets_csv, parse_dates=["month"])
    if snapshot is None:
        guess = ROOT / "data" / "raw" / targets_csv.resolve().parent.name
        snapshot = guess if guess.exists() else None
    t, left = complete_months(t, snapshot)
    for x in left:
        print(f"not scored yet (not complete): {x['route']} {x['month']}: {x['reason']}")
    actual = t.set_index(["corridor", "month"])["crossings"]
    fetched_d = pd.Timestamp(fetched)
    out_dir = base / "scores"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in all_issues(base):
        bad = verify_issue(d)
        if bad:
            raise SystemExit(f"seal broken, not scoring: {bad}")
        f = out_dir / f"scores_{d.parent.name}_{d.name}.csv"
        old = pd.read_csv(f, parse_dates=["target_month"]) if f.exists() else pd.DataFrame()
        done = set(zip(old["corridor"], old["target_month"])) if len(old) else set()
        fc = pd.read_csv(d / "forecasts.csv", parse_dates=["origin", "target_month"])
        new = []
        for _, r in fc.iterrows():
            key = (r["corridor"], r["target_month"])
            if key in done or key not in actual.index or pd.isna(actual[key]):
                continue
            if fetched_d < r["target_month"] + pd.DateOffset(months=VINTAGE_MONTHS + 1):
                continue
            y = float(actual[key])
            ly = (r["corridor"], r["target_month"] - pd.DateOffset(years=1))
            bench = float(actual[ly]) if ly in actual.index and ly[1] <= r["origin"] else float("nan")
            new.append({"issue": d.name, "practice": d.parent.name == "practice", "corridor": r["corridor"], "h": int(r["h"]),
                        "target_month": r["target_month"], "y": y, "q0.1": r["q0.1"], "q0.5": r["q0.5"], "q0.9": r["q0.9"],
                        "inside80": bool(r["q0.1"] <= y <= r["q0.9"]), "abs_err": abs(y - r["q0.5"]),
                        "abs_err_benchmark": abs(y - bench) if bench == bench else float("nan"),
                        "scored_with_data_fetched": fetched_d.strftime("%Y-%m-%d")})
        if new:
            allr = pd.concat([old, pd.DataFrame(new)], ignore_index=True)
            allr.to_csv(f, index=False)
        rows.append(pd.read_csv(f) if f.exists() else pd.DataFrame())
    res = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    write_results(res, base)
    return res


def write_results(res: pd.DataFrame, base: Path = LIVE) -> None:
    lines = ["# MEWS: live results so far", "",
             "Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · KP26 Research Lab", "",
             f"*Rebuilt {dt.date.today()} by `tools/live_issue.py score`. Descriptive only. Misses are shown as clearly as hits.*", "",
             "> **In easy words:** each month the forecasts are locked before the real numbers exist. When the official number is "
             "at least two months old it is compared with the locked forecast.", "",
             "**Live page:** https://keyur140.github.io/MEWS/ shows the newest sealed forecasts, every earlier issue (Ledger) and "
             "the track record month by month. The sealed files of every issue are in `live/issues/` and `live/practice/`.", ""]
    if res.empty:
        lines.append("No forecast is old enough to be checked yet.")
    else:
        g = res.groupby(["practice", "issue", "h"]).agg(checked=("y", "size"), inside=("inside80", "mean"), err=("abs_err", "mean"),
                                                         bench=("abs_err_benchmark", "mean")).reset_index()
        lines += ["| Issue | Counted | Months ahead | Checked | Inside the 8-in-10 range | Error vs simple benchmark |", "|---|---|---|---|---|---|"]
        for _, r in g.iterrows():
            rel = "n/a" if not r["bench"] or r["bench"] != r["bench"] else f"{100 * (r['err'] / r['bench'] - 1):+.0f}%"
            lines.append(f"| {r['issue']} | {'no (practice)' if r['practice'] else 'yes'} | {r['h']} | {r['checked']} | {100 * r['inside']:.0f}% | {rel} |")
    (base / "LIVE_RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def guard_registered() -> None:
    import yaml
    from mews.integrity import code_fingerprint
    lock = yaml.safe_load((ROOT / "config" / "prereg_lock.yaml").read_text()) or {}
    if not lock.get("osf_url"):
        raise SystemExit("blocked: the study is not registered yet (config/prereg_lock.yaml has no osf_url)")
    if lock.get("code_sha256") != code_fingerprint()[0]:
        raise SystemExit("blocked: the code is not the registered code (fingerprint differs from config/prereg_lock.yaml)")
    idx = ROOT / "runs" / "index.csv"
    if not lock.get("confirmatory_run") and not (idx.exists() and "confirmatory" in idx.read_text()):
        raise SystemExit("blocked: run the registered (confirmatory) test once before any live issue "
                         "(then write its run id into config/prereg_lock.yaml as confirmatory_run)")


def first_live_month(confirmatory_run: str) -> str | None:
    """The first month that may get a counted issue: the month after the registered test was run.

    The run id starts with its UTC start time (YYYYMMDDTHHMMSSZ_confirmatory), so the rule needs no extra setting."""
    m = re.match(r"(\d{4})(\d{2})\d{2}T\d{6}Z", str(confirmatory_run or ""))
    return str(pd.Period(f"{m.group(1)}-{m.group(2)}", freq="M") + 1) if m else None


def guard_month(month: str) -> None:
    import yaml
    lock = yaml.safe_load((ROOT / "config" / "prereg_lock.yaml").read_text()) or {}
    first = first_live_month(lock.get("confirmatory_run", ""))
    if first is None:
        raise SystemExit("blocked: config/prereg_lock.yaml has no confirmatory_run, so the first live month is not known")
    if pd.Period(month, freq="M") < pd.Period(first, freq="M"):
        raise SystemExit(f"blocked: counted live issues start in {first}, the month after the registered test; "
                         f"{month} can only be a practice issue (--practice)")


def plan(month: str, base: Path = LIVE, first: str | None = None) -> tuple[str, str]:
    """(mode, reason) for this month: 'live', 'practice' or 'none'. A practice issue is allowed only in the month of
    the registered test (the rehearsal before the first counted month)."""
    if first is None:
        import yaml
        try:
            guard_registered()
        except SystemExit as e:
            return "none", str(e)
        lock = yaml.safe_load((ROOT / "config" / "prereg_lock.yaml").read_text()) or {}
        first = first_live_month(lock.get("confirmatory_run", ""))
    if first is None:
        return "none", "config/prereg_lock.yaml has no confirmatory_run"
    if pd.Period(month, freq="M") < pd.Period(first, freq="M") - 1:
        return "none", f"{month} is before the registered test"
    if pd.Period(month, freq="M") >= pd.Period(first, freq="M"):
        if issue_dir(month, False, base).exists():
            return "none", f"issue {month} is already sealed"
        return "live", f"counted issue {month} (counted issues start {first})"
    if issue_dir(month, True, base).exists():
        return "none", f"practice issue {month} is already sealed; counted issues start {first}"
    return "practice", f"practice issue {month}, never counted (counted issues start {first})"


def make_issue(month: str, snapshot: Path | None, practice: bool, use_llm: bool) -> Path:
    if issue_dir(month, practice).exists():
        raise SystemExit("this month is already sealed")
    guard_registered()
    if not practice:
        guard_month(month)
    from mews import pipeline
    from mews.integrity import code_fingerprint, verify_sha256sums

    def check_live(stage, cfg, snap, synthetic):  # same checks as the registered run, except a NEW snapshot is expected
        ok, problems = verify_sha256sums(snap)
        if not ok:
            raise pipeline.StageError(f"Snapshot failed hash check: {problems[:5]}")
        if cfg["prereg"]["code_sha256"] != code_fingerprint()[0]:
            raise pipeline.StageError("Code is not the registered code.")
    pipeline.check_stage = check_live
    _Run = pipeline.Run
    pipeline.Run = lambda stage, cfg, snap, synthetic, label="": _Run(stage, cfg, snap, synthetic, "_".join(x for x in ("live", month, label) if x))
    snap = snapshot.resolve() if snapshot else pipeline.latest_snapshot()
    if snap is None:
        raise SystemExit("no data snapshot: run `python -m mews fetch` first")
    left_out: list[dict] = []
    _load = pipeline.load_processed

    def load_complete(proc):  # complete months only: trim the input table before the registered code reads it
        tables = _load(proc)
        if "targets" in tables:
            tables["targets"], lo = complete_months(tables["targets"], snap)
            left_out[:] = lo
            for x in lo:
                print(f"left out (not complete yet): {x['route']} {x['month']}: {x['reason']}")
        return tables
    pipeline.load_processed = load_complete
    run = pipeline.run(stage="confirmatory", snapshot=snap, use_llm=None if use_llm else False)
    return seal(Path(run), month, practice, left_out=left_out)


def main() -> int:
    ap = argparse.ArgumentParser(description="MEWS live monthly routine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("issue"); a.add_argument("--month", required=True); a.add_argument("--snapshot", type=Path)
    a.add_argument("--practice", action="store_true"); a.add_argument("--no-llm", action="store_true")
    b = sub.add_parser("seal"); b.add_argument("run", type=Path); b.add_argument("--month", required=True); b.add_argument("--practice", action="store_true")
    c = sub.add_parser("score"); c.add_argument("--targets", type=Path, required=True); c.add_argument("--fetched", required=True)
    sub.add_parser("verify")
    r = sub.add_parser("ready"); r.add_argument("--month")
    pl = sub.add_parser("plan"); pl.add_argument("--month", required=True)
    x = ap.parse_args()
    if x.cmd == "plan":
        mode, why = plan(x.month)
        print(f"mode={mode}\nreason={why}\nmonth={x.month}")
        return 0
    if x.cmd == "ready":
        try:
            guard_registered()
            if x.month:
                guard_month(x.month)
        except SystemExit as e:
            print(f"live stage not started: {e}")
            return 3
        print("live stage may run: registered, registered test done, code is the registered code"
              + (f", {x.month} may get a counted issue" if x.month else ""))
        return 0
    if x.cmd == "issue":
        make_issue(x.month, x.snapshot, x.practice, not x.no_llm)
    elif x.cmd == "seal":
        if not x.practice:
            guard_registered()
            guard_month(x.month)
        seal(x.run, x.month, x.practice)
    elif x.cmd == "score":
        guard_registered()  # outcomes of the locked years are never read before the registered test
        r = score(x.targets, x.fetched)
        print(f"{len(r)} forecasts scored in all; see live/LIVE_RESULTS.md")
    else:
        bad = [b for d in all_issues() for b in verify_issue(d)]
        print("all seals intact" if not bad else f"BROKEN: {bad}")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
