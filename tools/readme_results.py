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


MODEL_NAMES = {"climatology": "long-run average (floor)", "seasonal_naive": "same month last year (the benchmark)",
               "ets": "ETS (exponential smoothing)", "nb_glm": "negative-binomial regression", "qrf": "quantile regression forest",
               "lgbm_quantile": "gradient boosting, all routes pooled", "lgbm_quantile_single": "gradient boosting, one route at a time",
               "ensemble": "**ensemble (main model)**", "ensemble_no_weather": "ensemble without weather"}
ORDER = list(MODEL_NAMES)


def benchmark_table(run: Path) -> str:
    """Every forecasting model against the benchmark at every distance ahead, pooled over routes (weighted by forecasts)."""
    s = pd.read_csv(run / "tables" / "scores_summary.csv")
    hs = sorted(s["h"].unique())
    out = ["| Model | " + " | ".join(f"{h} mo" for h in hs) + " | Inside 8-in-10 range (3 mo) | Inside 95-in-100 range (3 mo) | Surge Brier (3 mo) |",
           "|---|" + "---|" * (len(hs) + 3)]
    for m in [m for m in ORDER if m in set(s["model"])] + sorted(set(s["model"]) - set(ORDER)):
        g = s[s["model"] == m]
        nai = s[s["model"] == "seasonal_naive"]
        cells = []
        for h in hs:
            a, b = g[g["h"] == h], nai[nai["h"] == h]
            k = a.merge(b, on=["corridor", "h"], suffixes=("", "_n"))
            cells.append("benchmark" if m == "seasonal_naive" else
                         (pct(1 - k["wis"].sum() / k["wis_n"].sum()) if len(k) and k["wis_n"].sum() > 0 else "n/a"))
        g3 = g[g["h"] == 3]
        w = g3["n"].sum()
        cov = lambda c: f"{round(100 * (g3[c] * g3['n']).sum() / w)}%" if w else "n/a"
        bri = f"{(g3['surge_brier'] * g3['n']).sum() / w:.3f}" if w and g3["surge_brier"].notna().any() else "n/a"
        out.append(f"| {MODEL_NAMES.get(m, m)} | " + " | ".join(cells) + f" | {cov('cov80')} | {cov('cov95')} | {bri} |")
    return "\n".join(out)


def tests_table(ht: dict) -> str:
    out = ["| Test | n | Estimate [95% CI] | p | p (Holm) | Significant |", "|---|---|---|---|---|---|"]
    f = lambda x: "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else (f"{x:.3f}" if abs(x) >= 0.001 or x == 0 else f"{x:.1e}")
    for k, t in ht["tests"].items():
        if "elasticity" in t:
            est, ci = f"elasticity {f(t['elasticity'])}", t.get("ci95") or [None, None]
        elif t.get("test") == "tost_equivalence":
            est, ci = f"relative WIS change {f(t.get('rel_change'))} (margin +/-{t.get('margin')})", [None, None]
        elif "ndcg_gain" in t:
            est, ci = f"NDCG@25 gain {f(t['ndcg_gain'])}", t.get("ci95_ndcg_gain") or [None, None]
        else:
            est, ci = f"score difference {f(t.get('mean_diff'))}", t.get("ci95_mean_diff") or [None, None]
        cis = "" if ci[0] is None or (isinstance(ci[0], float) and math.isnan(ci[0])) else f" [{f(ci[0])}, {f(ci[1])}]"
        out.append(f"| {k} | {t.get('n', t.get('n_obs', ''))} | {est}{cis} | {f(t.get('p'))} | {f(t.get('p_holm'))} | "
                   f"{'yes' if t.get('reject') else ('not testable: ' + t['note'] if t.get('p') is None and t.get('note') else 'no')} |")
    return "\n".join(out)


def ladder_table(run: Path) -> str:
    lad = pd.read_csv(run / "tables" / "ranking_ladder.csv")
    out = ["| Step | Model | Months | NDCG@25 | Average precision | Precision@10 | Order kept from step B (AI answer invalid) |",
           "|---|---|---|---|---|---|---|"]
    for _, r in lad.iterrows():
        fb = r.get("fallbacks")
        out.append(f"| {r['rung']} | {NAMES.get(r['rung'], r['model'])}{' (' + r['model'].replace('llm_', '').title() + ')' if r['rung'] == 'C' else ''} | "
                   f"{int(r['decision_months'])} | {r['ndcg']:.3f} | {r['ap']:.3f} | {r['p_at_k']:.3f} | {'' if pd.isna(fb) else int(fb)} |")
    return "\n".join(out)


def pfmt(p) -> str:
    return "n/a" if p is None else ("< 0.001" if p < 0.001 else f"{p:.3f}")


def verdict_detail(h: str, v: dict, tests: dict) -> str:
    """Short, specific detail for one registered question, read from its tests (never the bare smallest p)."""
    T = {k.split("_", 1)[1]: t for k, t in tests.items() if k.startswith(h + "_")}
    if "significant_corridors" in v:
        no = [k.replace("_", " ").title() for k, t in T.items() if not t.get("reject")]
        return f"{v['significant_corridors']} of {v['of']} routes significant" + (f"; not significant: {', '.join(no)}" if no else "")
    if h == "H2" and "POOLED" in T:
        rc = T["POOLED"].get("rel_change") or 0.0
        return f"shared model {abs(round(100 * rc))}% {'worse' if rc > 0 else 'better'} on surge months; corrected p {pfmt(T['POOLED'].get('p_holm'))}"
    if h == "H3" and {"SEA", "LAND"} <= set(T):
        return (f"sea routes: no gain, corrected p {pfmt(T['SEA'].get('p_holm'))}; land routes: no change as predicted, "
                f"corrected p {pfmt(T['LAND'].get('p_holm'))}; both parts needed")
    if h == "H4" and "elasticity" in T.get("ELASTICITY", {}):
        t = T["ELASTICITY"]; ci = t.get("ci95") or [float("nan")] * 2
        return f"elasticity {t['elasticity']:.2f}, 95% CI {ci[0]:.2f} to {ci[1]:.2f}; corrected p {pfmt(t.get('p_holm'))}"
    if h == "H5":
        return "; ".join(f"{k.title()}: NDCG@25 gain {t.get('ndcg_gain', float('nan')):+.3f}, corrected p {pfmt(t.get('p_holm'))}"
                         for k, t in T.items())
    ps = [t.get("p_holm") for t in T.values() if t.get("p_holm") is not None]
    return f"smallest corrected p {pfmt(min(ps))}" if ps else "not testable"


def easy_words(run: Path, ht: dict, h_main: int = 3) -> list[str]:
    """A few plain sentences, every number computed from the run files."""
    s = pd.read_csv(run / "tables" / "scores_summary.csv")
    e = s[(s["model"] == "ensemble") & (s["h"] == h_main)]
    better = e[e["skill_vs_naive"] > 0]
    v = ht["verdicts"]
    cov = float((e["cov80"] * e["n"]).sum() / e["n"].sum())
    out = ["**In easy words:**", "",
           f"- {h_main} months ahead, the main model's error was smaller than the simple 'same month last year' guess on "
           f"{len(better)} of {len(e)} routes, by {round(100 * better['skill_vs_naive'].min())}% to "
           f"{round(100 * better['skill_vs_naive'].max())}%"
           + (f"; on {v['H1']['significant_corridors']} of them the evidence was strong enough to count (H1 needed 4)." if "H1" in v else "."),
           f"- Its 8-in-10 ranges held the real number {round(100 * cov)}% of the time (the aim is 80%)."]
    t4 = ht["tests"].get("H4_ELASTICITY", {})
    if "elasticity" in t4:
        ci = t4.get("ci95") or [float("nan")] * 2
        out.append(f"- Months with 10% more crossings had about {10 * t4['elasticity']:.1f}% more recorded dead and missing "
                   f"(range {10 * ci[0]:.1f}% to {10 * ci[1]:.1f}%): a link in recorded data, not proof of cause (H4).")
    no = {"H2": "one model trained on all routes together was not better at spotting surge months than one model per route",
          "H3": "sea-weather data did not improve 1-month forecasts on sea routes",
          "H5": "neither local AI model improved the early-warning list"}
    nos = [f"{txt} ({h})" for h, txt in no.items() if h in v and not v[h]["supported"]]
    if nos:
        out.append("- Not supported: " + "; ".join(nos) + ". These are results too: they say what the system cannot do.")
    return out


def confirmatory_block(run: Path, osf: str) -> str:
    man = json.loads((run / "manifest.json").read_text())
    ht = json.loads((run / "tables" / "hypothesis_tests.json").read_text())
    ver = json.loads((run / "verification.json").read_text())
    s = pd.read_csv(run / "tables" / "scores_summary.csv")
    tab, k = skill_table(run)
    sup = [h for h, v in ht["verdicts"].items() if v["supported"]]
    no = [h for h, v in ht["verdicts"].items() if not v["supported"]]
    L = [f"> **Registered result** (preregistered on OSF: {osf}; run `{man['run_id']}`; forecasts for target months from 2019-01 "
         f"onward, never seen while the system was built). Verification: {ver['n_checks']} checks, {ver['n_run'] - ver['n_failed']} passed, "
         f"{ver['n_failed']} failed, {ver['n_skipped']} not applicable. Supported: {', '.join(sup) or 'none'}. "
         f"Not supported: {', '.join(no) or 'none'}.", "",
         *easy_words(run, ht), "",
         "**The five registered questions** (12 tests, Holm-corrected together at 5%):", "",
         "| | Question | Registered result |", "|---|---|---|"]
    for h, v in ht["verdicts"].items():
        extra = verdict_detail(h, v, ht["tests"])
        L.append(f"| {h} | {HTXT.get(h, v['statement'])} | {'**supported**' if v['supported'] else 'not supported'} ({extra}) |")
    L += ["", "**Main model against the benchmark, by route and distance ahead** (\"better\" = smaller weighted interval score than the same month last year):", "", tab,
          "", "**All benchmarks: every model, all routes pooled** (error compared with the benchmark; range coverage should be near 80% and 95%; lower Brier is better) Every model on every route and every horizon, for both studies: **[BENCHMARKS.md](BENCHMARKS.md)**.", "",
          benchmark_table(run), "", "**All 12 registered tests in full:**", "", tests_table(ht), "",
          "**Model ladder for the early-warning list** (which origin-to-destination pairs will surge; 1 is perfect):", "", ladder_table(run), "",
          (f"**Easy-language colour report with graphs and impact:** [results/{run.name}/report/MEWS_registered_results_report.pdf]"
           f"(results/{run.name}/report/MEWS_registered_results_report.pdf)\n\n"
           if (run / "report" / "MEWS_registered_results_report.pdf").exists() else "")
          + f"Every number above is read from the run files by `tools/readme_results.py`; nothing is typed by hand. Full tables: "
          f"[results/{run.name}](results/{run.name}). Practice results on 2014 to 2018 are kept below for comparison."]
    return "\n".join(L)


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
    ap.add_argument("run", type=Path, nargs="?", help="practice (exploratory) run; leave out to keep the practice block as it is")
    ap.add_argument("--global-run", type=Path); ap.add_argument("--guard", type=Path)
    ap.add_argument("--readme", type=Path, default=Path("README.md"))
    ap.add_argument("--confirmatory", type=Path, help="registered (confirmatory) run folder: its block goes above the practice results")
    ap.add_argument("--osf", default="https://osf.io/24w5n")
    a = ap.parse_args()
    s = a.readme.read_text(encoding="utf-8")
    if a.confirmatory:
        C, D = "<!-- CONFIRMATORY:START -->", "<!-- CONFIRMATORY:END -->"
        new = C + "\n" + confirmatory_block(a.confirmatory, a.osf) + "\n" + D
        if C in s:
            s = s[:s.index(C)] + new + s[s.index(D) + len(D):]
        else:
            h = s.index("## Results so far")
            s = s[:h] + "## Registered results (confirmatory test, 2019 onward)\n\n" + new + "\n\n" + s[h:]
    if a.run:
        i, j = s.index(A), s.index(B)
        s = s[:i + len(A)] + "\n" + block(a.run, a.global_run, a.guard) + "\n" + s[j:]
        print("README practice block rewritten from", a.run.name)
    a.readme.write_text(s, encoding="utf-8")
    if a.confirmatory:
        print("README registered-results block rewritten from", a.confirmatory.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
