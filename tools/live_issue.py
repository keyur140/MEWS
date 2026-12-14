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
  python tools/live_issue.py ready
      Says whether the live stage may start (exit code 0) or why not (exit code 3). Used by the monthly workflow.

Refuses to make a counted issue before the study is registered on OSF, the registered (confirmatory)
run exists, and the code fingerprint equals the registered one.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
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


def seal(run: Path, month: str, practice: bool = False, base: Path = LIVE) -> Path:
    out = issue_dir(month, practice, base)
    if out.exists():
        raise SystemExit(f"{out} already exists: a sealed issue is never made again or changed")
    man = json.loads((run / "manifest.json").read_text())
    fc = pd.read_csv(run / "tables" / "forecasts_latest.csv", parse_dates=["origin", "target_month"])
    last = fc["origin"].max()
    if (fc["target_month"] <= last).any():
        raise SystemExit("forecast table holds months that are not in the future of its own data: not sealing")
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


def score(targets_csv: Path, fetched: str, base: Path = LIVE) -> pd.DataFrame:
    """Vintage rule: target month T is scored only with data fetched on or after the first day of T + 3 months.
    The first valid score of a forecast is kept and never replaced."""
    t = pd.read_csv(targets_csv, parse_dates=["month"])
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
             "at least two months old it is compared with the locked forecast.", ""]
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


def make_issue(month: str, snapshot: Path | None, practice: bool, use_llm: bool) -> Path:
    if issue_dir(month, practice).exists():
        raise SystemExit("this month is already sealed")
    guard_registered()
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
    run = pipeline.run(stage="confirmatory", snapshot=snapshot.resolve() if snapshot else None, use_llm=None if use_llm else False)
    return seal(Path(run), month, practice)


def main() -> int:
    ap = argparse.ArgumentParser(description="MEWS live monthly routine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("issue"); a.add_argument("--month", required=True); a.add_argument("--snapshot", type=Path)
    a.add_argument("--practice", action="store_true"); a.add_argument("--no-llm", action="store_true")
    b = sub.add_parser("seal"); b.add_argument("run", type=Path); b.add_argument("--month", required=True); b.add_argument("--practice", action="store_true")
    c = sub.add_parser("score"); c.add_argument("--targets", type=Path, required=True); c.add_argument("--fetched", required=True)
    sub.add_parser("verify")
    sub.add_parser("ready")
    x = ap.parse_args()
    if x.cmd == "ready":
        try:
            guard_registered()
        except SystemExit as e:
            print(f"live stage not started: {e}")
            return 3
        print("live stage may run: registered, registered test done, code is the registered code")
        return 0
    if x.cmd == "issue":
        make_issue(x.month, x.snapshot, x.practice, not x.no_llm)
    elif x.cmd == "seal":
        if not x.practice:
            guard_registered()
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
