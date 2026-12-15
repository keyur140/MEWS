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
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from readme_results import verdict_detail  # noqa: E402  (same wording as the README, read from the run files)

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


HTXT = {"H1": "Does the main model beat the simple 'same month last year' guess, 3 months ahead, on at least 4 of 6 routes?",
        "H2": "Does one model trained on all routes spot surge months better than one model per route?",
        "H3": "Does sea weather help 1-month forecasts on sea routes, and not on land routes?",
        "H4": "Do months with more crossings also have more recorded deaths and missing people?",
        "H5": "Can a local AI, with all names hidden, improve the early-warning ranking?"}


def load_results(run: Path) -> dict | None:
    """The registered answers, every benchmark and the ranking ladder, read from a confirmatory run."""
    man = json.loads((run / "manifest.json").read_text())
    f = run / "tables" / "hypothesis_tests.json"
    if man["stage"] != "confirmatory" or "_live_" in run.name or not f.exists():
        return None
    ht = json.loads(f.read_text())
    verdicts = []
    for h, v in ht["verdicts"].items():
        verdicts.append([h, HTXT.get(h, v["statement"]), bool(v["supported"]), verdict_detail(h, v, ht["tests"])])
    tests = [[k, t.get("n", t.get("n_obs")), _r(t.get("p"), 4) if t.get("p") is not None else None,
              _r(t.get("p_holm"), 4) if t.get("p_holm") is not None else None, bool(t.get("reject")), t.get("note", "")]
             for k, t in ht["tests"].items()]
    sc = pd.read_csv(run / "tables" / "scores_summary.csv")
    nai = sc[sc["model"] == BENCH][["corridor", "h", "wis"]].rename(columns={"wis": "wis_n"})
    k = sc.merge(nai, on=["corridor", "h"])
    g = k.groupby(["model", "h"]).agg(wis=("wis", "sum"), wis_n=("wis_n", "sum")).reset_index()
    g["skill"] = 1 - g["wis"] / g["wis_n"]
    hs = sorted(int(h) for h in g["h"].unique())
    bench = []
    for m in sorted(g["model"].unique(), key=lambda m: (m == MAIN, m)):
        gm = g[g["model"] == m].set_index("h")["skill"]
        s3 = sc[(sc["model"] == m) & (sc["h"] == 3)]
        w = s3["n"].sum()
        bench.append([m, [_r(gm.get(h), 3) for h in hs], _r((s3["cov80"] * s3["n"]).sum() / w, 3) if w else None,
                      _r((s3["cov95"] * s3["n"]).sum() / w, 3) if w else None])
    lf = run / "tables" / "ranking_ladder.csv"
    ladder = []
    if lf.exists():
        for _, r in pd.read_csv(lf).iterrows():
            ladder.append([r["rung"], r["model"], int(r["decision_months"]), _r(r["ndcg"], 3), _r(r["ap"], 3), _r(r["p_at_k"], 3),
                           None if pd.isna(r.get("fallbacks")) else int(r["fallbacks"])])
    ver = json.loads((run / "verification.json").read_text()) if (run / "verification.json").exists() else {}
    return {"run": run.name, "verdicts": verdicts, "tests": tests, "hs": hs, "bench": bench, "ladder": ladder,
            "checks": [ver.get("n_run"), ver.get("n_failed"), ver.get("n_skipped")]}


def load_ledger(live: Path) -> list:
    """Every sealed issue (real and practice) with its seal and, where the vintage rule allows, the checked result."""
    out = []
    for kind in ("issues", "practice"):
        for d in sorted((live / kind).iterdir()) if (live / kind).exists() else []:
            if not (d / "SHA256SUMS").exists():
                continue
            man = json.loads((d / "issue_manifest.json").read_text())
            root = (d / "ISSUE_ROOT.txt").read_text().split("SHA-256 of SHA256SUMS:")[-1].strip()
            fc = pd.read_csv(d / "forecasts.csv", parse_dates=["origin", "target_month"])
            sf = live / "scores" / f"scores_{kind}_{d.name}.csv"
            sc = pd.read_csv(sf, parse_dates=["target_month"]) if sf.exists() else pd.DataFrame()
            got = {(r["corridor"], r["target_month"]): r["y"] for _, r in sc.iterrows()} if len(sc) else {}
            rows = [[r["corridor"], int(r["h"]), r["target_month"].strftime("%Y-%m"), _r(r["q0.1"], 0), _r(r["q0.5"], 0),
                     _r(r["q0.9"], 0), _r(got.get((r["corridor"], r["target_month"]), float("nan")), 0)]
                    for _, r in fc.sort_values(["corridor", "h"]).iterrows()]
            rec = live / kind / f"{d.name}_osf_registration.json"
            osf = (json.loads(rec.read_text()).get("url") or "") if rec.exists() else ""
            out.append({"month": d.name, "practice": kind == "practice", "sealed": man["sealed_utc"][:16].replace("T", " "),
                        "root": root, "data_to": man.get("newest_data_month"), "run": man.get("run_id"), "rows": rows,
                        "osf": osf})
    return sorted(out, key=lambda x: x["month"], reverse=True)


def apply_now_issue(data: dict, issue: Path) -> None:
    """Show a sealed issue's forecasts under 'Now' (the public, sealed numbers), instead of the run's own latest table."""
    man = json.loads((issue / "issue_manifest.json").read_text())
    fc = pd.read_csv(issue / "forecasts.csv", parse_dates=["origin", "target_month"])
    for c, r in data["routes"].items():
        lt = fc[fc["corridor"] == c].sort_values("h")
        if len(lt):
            r["outlook"] = [[int(x["h"]), x["target_month"].strftime("%Y-%m"), _r(x["q0.1"], 0), _r(x["q0.5"], 0), _r(x["q0.9"], 0)]
                            for _, x in lt.iterrows()]
            r["outlook_made"] = lt["origin"].max().strftime("%Y-%m")
    pf = issue / "forecasts_country_pairs.csv"
    if pf.exists():
        od = pd.read_csv(pf, parse_dates=["origin", "target_month"])
        data["pairs"] = [[x["origin_iso3"], x["destination"], int(x["h"]), x["target_month"].strftime("%Y-%m"), _r(x["q0.1"], 0),
                          _r(x["q0.5"], 0), _r(x["q0.9"], 0), _r(x["skill"], 2)] for _, x in od.sort_values("q0.5", ascending=False).iterrows()]
        data["pairs_made"] = od["origin"].max().strftime("%Y-%m") if len(od) else None
    root = (issue / "ISSUE_ROOT.txt").read_text().split("SHA-256 of SHA256SUMS:")[-1].strip()
    data["now_issue"] = {"month": issue.name, "practice": bool(man.get("practice")), "root": root,
                         "sealed": man["sealed_utc"][:16].replace("T", " "), "data_to": man.get("newest_data_month"),
                         "left_out": [[x["route"], x["month"], "in progress" if "daily file" in x["reason"] else "shown as 0, not reported yet"]
                                      for x in man.get("months_left_out") or []]}


def build(runs: list[Path], out: Path, osf_url: str = "", live: Path | None = None, results_run: Path | None = None,
          doi: str = "", report_url: str = "", now_issue: Path | None = None, results_osf: str = "", results_doi: str = "") -> dict:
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
    data["status"] = {"exploratory": "practice", "confirmatory": "registered"}.get(stage, stage)
    if "_live_" in data["runs"][0]["run"] and now_issue is None:
        data["status"] = "live"  # a live run without a named issue: counted issues only (practice issues pass --now-issue)
    data["osf_url"] = osf_url
    data["doi"], data["report_url"] = doi, report_url
    data["results_osf"], data["results_doi"] = results_osf, results_doi
    data["ledger"] = load_ledger(live) if live else []
    data["now_issue"] = None
    if now_issue is not None:
        apply_now_issue(data, now_issue)
        if not data["now_issue"]["practice"]:
            data["status"] = "live"
    data["results"] = next((r for r in (load_results(x) for x in ([results_run] if results_run else runs)) if r), None)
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


def refresh(out: Path, live: Path) -> dict:
    """Re-render the page from its own data file with a fresh ledger (for example after an issue got its OSF link).

    Nothing else changes: forecasts, track record and results stay exactly as the last full build wrote them."""
    data = json.loads((out / "data" / "site_data.json").read_text(encoding="utf-8"))
    data["ledger"] = load_ledger(live)
    data["built_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    js = json.dumps(data, separators=(",", ":"), sort_keys=True)
    (out / "data" / "site_data.json").write_text(js, encoding="utf-8")
    tpl = (Path(__file__).parent / "site_template.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(tpl.replace("/*__DATA__*/null", js), encoding="utf-8")
    data["site_data_sha256"] = hashlib.sha256(js.encode()).hexdigest()
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="*", type=Path)
    ap.add_argument("--refresh-ledger", action="store_true",
                    help="only re-read the sealed issues (and their OSF links) into the existing page; no run needed")
    ap.add_argument("--out", type=Path, default=Path("site"))
    ap.add_argument("--osf-url", default="")
    ap.add_argument("--doi", default="")
    ap.add_argument("--report-url", default="", help="link to the easy-language PDF of the registered results")
    ap.add_argument("--live", type=Path, default=Path(__file__).resolve().parent.parent / "live", help="folder with the sealed issues")
    ap.add_argument("--results-run", type=Path, help="the registered (confirmatory) run, when the page is built from a live run")
    ap.add_argument("--now-issue", type=Path, help="sealed issue folder whose forecasts are shown under 'Now' (default: none)")
    ap.add_argument("--results-osf", default="", help="URL of the OSF registration that holds the registered results")
    ap.add_argument("--results-doi", default="", help="DOI of that registration")
    a = ap.parse_args()
    if a.refresh_ledger:
        d = refresh(a.out, a.live)
        print(f"ledger refreshed in {a.out}: {len(d['ledger'])} sealed issues; data sha256 {d['site_data_sha256']}")
        return 0
    if not a.runs:
        ap.error("give at least one run folder (or --refresh-ledger)")
    d = build(a.runs, a.out, a.osf_url, a.live, a.results_run, a.doi, a.report_url, a.now_issue, a.results_osf, a.results_doi)
    n = sum(len(t) for r in d["routes"].values() for t in r["track"].values())
    print(f"site written to {a.out}: {len(d['routes'])} routes, {n} checked forecasts, {len(d['pairs'])} country pairs; "
          f"status {d['status']}; {len(d['ledger'])} sealed issues; registered results {'yes' if d['results'] else 'no'}; data sha256 {d['site_data_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
