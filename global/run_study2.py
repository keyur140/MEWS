# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Study 2: data fetch, data preparation for the monthly issue, and the development back-test.

  python global/run_study2.py fetch [RAW_ROOT]                 -> new snapshot data/raw/<UTC>_study2 (SHA-256 sealed)
  python global/run_study2.py prepare SNAPSHOT OUT_DIR         -> OUT_DIR/panel.csv and OUT_DIR/targets.csv
  python global/run_study2.py backtest SNAPSHOT OUT_DIR [--horizons 3] [--all-years --study1-run ID] [--from YYYY-MM]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import run_global_exploratory as rge  # noqa: E402
from mews import evaluate  # noqa: E402
from mews.features import apply_holdout, corridor_panel  # noqa: E402
from mews.integrity import verify_sha256sums  # noqa: E402
from mews.pipeline import ROOT, load_processed  # noqa: E402
from mews_global import study2  # noqa: E402
from mews_global.parsers import parse_mexico_upm, parse_panama_darien  # noqa: E402

import yaml  # noqa: E402

ROUTES2 = yaml.safe_load((HERE / "config" / "study2_routes.yaml").read_text(encoding="utf-8"))["corridors"]


def load_config_study2() -> dict:
    """Study-1 configuration plus the study-2 routes (in memory; study-1 files are not changed)."""
    from mews import config as mconfig
    cfg = mconfig.load_config()
    cfg["corridors"].update(ROUTES2)
    cfg["study2"] = {"added_routes": sorted(ROUTES2)}
    return cfg


def uk_last_day(folder: Path) -> pd.Timestamp | None:
    """Last day covered by the UK daily small-boat file (None if not found)."""
    from mews.data import harmonise as mh
    last = None
    for f in sorted(folder.glob("*")) if folder.exists() else []:
        if f.suffix.lower() not in (".ods", ".xlsx", ".csv"):
            continue
        try:
            sheets = mh._read_any(f)
        except Exception:  # noqa: BLE001
            continue
        for sname, raw in sheets.items():
            df = mh._header_at(raw, r"^date$") if sname != "csv" else raw
            if df is None:
                continue
            col = next((c for c in df.columns if str(c).lower() == "date"), None)
            if col is None:
                continue
            d = pd.to_datetime(df[col], errors="coerce", dayfirst=True).max()
            if pd.notna(d) and (last is None or d > last):
                last = d
    return last


def complete_months(t: pd.DataFrame, taken: pd.Timestamp, uk_last: pd.Timestamp | None) -> tuple[pd.DataFrame, list[dict]]:
    """Complete months only (author's rule, 2026-12-15, same as study 1's live routine):
    1. a month that had not ended when the snapshot was taken is dropped;
    2. a month of a daily source (UK) is dropped unless the file covers its last day;
    3. a route's newest months are dropped if they are exactly 0 after 12 months all above 0 (a country has not
       reported yet).
    Every dropped month is returned so that it can be listed in the issue."""
    t = t.copy()
    dropped = []

    def drop(mask, why):
        nonlocal t
        for _, r in t[mask].iterrows():
            dropped.append({"corridor": r["corridor"], "month": f"{r['month']:%Y-%m}", "value": r["crossings"], "why": why})
        t = t[~mask]
    drop(t["month"] >= taken.to_period("M").to_timestamp(), "month not finished when the data were downloaded")
    if uk_last is not None:
        drop((t["corridor"] == "UK_CHANNEL") & (t["month"] + pd.offsets.MonthEnd(0) > uk_last.normalize()),
             f"daily file ends {uk_last:%Y-%m-%d}, before the month's last day")
    for c, g in t.dropna(subset=["crossings"]).sort_values("month").groupby("corridor"):
        v, k = g["crossings"].to_numpy(), 0
        while k < len(v) and v[len(v) - 1 - k] == 0:
            k += 1                                       # k = length of the run of zeros at the end
        if k and len(v) >= k + 12 and (v[len(v) - k - 12:len(v) - k] > 0).all():
            drop((t["corridor"] == c) & t["month"].isin(g["month"].iloc[-k:]), "0 after 12 months above 0 (not reported yet)")
    return t.reset_index(drop=True), dropped


def harmonise_study2(snapshot: Path, cfg: dict, out_dir: Path, last_year: int | None = None) -> dict:
    """Study-1 harmonisation, then the Mexico and Darién series appended to targets.csv."""
    from mews.data import harmonise as mh
    rep = mh.harmonise(snapshot, cfg, out_dir)
    t = pd.read_csv(out_dir / "targets.csv", parse_dates=["month"])
    for route, folder, fn in (("MEXICO_SOUTHERN", "mexico_upm", parse_mexico_upm), ("DARIEN_GAP", "panama_snm", parse_panama_darien)):
        if not (snapshot / folder).exists():
            rep.setdefault("issues", []).append({"source": folder, "severity": "error", "message": "folder missing"})
            continue
        s, problems = fn(snapshot / folder, last_year=last_year)
        for msg in problems:
            rep.setdefault("issues", []).append({"source": folder, "severity": "warning", "message": msg})
        if not s.empty:
            s.insert(0, "corridor", route)
            t = pd.concat([t[t["corridor"] != route], s], ignore_index=True)
    taken = pd.Timestamp(re.match(r"(\d{8})", snapshot.name).group(1))
    t, dropped = complete_months(t, taken, uk_last_day(snapshot / "uk_small_boats"))
    for d in dropped:
        rep.setdefault("issues", []).append({"source": "targets", "severity": "info", "message": f"dropped {d['corridor']} {d['month']}: {d['why']}"})
    rep["dropped_months"] = dropped
    t.to_csv(out_dir / "targets.csv", index=False)
    return rep


def fetch(raw_root: Path) -> Path:
    """Every study-1 source (with its fallbacks), then the Mexico and Panama sources. Failures are logged, never hidden."""
    import datetime as dt

    from mews.data import sources as msrc
    from mews.integrity import write_sha256sums
    from mews_global import fetchers
    cfg = load_config_study2()
    now = dt.datetime.now(dt.timezone.utc)
    snap = raw_root / f"{now:%Y%m%dT%H%M%SZ}_study2"
    snap.mkdir(parents=True)
    msrc.fetch_all(cfg, snap)
    log = {}
    for name, fn in (("mexico_upm", lambda: fetchers.fetch_mexico_upm(2009, now.year, snap / "mexico_upm")),
                     ("panama_snm", lambda: fetchers.fetch_panama_darien(snap / "panama_snm"))):
        try:
            log[name] = fn()
        except Exception as exc:  # noqa: BLE001 - recorded; the route is then skipped as stale
            log[name] = {"status": "failed", "error": repr(exc)[:300]}
    (snap / "fetch_log_study2.json").write_text(json.dumps(log, indent=1, default=str), encoding="utf-8")
    print("snapshot", snap, "fingerprint", write_sha256sums(snap))
    return snap


def prepare(snap: Path, out: Path) -> tuple[Path, Path]:
    """Harmonise a sealed snapshot into the panel (crossings + predictors) and the targets table for scoring."""
    ok, problems = verify_sha256sums(snap)
    if not ok:
        raise SystemExit(f"snapshot seal check failed: {problems[:3]}")
    cfg = load_config_study2()
    proc = ROOT / "data" / "processed" / snap.name
    rep = harmonise_study2(snap, cfg, proc)
    panel = corridor_panel(load_processed(proc), cfg)
    out.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out / "panel.csv", index=False)
    panel[["corridor", "month", "crossings"]].dropna().to_csv(out / "targets.csv", index=False)
    import hashlib
    fp = hashlib.sha256((snap / "SHA256SUMS").read_bytes()).hexdigest()
    (out / "prepare_report.json").write_text(json.dumps({"snapshot": snap.name, "snapshot_sha256": fp, **rep}, indent=1, default=str),
                                             encoding="utf-8")
    return out / "panel.csv", out / "targets.csv"


def main(argv):
    """backtest SNAPSHOT OUT [--horizons 1,3] [--all-years [--study1-run RUN_ID]] [--from YYYY-MM]

    Without --all-years: study-1 configuration with the 3 exploratory routes, targets from the study-1 lock
    month onward hidden (the December 2026 development run). With --all-years (allowed only after study 1's
    registered test was run): the study-2 routes, every month in the snapshot, evaluation from --from."""
    if argv and argv[0] == "fetch":
        fetch(Path(argv[1]).resolve() if len(argv) > 1 else ROOT / "data" / "raw")
        return 0
    if len(argv) == 3 and argv[0] == "prepare":
        print(*prepare(Path(argv[1]).resolve(), Path(argv[2]).resolve()))
        return 0
    if len(argv) < 3 or argv[0] != "backtest":
        print(__doc__)
        return 2
    snap, out = Path(argv[1]).resolve(), Path(argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    allyears = "--all-years" in argv
    st = study2.settings()
    if "--horizons" in argv:
        st["horizons"] = [int(x) for x in argv[argv.index("--horizons") + 1].split(",")]
    ok, problems = verify_sha256sums(snap)
    assert ok, problems[:3]
    proc = ROOT / "data" / "processed" / snap.name
    if allyears:
        lock = yaml.safe_load((ROOT / "config" / "prereg_lock.yaml").read_text()) or {}
        s1 = lock.get("confirmatory_run") or (argv[argv.index("--study1-run") + 1] if "--study1-run" in argv else "")
        if not s1:
            raise SystemExit("blocked: name study 1's finished registered run (config/prereg_lock.yaml or --study1-run)")
        cfg = load_config_study2()
        harmonise_study2(snap, cfg, proc)
        panel = corridor_panel(load_processed(proc), cfg)
        dev_from = pd.Timestamp((argv[argv.index("--from") + 1] if "--from" in argv else "2014-01") + "-01")
        eval_to = panel.dropna(subset=["crossings"])["month"].max()
        hidden = None
    else:
        cfg = rge.load_config_global()
        rge.harmonise_global(snap, cfg, proc)
        panel, hidden = apply_holdout(corridor_panel(load_processed(proc), cfg), cfg["holdout"]["start"])
        dev_from = pd.Timestamp(cfg["evaluation"]["dev_first_target"] + "-01")
        eval_to = hidden - pd.DateOffset(months=1)
    fc = study2.backtest(panel, cfg, st, dev_from, eval_to, cfg["project"]["seed"])
    tag = ("all_" if allyears else "") + "h" + "-".join(map(str, st["horizons"]))
    fc.to_csv(out / f"forecasts_{tag}.csv.gz", index=False)
    sc = evaluate.score(fc, cfg, evaluate.corridor_scales(panel, dev_from))
    sc.to_csv(out / f"scores_{tag}.csv.gz", index=False)
    summ = evaluate.summary_table(sc)
    summ.to_csv(out / f"summary_{tag}.csv", index=False)
    panel.to_csv(out / f"panel_{tag}.csv.gz", index=False)
    (out / f"meta_{tag}.json").write_text(json.dumps({"snapshot": snap.name, "all_years": allyears,
                                                    "study1_registered_run": s1 if allyears else None,
                                                    "hidden_from": str(hidden.date()) if hidden is not None else None,
                                                    "eval_from": str(dev_from.date()), "eval_to": str(eval_to.date()),
                                                    "settings": st, "routes": sorted(panel["corridor"].unique())}, indent=1))
    print(summ.pivot_table(index=["h", "corridor"], columns="model", values="skill_vs_naive").round(3).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
