# MEWS global extension tests (study 2). SPDX-License-Identifier: AGPL-3.0-only
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from mews_global import gtests, registry, study2  # noqa: E402


def _panel(seed=1, months=72):
    rng = np.random.default_rng(seed)
    ms = pd.date_range("2012-01-01", periods=months, freq="MS")
    rows = []
    for r in ["CENTRAL_MED", "WESTERN_MED", "WEST_AFRICAN_ATLANTIC", "US_SOUTHWEST", "MEXICO_SOUTHERN"]:
        rows += [{"corridor": r, "month": m, "crossings": float(rng.integers(50, 5000))} for m in ms]
    return pd.DataFrame(rows)


def test_settings_cover_only_known_routes():
    st, routes = study2.settings(), registry.load("routes")["routes"]
    listed = [r for rs in st["model_regions"].values() for r in rs]
    assert len(listed) == len(set(listed)) and set(listed) <= set(routes)
    assert st["primary_horizon"] in st["horizons"]


def test_signals_do_not_see_the_future():
    st, p = study2.settings(), _panel()
    cut = pd.Timestamp("2015-06-01")
    p2 = p.copy()
    late = p2["month"] > cut
    p2.loc[late, "crossings"] = p2.loc[late, "crossings"] * 7 + 3
    a, b = study2.signal_table(p, st), study2.signal_table(p2, st)
    a, b = (x[x["origin"] <= cut].sort_values(["corridor", "origin"]).reset_index(drop=True) for x in (a, b))
    pd.testing.assert_frame_equal(a, b)
    assert all(c.startswith("sp_") for c in a.columns if c not in ("corridor", "origin"))


def test_gtests_family_and_direction():
    rng = np.random.default_rng(3)
    ms = pd.date_range("2027-01-01", periods=12, freq="MS")
    rows = []
    for model, level in [("seasonal_naive", 2.0), ("g_flat", 1.2), ("g_spill", 1.2), ("gr_flat", 1.0), ("gr_spill", 1.0), ("single", 1.6)]:
        for r in ["A", "B", "C"]:
            for m in ms:
                rows.append({"model": model, "corridor": r, "h": 3, "origin": m, "swis": level + rng.normal(0, 0.05), "cov80": 1.0 if rng.random() < 0.8 else 0.0})
    df = pd.DataFrame(rows)
    df["wis"] = df["swis"]
    res = gtests.run(df, "gr_flat", 3, ["A", "B", "C"], ["C"])
    assert set(res) == {"G1_BEATS_BENCHMARK", "G2_REGION_LEVEL", "G3_SIGNALS", "G4_BORROWING", "G5_HONEST_RANGES"}
    assert res["G1_BEATS_BENCHMARK"]["reject"] and res["G2_REGION_LEVEL"]["reject"] and res["G4_BORROWING"]["reject"]
    assert not res["G3_SIGNALS"]["reject"]          # same level: no claim
    assert 0.6 < res["G5_HONEST_RANGES"]["coverage"] < 1.0


def _fc():
    qs = [0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.975]
    rows = []
    for c in ["A", "B"]:
        for model in ["seasonal_naive", "gr_flat"]:
            r = {"corridor": c, "kind": "sea", "origin": pd.Timestamp("2026-10-01"), "target_month": pd.Timestamp("2027-01-01"), "model": model, "h": 3}
            r.update({f"q{q}": 100 * (1 + q) for q in qs})
            rows.append(r)
    return pd.DataFrame(rows)


def test_seal_verify_score_and_never_reseal(tmp_path):
    import pytest

    import live_global as lg
    d = lg.seal(_fc(), "2026-12", True, {"primary_model": "gr_flat"}, base=tmp_path)
    assert lg.verify_issue(d) == []
    with pytest.raises(SystemExit):
        lg.seal(_fc(), "2026-12", True, {}, base=tmp_path)
    t = pd.DataFrame({"corridor": ["A", "B"], "month": [pd.Timestamp("2027-01-01")] * 2, "crossings": [150.0, 900.0]})
    assert lg.score(t, "2027-03-31", base=tmp_path).empty            # too early: vintage rule
    s1 = lg.score(t, "2027-04-01", base=tmp_path)
    assert len(s1) == 4 and s1[s1.corridor == "A"]["cov80"].eq(1).all() and s1[s1.corridor == "B"]["cov80"].eq(0).all()
    t2 = t.assign(crossings=[1.0, 1.0])                              # a later revision must not change kept scores
    s2 = lg.score(t2, "2027-06-01", base=tmp_path)
    assert len(s2) == 4 and (s2["y"].to_numpy() == s1["y"].to_numpy()).all()
    (d / "forecasts.csv").write_text("changed")
    assert lg.verify_issue(d) and not lg.ledger(tmp_path)["seal_ok"].all()


def test_real_issue_needs_registration(tmp_path):
    import pytest

    import live_global as lg
    assert not lg.lock().get("osf_url") or lg.lock().get("code_sha256")
    if not lg.lock().get("osf_url"):
        with pytest.raises(SystemExit):
            lg.guard_registered()
    assert len(lg.fingerprint()[0]) == 64


def test_spanish_month_names_with_typos():
    from mews_global.parsers import _month_of
    assert [_month_of(m) for m in ["Enero", "Dciembre", "Diciembre ", "septiembre", "Total", "Subtotal", "x"]] == [1, 12, 12, 9, None, None, None]


def test_registered_table_drops_repeats_practice_and_past_targets():
    import live_global as lg
    o1, o2, o0 = pd.Timestamp("2026-11-01"), pd.Timestamp("2026-12-01"), pd.Timestamp("2026-08-01")
    rows = [  # route A did not update between issues 2027-01 and 2027-02: its repeat must be dropped
        ("2027-01", "A", o1), ("2027-02", "A", o1), ("2027-02", "B", o2), ("practice/2026-12", "A", o1), ("2028-01", "B", o2),
        ("2027-01", "C", o0)]  # route C: data 5 months old, its 3-month target (2026-11) had ended: not truly future
    sc = pd.DataFrame([{"issue": i, "corridor": c, "model": "g_flat", "h": 3, "origin": o,
                        "target_month": o + pd.DateOffset(months=3), "wis": 1.0, "cov80": 1} for i, c, o in rows])
    t = lg.test_table(sc, "2027-01", "2027-12")
    assert sorted(zip(t["issue"], t["corridor"])) == [("2027-01", "A"), ("2027-02", "B")]
    assert set(t["origin"]) == {pd.Timestamp("2027-01-01"), pd.Timestamp("2027-02-01")}


def test_g5_modes_and_family_choice():
    ms = pd.date_range("2027-01-01", periods=12, freq="MS")
    rng = np.random.default_rng(5)
    rows = [{"model": m, "corridor": r, "h": 3, "origin": o, "wis": lvl + rng.normal(0, 0.05),
             "cov80": float(rng.random() < 0.95)}
            for m, lvl in [("seasonal_naive", 2.0), ("g_flat", 1.0), ("g_spill", 1.0), ("gr_flat", 1.0), ("single", 1.5)]
            for r in "ABCDEFGH" for o in ms]
    df = pd.DataFrame(rows)
    low = gtests.coverage_test(df, "g_flat", 3, list("ABCDEFGH"), 0.70, 0.90, "lower")
    band = gtests.coverage_test(df, "g_flat", 3, list("ABCDEFGH"), 0.70, 0.90, "band")
    assert low["coverage"] > 0.9 and low["p"] < 0.05           # ranges far too wide: not overconfident ...
    assert band["p"] > 0.05 and not band["inside_band"]         # ... but not inside 70-90%
    assert low["ci95_coverage"][0] <= low["coverage"] <= low["ci95_coverage"][1]
    res = gtests.run(df, "g_flat", 3, list("ABCDEFGH"), ["A"], family=("G2", "G3", "G5"))
    assert res["G4_BORROWING"]["reject"] is None and "exploratory" in res["G4_BORROWING"]["family"]
    assert "G2, G3, G5" in res["G5_HONEST_RANGES"]["family"] and res["G1_BEATS_BENCHMARK"]["family"] == "main (alone)"
    st2 = study2.settings()
    reg = gtests.run_registered(df, st2, list("ABCDEFGH"), ["A"])
    assert reg["G5_HONEST_RANGES"]["mode"] == st2["g5_test"]


def test_issue_only_in_its_own_month_and_missing_routes(tmp_path):
    import datetime as dt

    import pytest

    import live_global as lg
    with pytest.raises(SystemExit, match="own month"):
        lg.make_issue("2026-11", tmp_path / "t.csv", tmp_path / "p.csv", True, tmp_path,
                      now=dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc))
    fc = _fc().replace({"model": {"gr_flat": "g_flat"}})
    fc.loc[(fc.corridor == "B") & (fc.model == "g_flat"), "q0.5"] = np.nan      # a failed fit is not a forecast
    assert lg.missing_routes(fc, ["A", "B", "C"], "g_flat", 3) == ["B", "C"]
    assert lg.missing_routes(fc, ["A"], "g_flat", 3) == []


def test_complete_months_rule():
    import run_study2 as r2
    ms = pd.date_range("2025-09-01", "2026-11-01", freq="MS")
    t = pd.concat([pd.DataFrame({"corridor": "WESTERN_MED", "month": ms[:-1], "crossings": [100.0] * 13 + [0.0]}),
                   pd.DataFrame({"corridor": "UK_CHANNEL", "month": ms, "crossings": 50.0}),
                   pd.DataFrame({"corridor": "DARIEN_GAP", "month": ms[:-1], "crossings": [0.0] * 5 + [9.0] * 8 + [0.0]})])
    out, dropped = r2.complete_months(t, pd.Timestamp("2026-11-12"), pd.Timestamp("2026-10-30"))
    got = {(d["corridor"], d["month"]) for d in dropped}
    assert ("WESTERN_MED", "2026-10") in got                         # 0 after 12 months above 0
    assert ("UK_CHANNEL", "2026-11") in got and ("UK_CHANNEL", "2026-10") in got   # unfinished; daily file ends 30 Oct
    assert not any(c == "DARIEN_GAP" for c, _ in got)                # earlier zeros: a real 0 is kept
    assert out.groupby("corridor")["month"].max()["UK_CHANNEL"] == pd.Timestamp("2026-09-01")
    two = pd.DataFrame({"corridor": "WESTERN_MED", "month": ms[:-1], "crossings": [100.0] * 12 + [0.0, 0.0]})
    out2, dropped2 = r2.complete_months(two, pd.Timestamp("2026-11-12"), None)
    assert [d["month"] for d in dropped2] == ["2026-09", "2026-10"]      # two unreported months in a row
    assert out2["month"].max() == pd.Timestamp("2026-08-01")


def test_code_is_the_frozen_study2_code():
    """After the freeze (2026-12-15) any change to a fingerprinted file must be a declared deviation."""
    import live_global as lg
    frozen = (HERE / "prereg" / "FINGERPRINT_study2.txt").read_text().splitlines()[1].lstrip("# ").strip()
    assert lg.fingerprint()[0] == frozen
    assert frozen in (HERE / "prereg" / "preregistration_study2.md").read_text()


def test_g4_is_on_all_scored_routes_as_registered():
    st2 = study2.settings()
    assert st2["g4_routes"] == "scored" and st2["secondary_family"] == ["G2", "G3", "G4", "G5"] and st2["g5_test"] == "lower"
    ms = pd.date_range("2027-01-01", periods=12, freq="MS")
    rng = np.random.default_rng(7)
    rows = [{"model": m, "corridor": r, "h": 3, "origin": o, "cov80": 1.0,
             "wis": (3.0 if (m == "single" and r == "A") else 1.0 if m != "seasonal_naive" else 2.0) + rng.normal(0, 0.02)}
            for m in ["seasonal_naive", "g_flat", "g_spill", "gr_flat", "single"] for r in "ABCD" for o in ms]
    res = gtests.run_registered(pd.DataFrame(rows), st2, list("ABCD"), ["A"])
    assert res["G4_BORROWING"]["routes"] == list("ABCD")          # every scored route, not only the short ones
