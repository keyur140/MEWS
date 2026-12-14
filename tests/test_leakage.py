# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""No future information may enter a forecast: features at origin t must not change when
anything after t is changed."""
import numpy as np
import pandas as pd

from mews.config import load_config
from mews.features import apply_holdout, corridor_panel, design, feature_columns
from mews.synthetic import make_tables


def test_features_ignore_the_future():
    cfg = load_config()
    tables = make_tables(cfg, 3)
    t0 = pd.Timestamp("2017-06-01")
    p1 = corridor_panel(tables, cfg)
    t2 = {k: v.copy() for k, v in tables.items()}
    fut = t2["targets"]["month"] > t0
    t2["targets"].loc[fut, "crossings"] *= 50
    t2["conflict"].loc[t2["conflict"]["month"] > t0, "fatalities"] *= 50
    t2["weather"].loc[t2["weather"]["month"] > t0, "calm_share"] = 0.0
    p2 = corridor_panel(t2, cfg)
    for h in (1, 3, 12):
        d1, d2 = design(p1, h, 0.9), design(p2, h, 0.9)
        cols = feature_columns(d1) + ["surge_thr"]
        a = d1[d1["origin"] <= t0].set_index(["corridor", "origin"])[cols]
        b = d2[d2["origin"] <= t0].set_index(["corridor", "origin"])[cols]
        pd.testing.assert_frame_equal(a, b)


def test_holdout_hides_confirmatory_targets():
    cfg = load_config()
    p = corridor_panel(make_tables(cfg, 4), cfg)
    hidden, cutoff = apply_holdout(p, cfg["holdout"]["start"])
    assert hidden.loc[hidden["month"] >= cutoff, "crossings"].isna().all()
    assert hidden.loc[hidden["month"] < cutoff, "crossings"].notna().any()
