# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Policy-shock features. A shock is used at month t only if it started on or before t (it was known
then), so no future information enters a forecast."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _m(s: str | None) -> pd.Timestamp | None:
    return pd.Timestamp(f"{s}-01") if s else None


def shock_table(shocks: list[dict], routes: list[str]) -> pd.DataFrame:
    rows = []
    for s in shocks:
        targets = routes if "ALL" in s["routes"] else s["routes"]
        for r in targets:
            rows.append({"id": s["id"], "route": r, "effect": s["effect"], "start": _m(s["start"]), "end": _m(s.get("end"))})
    return pd.DataFrame(rows, columns=["id", "route", "effect", "start", "end"])


def decay(months_since: np.ndarray, half_life: float = 6.0) -> np.ndarray:
    out = np.where(months_since >= 0, 0.5 ** (months_since / half_life), 0.0)
    return np.nan_to_num(out)


def shock_features(months: pd.DatetimeIndex, route: str, table: pd.DataFrame, neighbours: set[str],
                   half_life: float = 6.0) -> pd.DataFrame:
    """For one route: own active close/open/push flags, decaying 'recent shock' signals, and the
    decaying signal of 'close' shocks on neighbouring routes (the spillover trigger)."""
    f = pd.DataFrame(index=months)
    for who, rs in (("own", {route}), ("nbr", neighbours)):
        for eff in ("close", "open", "push"):
            t = table[(table.route.isin(rs)) & (table.effect == eff)]
            act = np.zeros(len(months))
            rec = np.zeros(len(months))
            for _, s in t.iterrows():
                since = np.array([(m.year - s.start.year) * 12 + m.month - s.start.month for m in months])
                on = since >= 0
                if s.end is not None and not pd.isna(s.end):
                    on &= months <= s.end
                act = np.maximum(act, on.astype(float))
                rec = rec + decay(since, half_life)
            f[f"{who}_{eff}_active"] = act
            f[f"{who}_{eff}_recent"] = rec
    return f
