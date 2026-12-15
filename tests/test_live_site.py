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


def _uk_daily(folder: Path, last_day: str, daily: bool = True) -> None:
    folder.mkdir(parents=True)
    d = pd.date_range("2026-01-01", last_day, freq="D" if daily else "MS")
    pd.DataFrame({"Date": d.strftime("%Y-%m-%d"), "Migrants arrived": 10}).to_csv(folder / "small_boats.csv", index=False)


def test_complete_months_only(tmp_path):
    """Issue 30, the author's rule: a route's newest month is left out while it is not complete yet."""
    snap = tmp_path / "snap"
    _uk_daily(snap / "uk_small_boats", "2026-12-10")
    m = lambda a, b: pd.date_range(a, b, freq="MS")  # noqa: E731
    t = pd.concat([
        pd.DataFrame({"corridor": "UK_CHANNEL", "month": m("2026-01-01", "2026-12-01"), "crossings": 300.0}),
        pd.DataFrame({"corridor": "WESTERN_MED", "month": m("2025-09-01", "2026-10-01"), "crossings": [500.0] * 12 + [0.0, 0.0]}),
        pd.DataFrame({"corridor": "EASTERN_MED", "month": m("2025-10-01", "2026-10-01"), "crossings": [500.0, 0.0] + [500.0] * 10 + [0.0]}),
        pd.DataFrame({"corridor": "WESTERN_BALKANS", "month": m("2026-04-01", "2026-10-01"), "crossings": [50.0] * 6 + [0.0]}),
    ], ignore_index=True)
    out, left = live_issue.complete_months(t, snap)
    assert [(x["route"], x["month"]) for x in left] == [("UK_CHANNEL", "2026-12"), ("WESTERN_MED", "2026-09"), ("WESTERN_MED", "2026-10")]
    assert "10 of 31 days" in left[0]["reason"] and left[0]["value_as_published"] == 300
    newest = out.groupby("corridor")["month"].max().dt.strftime("%Y-%m").to_dict()
    assert newest == {"UK_CHANNEL": "2026-11", "WESTERN_MED": "2026-08", "EASTERN_MED": "2026-10", "WESTERN_BALKANS": "2026-10"}
    # a zero with another zero among the 12 months before, or with less than 12 months before, is kept as published
    assert out[(out["corridor"] == "EASTERN_MED") & (out["month"] == "2026-10-01")]["crossings"].iloc[0] == 0
    # a daily file that reaches the last day of the month keeps that month; a monthly file is not a daily source
    snap2, snap3 = tmp_path / "snap2", tmp_path / "snap3"
    _uk_daily(snap2 / "uk_small_boats", "2026-11-30")
    _uk_daily(snap3 / "uk_small_boats", "2026-12-01", daily=False)
    uk = t[t["corridor"] == "UK_CHANNEL"]
    assert live_issue.complete_months(uk[uk["month"] <= "2026-11-01"], snap2)[1] == []
    assert live_issue.complete_months(uk, snap3)[1] == [] and live_issue.complete_months(uk, None)[1] == []


def test_seal_lists_left_out_months_and_scoring_waits_for_complete_months(tmp_path):
    run = _run(tmp_path, stage="confirmatory", last="2027-02-01")
    lo = [{"route": "A", "month": "2027-03", "value_as_published": 0, "reason": "shown as 0 ..."}]
    d = live_issue.seal(run, "2027-03", base=tmp_path / "live", left_out=lo)
    man = json.loads((d / "issue_manifest.json").read_text())
    assert man["months_left_out"] == lo and man["complete_months_rule"].startswith("complete months only")
    d2 = live_issue.seal(run, "2027-04", practice=True, base=tmp_path / "live")
    assert json.loads((d2 / "issue_manifest.json").read_text())["complete_months_rule"].startswith("not applied")
    t = tmp_path / "targets.csv"
    months = pd.date_range("2026-03-01", "2027-03-01", freq="MS")
    pd.DataFrame({"corridor": "A", "month": months, "crossings": [120.0] * 12 + [0.0]}).to_csv(t, index=False)
    r = live_issue.score(t, "2027-06-01", base=tmp_path / "live")
    assert r.empty or not (r["target_month"].astype(str).str.startswith("2027-03")).any()  # March shows 0: not reported yet
    pd.DataFrame({"corridor": "A", "month": list(months) + [pd.Timestamp("2027-04-01")],
                  "crossings": [120.0] * 12 + [150.0, 160.0]}).to_csv(t, index=False)
    r = live_issue.score(t, "2027-07-01", base=tmp_path / "live")
    assert (r["target_month"].astype(str).str.startswith("2027-03") & (r["y"] == 150.0)).any()


def test_ledger_shows_the_osf_link_of_an_issue_and_refresh_changes_nothing_else(tmp_path):
    """The real December 2026 practice issue: its OSF record gives the ledger a link; a refresh touches only the ledger."""
    import shutil
    root = Path(__file__).resolve().parent.parent
    led = build_site.load_ledger(root / "live")
    dec = next(x for x in led if x["month"] == "2026-12" and x["practice"])
    assert dec["osf"] == json.loads((root / "live/practice/2026-12_osf_registration.json").read_text())["url"]
    site = tmp_path / "site"
    shutil.copytree(root / "site", site)
    before = json.loads((site / "data/site_data.json").read_text())
    build_site.refresh(site, root / "live")
    after = json.loads((site / "data/site_data.json").read_text())
    assert {k for k in before if before[k] != after[k]} <= {"ledger", "built_utc"}
    assert dec["osf"] in (site / "index.html").read_text()


def test_page_has_the_last_time_and_now_part():
    """The comparison part (last issue against the new one, same month twice, what happened) is drawn from the ledger only."""
    root = Path(__file__).resolve().parent.parent
    for f in (root / "tools/site_template.html", root / "site/index.html"):
        t = f.read_text()
        assert '<section id="compare">' in t and 'href="#compare"' in t and "function compare()" in t
        assert "compare();ledger();" in t


def test_issue_report_compares_with_the_last_issue_and_shows_what_happened(tmp_path):
    """The monthly report: last forecast next to the new one, a month forecast twice, and checked forecasts with misses."""
    import issue_report
    live = tmp_path / "live"

    def issue(kind, name, origin, mid):
        d = live / kind / name
        d.mkdir(parents=True)
        (d / "SHA256SUMS").write_text("x")
        o = pd.Timestamp(origin)
        pd.DataFrame([{"corridor": "UK_CHANNEL", "origin": o, "h": h, "target_month": o + pd.DateOffset(months=h),
                       "q0.1": mid * 0.5, "q0.5": mid, "q0.9": mid * 2} for h in (1, 3)]).to_csv(d / "forecasts.csv", index=False)
        return d

    issue("practice", "2026-12", "2026-11-01", 1000)
    issue("issues", "2027-01", "2026-12-01", 1100)
    new = issue("issues", "2027-02", "2027-01-01", 1500)
    (live / "scores").mkdir()
    pd.DataFrame([{"issue": "2026-12", "practice": True, "corridor": "UK_CHANNEL", "h": 1, "target_month": "2026-12-01", "y": 2500.0,
                   "q0.1": 500.0, "q0.5": 1000.0, "q0.9": 2000.0, "inside80": False, "abs_err": 1500.0,
                   "abs_err_benchmark": 300.0}]).to_csv(live / "scores" / "scores_practice_2026-12.csv", index=False)
    fc = pd.read_csv(new / "forecasts.csv", parse_dates=["origin", "target_month"])
    text = "\n".join(issue_report.comparison(new, fc))
    assert "Last issue (2027-01)" in text and "**1,100** for Mar 2027" in text and "**1,500** for Apr 2027" in text and "higher (+36%)" in text
    assert "Same month, forecast twice" in text and "| Feb 2027 | **1,000**" in text and "| 2026-12 |" in text   # Dec h=3 and Feb h=1
    assert "0 of 1 checked forecasts" in text and "**higher than the range**" in text and "| 1,500 | 300 |" in text
    first = "\n".join(issue_report.comparison(live / "practice" / "2026-12", fc))
    assert "first sealed issue" in first
