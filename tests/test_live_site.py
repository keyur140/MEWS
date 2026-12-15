# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Live sealing, vintage scoring and the public track-record page (tools/, outside the code fingerprint)."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build_site  # noqa: E402
import live_issue  # noqa: E402

Q = ["q0.025", "q0.05", "q0.1", "q0.25", "q0.5", "q0.75", "q0.9", "q0.95", "q0.975"]


def _run(tmp, stage="exploratory", last="2018-12-01", y_after_lock=False):
    run = tmp / "run"
    (run / "tables").mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"run_id": "r1", "stage": stage, "code_sha256": "c" * 64, "data_snapshot_sha256": "d" * 64}))
    (run / "config_effective.json").write_text(json.dumps({"holdout": {"start": "2019-01"}, "corridors": {"A": {"label": "Route A", "kind": "sea"}}, "_run": {"llm": "off"}}))
    last = pd.Timestamp(last)
    lat = [{"corridor": "A", "origin": last, "target_month": last + pd.DateOffset(months=h), "h": h, **{q: 100 + i * 10 for i, q in enumerate(Q)}} for h in (1, 3)]
    pd.DataFrame(lat).to_csv(run / "tables" / "forecasts_latest.csv", index=False)
    bt = []
    for model in ("ensemble", "seasonal_naive"):
        for t in pd.date_range("2018-01-01", "2019-02-01" if y_after_lock else "2018-12-01", freq="MS"):
            bt.append({"corridor": "A", "kind": "sea", "origin": t - pd.DateOffset(months=3), "target_month": t, "y": 150.0, "model": model, "h": 3, **{q: 100 + i * 10 for i, q in enumerate(Q)}})
    pd.DataFrame(bt).to_csv(run / "tables" / "forecasts_backtest.csv.gz", index=False)
    pd.DataFrame([{"corridor": "A", "h": 3, "model": m, "n": 12, "wis": w, "cov80": 0.8, "cov95": 0.9, "skill_vs_naive": s}
                  for m, w, s in (("ensemble", 8.0, 0.2), ("seasonal_naive", 10.0, 0.0))]).to_csv(run / "tables" / "scores_summary.csv", index=False)
    pd.DataFrame([{"corridor": "X>Y", "origin": last, "target_month": last + pd.DateOffset(months=6), "h": 6, **{q: 50.0 for q in Q},
                   "origin_iso3": "X", "destination": "Y", "skill": 0.1, "label": "forecast"}]).to_csv(run / "tables" / "od_latest.csv", index=False)
    return run


def test_seal_is_checked_and_never_remade(tmp_path):
    run = _run(tmp_path)
    d = live_issue.seal(run, "2019-01", practice=True, base=tmp_path / "live")
    assert live_issue.verify_issue(d) == []
    with pytest.raises(SystemExit):
        live_issue.seal(run, "2019-01", practice=True, base=tmp_path / "live")
    f = d / "forecasts.csv"
    f.write_text(f.read_text().replace("140", "141"))
    assert live_issue.verify_issue(d) == ["2019-01/forecasts.csv"]


def test_counted_issue_needs_fresh_data(tmp_path):
    with pytest.raises(SystemExit):
        live_issue.seal(_run(tmp_path), "2027-03", practice=False, base=tmp_path / "live")


def test_vintage_rule_and_first_score_is_kept(tmp_path):
    run = _run(tmp_path, stage="confirmatory", last="2027-02-01")
    live_issue.seal(run, "2027-03", base=tmp_path / "live")
    t = tmp_path / "targets.csv"
    pd.DataFrame({"corridor": "A", "month": ["2026-03-01", "2027-03-01", "2027-05-01"], "crossings": [120.0, 150.0, 500.0]}).to_csv(t, index=False)
    assert live_issue.score(t, "2027-05-31", base=tmp_path / "live").empty  # March is not 2 full months old yet
    r = live_issue.score(t, "2027-06-01", base=tmp_path / "live")
    assert len(r) == 1 and bool(r["inside80"].iloc[0]) and r["abs_err_benchmark"].iloc[0] == 30.0
    pd.DataFrame({"corridor": "A", "month": ["2026-03-01", "2027-03-01", "2027-05-01"], "crossings": [120.0, 999.0, 500.0]}).to_csv(t, index=False)
    r = live_issue.score(t, "2027-08-01", base=tmp_path / "live")
    assert r.loc[r["target_month"].astype(str).str.startswith("2027-03"), "y"].iloc[0] == 150.0  # first score kept
    assert len(r) == 2 and not bool(r["inside80"].iloc[1])
    assert "2027-03" in (tmp_path / "live" / "LIVE_RESULTS.md").read_text()


def test_site_builds_and_never_shows_locked_outcomes(tmp_path):
    d = build_site.build([_run(tmp_path)], tmp_path / "site")
    assert d["status"] == "practice" and len(d["routes"]["A"]["track"]["3"]) == 12
    html = (tmp_path / "site" / "index.html").read_text()
    assert "/*__DATA__*/null" not in html and "Route A" in html
    with pytest.raises(SystemExit):
        build_site.build([_run(tmp_path / "x", y_after_lock=True)], tmp_path / "site2")


def test_first_counted_live_month_is_the_month_after_the_registered_test():
    assert live_issue.first_live_month("20261215T004757Z_confirmatory") == "2027-01"
    assert live_issue.first_live_month("20270331T235959Z_confirmatory") == "2027-04"
    assert live_issue.first_live_month("") is None and live_issue.first_live_month(None) is None


def test_seal_accepts_routes_with_different_newest_months(tmp_path):
    run = _run(tmp_path, stage="confirmatory", last="2027-02-01")
    f = run / "tables" / "forecasts_latest.csv"
    fc = pd.read_csv(f)
    late = fc.assign(corridor="B", origin="2026-12-01", target_month=["2027-01-01", "2027-03-01"])  # B's data end two months earlier
    pd.concat([fc, late]).to_csv(f, index=False)
    d = live_issue.seal(run, "2027-03", practice=True, base=tmp_path / "live")
    man = json.loads((d / "issue_manifest.json").read_text())
    assert man["newest_data_month"] == "2027-02" and man["newest_data_month_by_route"] == {"A": "2027-02", "B": "2026-12"}
    bad = pd.concat([fc, fc.assign(corridor="C", target_month="2027-01-01")])  # a "forecast" for a month before its own data end
    bad.to_csv(f, index=False)
    with pytest.raises(SystemExit):
        live_issue.seal(run, "2027-04", practice=True, base=tmp_path / "live")


def test_monthly_plan_practice_then_counted(tmp_path):
    base = tmp_path / "live"
    assert live_issue.plan("2026-11", base, first="2027-01")[0] == "none"
    assert live_issue.plan("2026-12", base, first="2027-01")[0] == "practice"
    (base / "practice" / "2026-12").mkdir(parents=True)
    assert live_issue.plan("2026-12", base, first="2027-01")[0] == "none"  # a sealed month is never made again
    assert live_issue.plan("2027-01", base, first="2027-01")[0] == "live"
    (base / "issues" / "2027-01").mkdir(parents=True)
    assert live_issue.plan("2027-01", base, first="2027-01")[0] == "none"
