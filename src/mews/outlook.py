# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Origin -> destination outlooks (6, 12, 24 months) from monthly first-time asylum applications.

Each horizon gets an honest skill score from a rolling evaluation against the seasonal naive
benchmark. A horizon with skill <= evaluation.skill_threshold is labelled 'outlook' instead of
'forecast' in every report and in the dashboard.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import metrics
from .features import WB_COLS, design
from .models import build_model


def pair_panel(tables: dict, cfg) -> pd.DataFrame:
    od = tables.get("od_asylum")
    if od is None or od.empty:
        return pd.DataFrame()
    od = od[od["origin"].isin(cfg["origin_destination"]["origins"])]
    out = []
    conflict = tables.get("conflict", pd.DataFrame(columns=["iso3", "month", "fatalities"]))
    wb = tables.get("wb", pd.DataFrame(columns=["iso3", "year"]))
    food = tables.get("food", pd.DataFrame(columns=["month", "food_price_index"]))
    for (o, dst), g in od.groupby(["origin", "destination"]):
        g = g.groupby("month", as_index=False)["applications"].sum()
        if g["applications"].sum() < 100 or len(g) < 48:
            continue  # too small or too short to model reliably
        idx = pd.date_range(g["month"].min(), g["month"].max(), freq="MS")
        p = pd.DataFrame({"month": idx}).merge(g, how="left").rename(columns={"applications": "crossings"})
        p["corridor"], p["kind"], p["origin_iso3"], p["destination"] = f"{o}>{dst}", "od", o, dst
        cf = conflict[conflict["iso3"] == o].set_index("month")["fatalities"].reindex(idx, fill_value=0)
        p["conflict"] = np.log1p(cf.shift(1).to_numpy())
        sub = wb[wb["iso3"] == o].set_index("year")
        uy = np.where(p["month"].dt.month >= 7, p["month"].dt.year - 1, p["month"].dt.year - 2)
        for col in WB_COLS:
            p[col] = sub[col].reindex(uy).to_numpy() if col in sub else np.nan
        p["food"] = (food.set_index("month")["food_price_index"].reindex(idx).shift(1).to_numpy()
                     if not food.empty else np.nan)
        for col in ["dead_missing", "calm_share", "wind_mean", "gust_mean", "tmax_mean", "precip_sum"]:
            p[col] = np.nan
            p["clim_" + col] = np.nan
        out.append(p)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def run_outlooks(tables: dict, cfg, cutoff: pd.Timestamp | None, seed: int, log=print) -> dict:
    pp = pair_panel(tables, cfg)
    if pp.empty:
        log("[outlook] no origin-destination data, skipped")
        return {"skill": pd.DataFrame(), "latest": pd.DataFrame()}
    if cutoff is not None:
        pp.loc[pp["month"] >= cutoff, "crossings"] = np.nan
    qs = cfg["evaluation"]["quantiles"]
    first = pd.Timestamp(cfg["evaluation"]["dev_first_target"] + "-01")
    skill_rows, latest_rows = [], []
    for h in cfg["origin_destination"]["horizons"]:
        d = design(pp, h, cfg["evaluation"]["surge_quantile"], weather=False)
        obs = d[d["y"].notna()]
        origins = sorted(o for o in obs["origin"].unique() if pd.Timestamp(o) >= first - pd.DateOffset(months=h))
        scores = {"seasonal_naive": [], "lgbm_quantile": []}
        for j in range(0, len(origins), 12):  # yearly refits keep this tractable
            T = pd.Timestamp(origins[j])
            train = obs[obs["target_month"] <= T]
            test = obs[obs["origin"].isin(origins[j:j + 12])]
            if len(train) < 200 or test.empty:
                continue
            for name in scores:
                m = build_model(name, cfg, seed).fit(train, pp, T)
                Q = m.predict(test)
                scores[name].append(pd.DataFrame({"pair": test["corridor"].to_numpy(), "origin": test["origin"].to_numpy(),
                                                  "wis": metrics.wis(test["y"].to_numpy(), Q, qs)}))
        if all(scores.values()):
            a = pd.concat(scores["lgbm_quantile"]).groupby("pair")["wis"].mean()
            b = pd.concat(scores["seasonal_naive"]).groupby("pair")["wis"].mean()
            sk = (1 - a / b).rename("skill").rename_axis("corridor").reset_index()
            sk["h"] = h
            sk["pooled_skill"] = float(1 - a.sum() / b.sum())
            skill_rows.append(sk)
        # final forecast from the latest origin with an observed value
        last_origin = obs.groupby("corridor")["origin"].max()
        m = build_model("lgbm_quantile", cfg, seed).fit(obs, pp, obs["target_month"].max())
        newest = d.groupby("corridor").tail(1)
        newest = newest[newest["lag0"].notna()]
        Q = m.predict(newest)
        lr = newest[["corridor", "origin", "target_month"]].copy()
        lr["h"] = h
        lr[[f"q{q}" for q in qs]] = Q
        latest_rows.append(lr)
        log(f"[outlook] h={h}: {newest['corridor'].nunique()} pairs, last data origin {last_origin.max():%Y-%m}")
    skill = pd.concat(skill_rows, ignore_index=True) if skill_rows else pd.DataFrame()
    latest = pd.concat(latest_rows, ignore_index=True) if latest_rows else pd.DataFrame()
    if not latest.empty:
        latest[["origin_iso3", "destination"]] = latest["corridor"].str.split(">", expand=True)
        thr = cfg["evaluation"]["skill_threshold"]
        if not skill.empty:
            latest = latest.merge(skill[["corridor", "h", "skill"]].rename(columns={"corridor": "c2"}),
                                  left_on=["corridor", "h"], right_on=["c2", "h"], how="left").drop(columns="c2")
        else:
            latest["skill"] = np.nan
        latest["label"] = np.where(latest["skill"] > thr, "forecast", "outlook (no proven skill)")
    return {"skill": skill, "latest": latest, "pair_panel": pp}
