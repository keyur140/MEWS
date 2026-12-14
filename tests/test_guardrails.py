# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
import sys
"""Guardrails adopted for MEWS: future-data guard, name blinding, AI output validation and fallback,
number checker, and the independent re-implementations used by the verification layer."""
import json
import re

import numpy as np
import pandas as pd
import pytest

from mews import audit, guards, metrics, narrate, numcheck, ranking, stats_tests, verify
from mews.config import load_config
from mews.features import corridor_panel, design
from mews.llm import FakeClient
from mews.models import build_model
from mews.synthetic import make_tables


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def tables(cfg):
    return make_tables(cfg, 5)


@pytest.fixture(scope="module")
def rows(cfg, tables):
    return ranking.build(tables, cfg)


def _top(rows, n=25):
    t = rows["origin"].max() - pd.DateOffset(months=12)
    c = rows[rows["origin"] == t].reset_index(drop=True)
    return c.iloc[:n].reset_index(drop=True)


def test_ranking_features_ignore_the_future(cfg, tables):
    res = guards.leakage_audit(tables, cfg, 11, extra_feature_fns=(ranking.audit_builder(cfg),))
    assert res["passed"], res["points"]


def test_leakage_guard_catches_a_leaky_feature(cfg, tables):
    def leaky(tb):
        d = ranking.build(tb, cfg)[["key", "origin", "g3"]].copy()
        d["peek"] = d.groupby("key")["g3"].shift(-1)  # next month's value: must be caught
        return d
    res = guards.leakage_audit(tables, cfg, 11, n_points=2, extra_feature_fns=(leaky,))
    assert not res["passed"]
    assert any("peek" in p.get("columns", []) for pt in res["points"] for p in pt["problems"])


def test_prompt_is_name_blinded(rows):
    top = _top(rows)
    msgs, key, codes = ranking.build_prompt(top, np.linspace(0.9, 0.1, len(top)), np.random.default_rng(1))
    text = msgs[0]["content"] + msgs[1]["content"]
    terms = sorted(set(rows["origin_iso3"]) | set(rows["destination"]))
    assert guards.blinding_violations(text, terms) == []
    assert sorted(key) == codes and set(key.values()) == set(top["key"])
    for pair in top["key"]:
        assert pair not in text


def test_blinding_scan_flags_names_codes_years_months():
    found = guards.blinding_violations("Arrivals from Syria and AFG rose in March 2019 on the Central Mediterranean")
    for x in ("Syria", "AFG", "March", "2019", "Mediterranean"):
        assert x in found


def test_ai_reply_validation_and_fallback(rows):
    top = _top(rows)
    prob = np.linspace(0.9, 0.1, len(top))
    audit.set_sink(None)
    # two invalid replies -> rung B's order is kept and both failures are logged
    bad = FakeClient("QWEN", answers=["not json", json.dumps({"ranking": ["P01", "P01"]})])
    r = ranking.ai_rerank(bad, top, prob, np.random.default_rng(2), {"decision_index": 0})
    assert r["fallback"] and list(r["order"]) == list(range(len(top)))
    assert audit.counts().get("llm_invalid_output") == 2 and audit.counts().get("llm_fallback") == 1
    # invalid, then valid -> the valid answer is used after one retry
    def reverse(messages):
        codes = re.findall(r"^(P\d\d),", messages[1]["content"], re.M)
        return json.dumps({"ranking": codes[::-1]})
    first_bad = FakeClient("LLAMA", fn=lambda m: "{}" if len(m) == 2 else reverse(m[:2]))
    r1 = ranking.ai_rerank(first_bad, top, prob, np.random.default_rng(3), {"decision_index": 1})
    assert not r1["fallback"] and r1["attempts"] == 2  # an invalid first reply, then a valid one after the retry
    assert "could not be used" in first_bad.seen[1][-1]["content"]  # the retry explains what was wrong
    good = FakeClient("QWEN", fn=reverse)
    r2 = ranking.ai_rerank(good, top, prob, np.random.default_rng(4), {"decision_index": 2})
    assert not r2["fallback"] and r2["attempts"] == 1 and sorted(r2["order"]) == list(range(len(top)))


def test_parse_ranking_rules():
    codes = [f"P{i:02d}" for i in range(1, 4)]
    assert ranking.parse_ranking('{"ranking": ["P3", "p01", "P02"]}', codes)[0] == ["P03", "P01", "P02"]
    assert ranking.parse_ranking('{"ranking": ["P01", "P01", "P02"]}', codes)[0] is None
    assert ranking.parse_ranking('Sure! {"ranking": ["P02", "P01", "P03"]} hope this helps', codes)[0] == ["P02", "P01", "P03"]
    assert ranking.parse_ranking('{"ranking": ["P01", "P02"]}', codes)[0] is None


def test_number_checker():
    facts = {"route": "UK: English Channel", "target_month": "2026-12", "median_forecast": 4873, "low_80": 2100,
             "error_change_vs_seasonal_pct": -12.4, "interval_level_pct": 80}
    ok = numcheck.check("UK: English Channel: about 4,900 crossings in December 2026 (80% range from 2,100); "
                        "error 12.4% lower.", facts, ["UK: English Channel"])
    assert ok["ok"], ok
    bad = numcheck.check("France expects 7,300 crossings by March 2027.", facts, ["UK: English Channel"])
    assert not bad["ok"] and "France" in bad["unknown_names"] and "7,300" in bad["unmatched_numbers"]


def test_templates_always_pass_the_number_checker(cfg):
    f = {"route": cfg["corridors"]["UK_CHANNEL"]["label"], "horizon_months": 3, "interval_level_pct": 80,
         "target_month": "2026-12", "median_forecast": 4873, "low_80": 2100, "high_80": 9350,
         "error_change_vs_seasonal_pct": -12.4, "coverage80_pct": 78, "n_forecasts": 60, "forecastable_horizon_months": 6}
    out = narrate.write(f, "route", None, [f["route"]])
    assert out["source"] == "template" and out["check"]["ok"], out


def test_narrative_ai_text_rejected_then_template(cfg):
    f = {"route": "UK: English Channel", "horizon_months": 3, "interval_level_pct": 80, "median_forecast": 100,
         "low_80": 50, "high_80": 200, "target_month": "2026-12"}
    lying = FakeClient("QWEN", answers=[json.dumps({"text": "Crossings will reach 999 from Libya."})] * 2)
    out = narrate.write(f, "route", lying, [f["route"]])
    assert out["source"] == "template" and out["check"]["ok"]


def test_wis_equals_pinball_identity(cfg):
    rng = np.random.default_rng(0)
    qs = cfg["evaluation"]["quantiles"]
    Q = np.sort(rng.gamma(2, 50, size=(500, len(qs))), axis=1)
    y = rng.gamma(2, 50, size=500)
    np.testing.assert_allclose(metrics.wis(y, Q, qs), verify.wis_by_pinball(y, Q, qs), rtol=1e-12)


def test_dm_matches_statsmodels():
    rng = np.random.default_rng(1)
    for h in (1, 3, 6):
        d = rng.normal(0.1, 1, 80)
        p1 = stats_tests.dm_hln(d, np.zeros_like(d), h, "less")["p"]
        assert abs(p1 - verify.dm_statsmodels(d, h, "less")) < 1e-10


def test_ndcg_and_ap_match_sklearn():
    from sklearn.metrics import average_precision_score, ndcg_score
    rng = np.random.default_rng(2)
    rel = rng.integers(0, 7, 60).astype(float)
    order = rng.permutation(60)
    score = -np.argsort(order).astype(float)  # item at position k gets score -k
    assert abs(ranking.ndcg_at(rel[order], 25) - ndcg_score(rel[None, :], score[None, :], k=25)) < 1e-12
    b = (rel >= 1).astype(int)
    assert abs(ranking.average_precision(b[order]) - average_precision_score(b, score)) < 1e-12


@pytest.mark.parametrize("name", ["climatology", "qrf"])
def test_ladder_models_give_ordered_quantiles(cfg, tables, name):
    panel = corridor_panel(tables, cfg)
    d = design(panel, 3, 0.9)
    T = pd.Timestamp("2016-01-01")
    train, test = d[(d["target_month"] <= T) & d["y"].notna()], d[d["origin"] == T]
    Q = build_model(name, cfg, 1).fit(train, panel[panel["month"] <= T], T).predict(test)
    assert Q.shape == (len(test), len(cfg["evaluation"]["quantiles"]))
    assert np.all(np.diff(Q, axis=1) >= -1e-9) and np.isfinite(Q).all()
