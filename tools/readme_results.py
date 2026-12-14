# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Write the results block of README.md from run files, so every number is read, never typed.

    python tools/readme_results.py RUN_DIR [--global-run RUN_DIR] [--guard guard_summary.csv] [--readme README.md]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

A, B = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
NAMES = {"R": "random order", "A": "last value carried forward", "B1": "logistic regression", "B2": "random forest",
         "B": "gradient boosting (tuned on past years)", "C": "local AI re-ranking, names hidden"}
HTXT = {"H1": "Beats the simple benchmark 3 months ahead on at least 4 of 6 routes",
        "H2": "One model trained on all routes predicts surge months better than one model per route",
        "H3": "Sea-weather data improve 1-month forecasts on sea routes, not on land routes",
        "H4": "Months with more crossings have more recorded deaths (positive elasticity)",
        "H5": "A local AI model with names hidden improves the early-warning ranking"}


def pct(x):
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{abs(round(100 * x))}% {'better' if x > 0 else 'worse'}"


def skill_table(run: Path, only=None) -> tuple[str, dict]:
    cfg = json.loads((run / "config_effective.json").read_text())
    s = pd.read_csv(run / "tables" / "scores_summary.csv")
    s = s[s["model"] == "ensemble"]
    if only is not None:
        s = s[s["corridor"].isin(only)]
    hs = sorted(s["h"].unique())
    out = ["| Route | " + " | ".join(f"{h} mo" for h in hs) + " | Inside 8-in-10 range (3 mo) |", "|---|" + "---|" * (len(hs) + 1)]
    for c, g in s.groupby("corridor", sort=False):
        g = g.set_index("h")
        out.append(f"| {cfg['corridors'][c]['label']} | " + " | ".join(pct(g.at[h, "skill_vs_naive"]) if h in g.index else "n/a" for h in hs)
                   + f" | {round(100 * g.at[3, 'cov80'])}% |")
    s3 = s[s["h"] == 3]
    return "\n".join(out), {"beat": int((s3["skill_vs_naive"] > 0).sum()), "of": int(len(s3)), "n": int(s3["n"].sum()),
                            "cov": float((s3["cov80"] * s3["n"]).sum() / s3["n"].sum()), "routes": list(s3["corridor"])}


def block(run: Path, grun: Path | None, guard: Path | None) -> str:
    man = json.loads((run / "manifest.json").read_text())
    ht = json.loads((run / "tables" / "hypothesis_tests.json").read_text())
    tab, k = skill_table(run)
    L = [f"> **Practice result, not a finding** (run `{man['run_id']}`, years 2014 to 2018 only; everything from 2019 stayed locked): "
         f"three months ahead the main model beat the simple benchmark (the same month one year earlier) on {k['beat']} of {k['of']} routes "
         f"over {k['n']} monthly forecasts, and its 8-in-10 ranges held the real number {round(100 * k['cov'])}% of the time.", "",
         "**Error compared with the simple benchmark, by distance ahead** (\"better\" = smaller error):", "", tab, "",
         "**The five registered questions on the practice years** (12 tests, Holm-corrected together):", "",
         "| | Question | Practice result |", "|---|---|---|"]
    for h, v in ht["verdicts"].items():
        ps = [t.get("p_holm") for kk, t in ht["tests"].items() if kk.startswith(h + "_") and t.get("p_holm") is not None]
        extra = f"{v['significant_corridors']} of {v['of']} routes significant" if "significant_corridors" in v else (f"smallest corrected p = {min(ps):.3f}" if ps else "not testable")
        L.append(f"| {h} | {HTXT.get(h, v['statement'])} | {'**supported**' if v['supported'] else 'not supported'} ({extra}) |")
    lad = pd.read_csv(run / "tables" / "ranking_ladder.csv")
    L += ["", "**Model ladder for the early-warning list** (which origin-to-destination pairs will surge; NDCG, 1 is perfect):", "",
          "| Step | Model | Months | NDCG | Order kept from step B (AI answer invalid) |", "|---|---|---|---|---|"]
    for _, r in lad.iterrows():
        fb = r.get("fallbacks")
        L.append(f"| {r['rung']} | {NAMES.get(r['rung'], r['model'])}{' (' + r['model'].replace('llm_', '').title() + ')' if r['rung'] == 'C' else ''} | {int(r['decision_months'])} | {r['ndcg']:.3f} | "
                 f"{'' if pd.isna(fb) else int(fb)} |")
    sup = [h for h, v in ht["verdicts"].items() if v["supported"]]
    no = [h for h, v in ht["verdicts"].items() if not v["supported"]]
    L += ["", f"Honest reading: on the practice years, supported: {', '.join(sup) or 'none'}; not supported: {', '.join(no) or 'none'}. "
          "A separate check on 25 November 2026 showed that the Central Mediterranean result depends on the 3x safety cap "
          "(it is not significant with a 10x cap). Problems and what was done about each are in [ISSUES.md](ISSUES.md) and in "
          "the preregistration, section 6.5. The registered test on the locked years decides; these numbers do not."]
    if grun:
        gman = json.loads((grun / "manifest.json").read_text())
        new = [c for c in json.loads((grun / "config_effective.json").read_text())["global_exploratory"]["added_routes"]]
        gtab, gk = skill_table(grun, only=new)
        L += ["", f"**Global development run** (run `{gman['run_id']}`, study 2, same locked years, no AI step): three more routes with official "
              "monthly data. Not part of the registered study.", "", gtab]
        if guard and guard.exists():
            g = pd.read_csv(guard)
            g3 = g[g["h"] == 3].set_index("corridor")
            w = [c for c in ("WESTERN_BALKANS", "EASTERN_MED") if c in g3.index]
            if w:
                L += ["", "Honest-range rule of the global version (ranges widened using only outcomes already known), 3 months ahead: "
                      + "; ".join(f"{c.replace('_', ' ').title()} coverage {round(100 * g3.at[c, 'cov80_model'])}% to {round(100 * g3.at[c, 'cov80_guarded'])}%" for c in w) + "."]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path); ap.add_argument("--global-run", type=Path); ap.add_argument("--guard", type=Path)
    ap.add_argument("--readme", type=Path, default=Path("README.md"))
    a = ap.parse_args()
    s = a.readme.read_text(encoding="utf-8")
    i, j = s.index(A), s.index(B)
    a.readme.write_text(s[:i + len(A)] + "\n" + block(a.run, a.global_run, a.guard) + "\n" + s[j:], encoding="utf-8")
    print("README results block rewritten from", a.run.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
