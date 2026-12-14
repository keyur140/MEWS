# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the global extension: registers, fallback chains, shocks and spillover (no future data)."""
import numpy as np
import pandas as pd
import pytest

from mews_global import chain, registry, shocks, spillover


def test_registers_valid():
    assert registry.validate() == []


def test_every_strand_has_backup_and_manual_last():
    src = registry.load("sources")
    for name, v in src["strands"].items():
        if v.get("chain"):
            assert len(v["chain"]) >= 2, name
            assert src["sources"][v["chain"][-1]]["access"] == "manual", name


def test_point_in_polygon_and_route_lookup():
    routes = registry.load("routes")["routes"]
    assert "DARIEN_GAP" in registry.routes_for_point(-77.7, 8.0, routes)
    assert "CENTRAL_MED" in registry.routes_for_point(13.0, 34.0, routes)
    assert registry.routes_for_point(0.0, -60.0, routes) == []


def test_neighbours_symmetric():
    g = registry.neighbour_graph(registry.load("routes")["routes"])
    for r, nb in g.items():
        for n in nb:
            assert r in g[n]


def test_chain_falls_back_and_marks_break():
    log = []
    def bad():
        raise ConnectionError("site down")
    good = lambda: pd.DataFrame({"month": ["2015-01"], "y": [5]})
    r = chain.run_chain("x", [("a", bad), ("b", lambda: pd.DataFrame()), ("c", good)], ["month", "y"], "y",
                        audit=lambda *a: log.append(a))
    assert r.source_used == "c" and r.series_break and [a["ok"] for a in r.attempts] == [False, False, True]
    assert any(a[0] == "source_fallback" for a in log)


def test_chain_all_fail_is_loud():
    with pytest.raises(chain.ChainFailed):
        chain.run_chain("x", [("a", lambda: pd.DataFrame({"y": [-1], "month": [1]}))], ["month", "y"], "y")


def test_overlap_compare():
    a = pd.DataFrame({"m": [1, 2], "y": [100, 200]})
    b = pd.DataFrame({"m": [2, 3], "y": [210, 5]})
    c = chain.compare_overlap(a, b, ["m"], "y")
    assert c["rows_shared"] == 1 and c["max_rel_diff"] == 0.05


def _panel():
    m = pd.date_range("2014-01-01", periods=36, freq="MS")
    rng = np.random.default_rng(1)
    rows = []
    for r in ["A", "B", "C"]:
        rows += [{"route": r, "month": t, "y": float(rng.integers(100, 1000))} for t in m]
    return pd.DataFrame(rows)


def test_spillover_no_future_data():
    g = {"A": {"B"}, "B": {"A", "C"}, "C": {"B"}}
    assert spillover.leakage_check(_panel(), g, pd.Timestamp("2015-06-01"))


def test_spillover_detects_neighbour_collapse():
    p = _panel()
    p.loc[(p.route == "B") & (p.month >= "2015-01-01"), "y"] = 10.0
    f = spillover.spillover_features(p, {"A": {"B"}, "B": {"A"}})
    a = f[(f.route == "A") & (f.month == pd.Timestamp("2015-01-01"))].iloc[0]
    assert a.nbr_drop_3 == 1.0 and a.nbr_logchange_1 < -2


def test_shocks_only_after_start():
    t = shocks.shock_table([{"id": "S", "routes": ["B"], "effect": "close", "start": "2016-03"}], ["A", "B"])
    m = pd.date_range("2016-01-01", periods=6, freq="MS")
    f = shocks.shock_features(m, "A", t, {"B"})
    assert list(f.nbr_close_active) == [0, 0, 1, 1, 1, 1]
    assert f.nbr_close_recent.iloc[2] == 1.0 and 0 < f.nbr_close_recent.iloc[5] < 1
    assert f.own_close_active.sum() == 0


def _fc(n=40, narrow=True, seed=0):
    import numpy as np
    from mews_global import guard
    rng = np.random.default_rng(seed)
    q = [0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.975]
    z = np.array([-1.96, -1.645, -1.2816, -0.6745, 0, 0.6745, 1.2816, 1.645, 1.96])
    o = pd.date_range("2014-01-01", periods=n, freq="MS")
    rows = []
    for model, sd in ((guard.PRIMARY, 5.0 if narrow else 30.0), (guard.BENCHMARK, 30.0)):
        for i, t in enumerate(o):
            r = {"corridor": "A", "h": 1, "model": model, "origin": t, "target_month": t + pd.DateOffset(months=1)}
            r.update({f"q{k}": 1000 + sd * v for k, v in zip(q, z)})
            rows.append(r)
    d = pd.DataFrame(rows)
    y = dict(zip(o, 1000 + 30 * rng.standard_normal(n)))
    d["y"] = d["origin"].map(y)
    return d, q


def test_guard_widens_narrow_ranges_and_never_narrows():
    from mews_global import guard
    d, q = _fc()
    g = guard.apply_guard(d, q)
    assert (g["widen"] >= 1).all() and g["widen"].iloc[:12].eq(1).all() and g["widen"].iloc[20:].gt(2).all()
    s = guard.summarise(d, g, q).iloc[0]
    assert s.cov80_guarded > s.cov80_model + 0.2
    wide, q = _fc(narrow=False)
    assert guard.apply_guard(wide, q)["widen"].mean() < 1.3  # already honest ranges are left almost alone


def test_guard_has_no_look_ahead():
    from mews_global import guard
    d, q = _fc()
    cut = pd.Timestamp("2016-01-01")
    d2 = d.copy()
    d2.loc[d2["target_month"] > cut, "y"] = 1e6  # change only outcomes not yet known at `cut`
    cols = ["q0.1", "q0.5", "q0.9", "widen", "source_model"]
    a = guard.apply_guard(d, q, gate=True)
    b = guard.apply_guard(d2, q, gate=True)
    assert a.loc[a["origin"] <= cut, cols].equals(b.loc[b["origin"] <= cut, cols])


def test_skill_gate_switches_to_benchmark_when_model_was_worse():
    from mews_global import guard
    d, q = _fc()
    d.loc[d["model"] == guard.PRIMARY, [f"q{k}" for k in q]] += 500  # model badly biased
    g = guard.apply_guard(d, q, gate=True, widen=False)
    assert (g["source_model"].iloc[14:] == guard.BENCHMARK).all() and (g["source_model"].iloc[:12] == guard.PRIMARY).all()
