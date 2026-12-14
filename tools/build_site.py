# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Build the public track-record website (one self-contained page) from finished runs.

    python tools/build_site.py --out site RUN_DIR [RUN_DIR ...]

The first run that contains a route supplies that route. Every month of every route is shown with the
forecast made in advance, the real number, and whether the real number fell inside the forecast range,
misses included. Aggregate monthly totals only; nothing about individuals.

Safety: outcomes on or after the locked holdout start are written only if the run is a confirmatory or
live run. An exploratory run can never show them (the builder stops instead).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path

import pandas as pd

MAIN, BENCH = "ensemble", "seasonal_naive"


def _r(x, nd=1):
    return None if pd.isna(x) else round(float(x), nd)


def load_run(run: Path) -> dict:
    cfg = json.loads((run / "config_effective.json").read_text())
    man = json.loads((run / "manifest.json").read_text())
    stage = man["stage"]
    lock = pd.Timestamp(str(cfg["holdout"]["start"]) + "-01")
    fc = pd.read_csv(run / "tables" / "forecasts_backtest.csv.gz", parse_dates=["origin", "target_month"])
    fc = fc[fc["model"].isin([MAIN, BENCH])]
    if stage == "exploratory" and (fc.loc[fc["y"].notna(), "target_month"] >= lock).any():
        raise SystemExit(f"{run.name}: exploratory run holds outcomes from the locked years; refusing to publish")
    sc = pd.read_csv(run / "tables" / "scores_summary.csv")
    latest = pd.read_csv(run / "tables" / "forecasts_latest.csv", parse_dates=["origin", "target_month"])
    od = pd.read_csv(run / "tables" / "od_latest.csv", parse_dates=["origin", "target_month"])
    routes = {}
    for c, g in fc.groupby("corridor"):
        info = cfg["corridors"].get(c, {})
        track, score = {}, {}
        for h, gh in g.groupby("h"):
            m = gh[gh["model"] == MAIN].set_index("target_month").sort_index()
            b = gh[gh["model"] == BENCH].set_index("target_month")["q0.5"]
            m = m[m["y"].notna()]
            track[str(h)] = [[t.strftime("%Y-%m"), _r(r["y"], 0), _r(r["q0.1"], 0), _r(r["q0.5"], 0), _r(r["q0.9"], 0),
                              _r(b.get(t), 0), r["origin"].strftime("%Y-%m")] for t, r in m.iterrows()]
            s = sc[(sc["corridor"] == c) & (sc["h"] == h)].set_index("model")
            if MAIN in s.index and BENCH in s.index:
                score[str(h)] = {"n": int(s.at[MAIN, "n"]), "skill": _r(s.at[MAIN, "skill_vs_naive"], 3),
                                 "cov80": _r(s.at[MAIN, "cov80"], 3), "cov95": _r(s.at[MAIN, "cov95"], 3),
                                 "wis": _r(s.at[MAIN, "wis"], 1), "wis_bench": _r(s.at[BENCH, "wis"], 1)}
        lt = latest[latest["corridor"] == c].sort_values("h")
        routes[c] = {"label": info.get("label", c), "kind": info.get("kind", ""), "run": run.name, "stage": stage,
                     "track": track, "score": score,
                     "outlook": [[int(r["h"]), r["target_month"].strftime("%Y-%m"), _r(r["q0.1"], 0), _r(r["q0.5"], 0),
                                  _r(r["q0.9"], 0)] for _, r in lt.iterrows()],
                     "outlook_made": lt["origin"].max().strftime("%Y-%m") if len(lt) else None}
    pairs = [[r["origin_iso3"], r["destination"], int(r["h"]), r["target_month"].strftime("%Y-%m"), _r(r["q0.1"], 0),
              _r(r["q0.5"], 0), _r(r["q0.9"], 0), _r(r["skill"], 2)] for _, r in od.sort_values("q0.5", ascending=False).iterrows()]
    return {"routes": routes, "pairs": pairs, "pairs_made": od["origin"].max().strftime("%Y-%m") if len(od) else None,
            "meta": {"run": run.name, "stage": stage, "code_sha256": man["code_sha256"],
                     "data_snapshot_sha256": man["data_snapshot_sha256"], "holdout_start": str(cfg["holdout"]["start"]),
                     "llm": cfg.get("_run", {}).get("llm")}}


def build(runs: list[Path], out: Path, osf_url: str = "") -> dict:
    data = {"routes": {}, "runs": [], "pairs": [], "pairs_made": None}
    for i, run in enumerate(runs):
        d = load_run(run)
        data["runs"].append(d["meta"])
        for c, v in d["routes"].items():
            if c not in data["routes"]:
                v["study"] = "registered six routes" if i == 0 else "global development"
                data["routes"][c] = v
        if i == 0:
            data["pairs"], data["pairs_made"] = d["pairs"], d["pairs_made"]
    stage = data["runs"][0]["stage"]
    data["status"] = "live" if "_live_" in data["runs"][0]["run"] else {"exploratory": "practice", "confirmatory": "registered"}.get(stage, stage)
    data["osf_url"] = osf_url
    data["built_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out.mkdir(parents=True, exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    js = json.dumps(data, separators=(",", ":"), sort_keys=True)
    (out / "data" / "site_data.json").write_text(js, encoding="utf-8")
    tpl = (Path(__file__).parent / "site_template.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(tpl.replace("/*__DATA__*/null", js), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    data["site_data_sha256"] = hashlib.sha256(js.encode()).hexdigest()
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=Path("site"))
    ap.add_argument("--osf-url", default="")
    a = ap.parse_args()
    d = build(a.runs, a.out, a.osf_url)
    n = sum(len(t) for r in d["routes"].values() for t in r["track"].values())
    print(f"site written to {a.out}: {len(d['routes'])} routes, {n} checked forecasts, {len(d['pairs'])} country pairs; "
          f"status {d['status']}; data sha256 {d['site_data_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
