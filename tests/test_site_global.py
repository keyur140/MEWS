# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""The public page of the worldwide routes is built only from sealed public files, and shows them unchanged."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "global"))
import build_site_global as bsg  # noqa: E402
import live_global as lg  # noqa: E402

QS = [0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.975]


def _fc():
    rows = []
    for c in ("UK_CHANNEL", "DARIEN_GAP"):
        for m in ("g_flat", "seasonal_naive"):
            for h in (1, 3):
                r = {"corridor": c, "kind": "sea", "origin": pd.Timestamp("2026-10-01"),
                     "target_month": pd.Timestamp("2026-10-01") + pd.DateOffset(months=h), "model": m, "h": h}
                r.update({f"q{q}": 1000.0 * q + h for q in QS})
                rows.append(r)
    return pd.DataFrame(rows)


def test_page_shows_the_sealed_issue_unchanged(tmp_path):
    live = tmp_path / "live"
    lg.seal(_fc(), "2026-12", True, {"primary_model": "g_flat", "newest_data_month_by_route": {"UK_CHANNEL": "2026-10", "DARIEN_GAP": "2026-10"},
                                     "routes_expected": ["DARIEN_GAP", "UK_CHANNEL"], "routes_missing": [],
                                     "dropped_incomplete_months": [{"corridor": "UK_CHANNEL", "month": "2026-12", "value": 5.0,
                                                                    "why": "month not finished when the data were downloaded"}]}, base=live)
    t = pd.DataFrame({"corridor": ["UK_CHANNEL"] * 40, "month": pd.date_range("2023-07-01", periods=40, freq="MS"), "crossings": range(40)})
    t.to_csv(tmp_path / "targets.csv", index=False)
    bsg.save_recent(tmp_path / "targets.csv", live)
    (live / "practice" / "2026-12_osf_registration.json").write_text('{"registration": "abcde", "url": "https://osf.io/abcde/"}', encoding="utf-8")
    d = bsg.build(live, tmp_path / "site")
    page = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    stored = json.loads((tmp_path / "site" / "data" / "site_data.json").read_text(encoding="utf-8"))
    assert "/*__DATA__*/null" not in page and "http://" not in page.replace("http://www.w3.org", "")
    iss = stored["issues"][0]
    assert iss["month"] == "2026-12" and iss["practice"] is True and len(iss["rows"]) == 8 and iss["osf"] == "https://osf.io/abcde"
    assert iss["root"] == (live / "practice" / "2026-12" / "ISSUE_ROOT.txt").read_text().strip().split(": ")[-1]
    row = next(r for r in iss["rows"] if r[0] == "UK_CHANNEL" and r[1] == "g_flat" and r[2] == 3)
    assert row[3:] == ["2026-10", "2027-01", 103, 503, 903]            # origin, target, 10%, middle, 90%: as sealed
    assert iss["left_out"] == [["UK_CHANNEL", "2026-12", "month not finished when the data were downloaded"]]
    assert len(stored["recent"]["UK_CHANNEL"]) == 36 and stored["recent"]["UK_CHANNEL"][-1] == ["2026-10", 39]
    assert stored["months"][0] == stored["first"] and len(stored["months"]) == 12 and stored["final"] == "2028-06-01"
    assert stored["scores"] == [] and d["osf_url"].startswith("https://osf.io/")
    assert not lg.verify_issue(live / "practice" / "2026-12")          # building the page changed nothing in the issue


def test_osf_summary_of_a_study2_issue_is_read_from_the_sealed_files(tmp_path):
    import osf_register_issue as o
    d = lg.seal(_fc(), "2026-12", True, {"primary_model": "g_flat", "newest_data_month_by_route": {"UK_CHANNEL": "2026-11", "DARIEN_GAP": "2026-10"},
                                         "routes_missing": ["MEXICO_SOUTHERN"], "snapshot": "SNAP", "snapshot_sha256": "abc123"}, base=tmp_path)
    s, root = o.summary_study2(d, "2026-12", True)
    assert root == (d / "ISSUE_ROOT.txt").read_text().strip().split(": ")[-1] and root in s
    assert "10.17605/OSF.IO/4TH9D" in s and "data up to 2026-11" in s and "MEXICO_SOUTHERN" in s and "abc123" in s and "never counted" in s
    assert not any(c in s for c in "<>&")                              # OSF would store these characters differently
    assert o.title_for("2026-12", True, True) != o.title_for("2026-12", True) and "10 routes" in o.title_for("2027-01", False, True)
