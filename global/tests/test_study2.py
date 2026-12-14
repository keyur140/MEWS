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
    res = gtests.run(pd.DataFrame(rows), "gr_flat", 3, ["A", "B", "C"], ["C"])
    assert set(res) == {"G1_BEATS_BENCHMARK", "G2_REGION_LEVEL", "G3_SIGNALS", "G4_BORROWING", "G5_HONEST_RANGES"}
    assert res["G1_BEATS_BENCHMARK"]["reject"] and res["G2_REGION_LEVEL"]["reject"] and res["G4_BORROWING"]["reject"]
    assert not res["G3_SIGNALS"]["reject"]          # same level: no claim
    assert 0.6 < res["G5_HONEST_RANGES"]["coverage"] < 1.0
