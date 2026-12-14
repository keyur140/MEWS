# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Unit tests for scores and statistical tests against hand-computed values."""
import numpy as np

from mews import metrics, stats_tests as st

QS = [0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.975]


def test_wis_perfect_point_forecast_is_zero():
    Q = np.full((1, len(QS)), 10.0)
    assert metrics.wis(np.array([10.0]), Q, QS)[0] == 0


def test_wis_hand_computed_single_interval():
    qs = [0.25, 0.5, 0.75]
    Q = np.array([[8.0, 10.0, 12.0]])
    # y=15: 0.5*|15-10| + (0.5/2)*((12-8) + (2/0.5)*(15-12)) = 2.5 + 0.25*16 = 6.5 ; / (1 + 0.5)
    assert np.isclose(metrics.wis(np.array([15.0]), Q, qs)[0], 6.5 / 1.5)


def test_coverage_and_exceedance():
    Q = np.array([[1, 2, 3, 4, 5, 6, 7, 8, 9]], float)
    assert metrics.coverage(np.array([5.0]), Q, QS, 0.8)[0] == 1
    assert metrics.coverage(np.array([8.5]), Q, QS, 0.8)[0] == 0
    assert np.isclose(metrics.exceed_prob(Q, QS, np.array([5.0]))[0], 0.5)


def test_holm_matches_textbook_example():
    r = st.holm({"a": 0.01, "b": 0.04, "c": 0.03}, 0.05)
    assert r["a"]["reject"] and not r["c"]["reject"] and not r["b"]["reject"]
    assert np.isclose(r["a"]["p_holm"], 0.03) and np.isclose(r["c"]["p_holm"], 0.06)


def test_holm_skips_untestable():
    r = st.holm({"a": 0.01, "b": float("nan")}, 0.05)
    assert r["a"]["reject"] and r["b"]["note"] == "not testable"


def test_dm_detects_clear_improvement_and_not_noise():
    rng = np.random.default_rng(0)
    bench = rng.gamma(2, 1, 200)
    assert st.dm_hln(bench * 0.7, bench, 3)["p"] < 0.01
    same = st.dm_hln(bench + rng.normal(0, 0.01, 200), bench, 3)
    assert same["p"] > 0.01


def test_tost_equivalence():
    rng = np.random.default_rng(1)
    b = rng.gamma(5, 1, 300)
    assert st.tost(b * 1.001, b, 0.05, 1)["p"] < 0.05
    assert st.tost(b * 1.3, b, 0.05, 1)["p"] > 0.05
