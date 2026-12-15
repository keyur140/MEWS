# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL, ORCID 0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.
# Licence: AGPL-3.0-only (see LICENSE). Written with help from an AI assistant (see README, "Use of AI tools").
"""Write BENCHMARKS.md: every model against every benchmark, every route, every horizon, for both studies.

All numbers are read from the result tables kept in this repository; nothing is typed by hand.

    python tools/benchmarks_table.py            # writes BENCHMARKS.md
    python tools/benchmarks_table.py --check    # fails if BENCHMARKS.md is out of date
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "BENCHMARKS.md"

S1_REG = ROOT / "results/confirmatory_20261215/tables"
S1_DEV = ROOT / "results/exploratory_20261214/tables"
S2_DEV = ROOT / "global/results/dev_all_years_20261215"

ROUTE_NAMES = {
    "CENTRAL_MED": "EU: Central Mediterranean", "EASTERN_MED": "EU: Eastern Mediterranean",
    "WESTERN_MED": "EU: Western Mediterranean", "WESTERN_BALKANS": "EU: Western Balkans",
    "UK_CHANNEL": "UK: English Channel", "US_SOUTHWEST": "US: southwest land border",
    "WEST_AFRICAN_ATLANTIC": "EU: Atlantic route to the Canary Islands",
    "EASTERN_LAND_BORDER": "EU: eastern land border", "MEXICO_SOUTHERN": "Mexico",
    "DARIEN_GAP": "Panama: Darien",
}
S1_MODELS = {
    "climatology": "long-run average (floor)", "seasonal_naive": "same month last year (the benchmark)",
    "ets": "ETS (exponential smoothing)", "nb_glm": "negative-binomial regression",
    "qrf": "quantile regression forest", "lgbm_quantile": "gradient boosting, all routes pooled",
    "lgbm_quantile_single": "gradient boosting, one route at a time",
    "ensemble": "**ensemble (main model)**", "ensemble_no_weather": "ensemble without weather",
}
S2_MODELS = {
    "seasonal_naive": "same month last year (the benchmark)", "single": "own-route model (`single`)",
    "g_flat": "**worldwide model (`g_flat`, main)**", "g_spill": "worldwide + neighbour and policy signals",
    "reg_flat": "region models", "reg_spill": "region models + signals",
    "gr_flat": "worldwide + region level", "gr_spill": "worldwide + region level + signals",
}
RANK = {"R": "random", "A": "classic", "B": "statistical", "B1": "statistical", "B2": "statistical", "C": "local AI"}


def rows(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def skill(v: str) -> str:
    x = float(v)
    if abs(x) < 0.005:
        return "same"
    return f"{abs(x) * 100:.0f}% {'better' if x > 0 else 'worse'}"


def pct(v: str) -> str:
    return f"{float(v) * 100:.0f}%" if v not in ("", "nan") else "n/a"


def forecast_tables(data: list[dict], models: dict, horizons: list[int]) -> list[str]:
    out: list[str] = []
    routes = sorted({r["corridor"] for r in data}, key=lambda c: ROUTE_NAMES.get(c, c))
    for route in routes:
        out += [f"#### {ROUTE_NAMES.get(route, route)}", ""]
        head = "| Model | " + " | ".join(f"{h} mo" for h in horizons) + " | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |"
        out += [head, "|---" * (len(horizons) + 4) + "|"]
        for m, label in models.items():
            by_h = {int(r["h"]): r for r in data if r["corridor"] == route and r["model"] == m}
            if not by_h:
                continue
            cells = []
            for h in horizons:
                r = by_h.get(h)
                cells.append("benchmark" if m == "seasonal_naive" and r else (skill(r["skill_vs_naive"]) if r else "n/a"))
            r3 = by_h.get(3, {})
            out.append(f"| {label} | " + " | ".join(cells)
                       + f" | {r3.get('n', 'n/a')} | {pct(r3.get('cov80', ''))} | {pct(r3.get('cov95', ''))} |")
        out.append("")
    return out


def ranking_table(path: Path) -> list[str]:
    out = ["| Rung | Method | Decision months | NDCG@25 (1 is perfect) | Average precision | AI fallbacks |",
           "|---|---|---|---|---|---|"]
    for r in rows(path):
        out.append(f"| {r['rung']} ({RANK.get(r['rung'], '')}) | {r['model']} | {r['decision_months']} | "
                   f"{float(r['ndcg']):.3f} | {float(r['ap']):.3f} | {r.get('fallbacks') or '0'} |")
    return out + [""]


def build() -> str:
    s2 = []
    for h in (1, 3, 6, 12):
        s2 += rows(S2_DEV / f"summary_all_h{h}.csv")
    meta = json.loads((S2_DEV / "report_manifest.json").read_text()) if (S2_DEV / "report_manifest.json").exists() else {}
    L = [
        "# MEWS: every benchmark, every model, every route",
        "",
        "Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · KP26 Research Lab",
        "",
        "*Made by `python tools/benchmarks_table.py` from the result tables in this repository; nothing is typed by hand.*",
        "",
        "> **In easy words:** every forecast model is compared with the simplest honest guess, \"the same month last",
        "> year\" (the benchmark). \"40% better\" means its typical error (weighted interval score) was 40% smaller.",
        "> \"Inside 80% range\" should be near 80%. Misses and losses are shown as clearly as wins.",
        "",
        "| Part | Years | Status | Source tables |",
        "|---|---|---|---|",
        "| Study 1, registered test | 2019 onward (locked until the test) | **findings** (OSF [24w5n](https://osf.io/24w5n), results [qrdeg](https://osf.io/qrdeg)) | [results/confirmatory_20261215/tables](results/confirmatory_20261215/tables) |",
        "| Study 1, practice | 2014 to 2018 | practice, not findings | [results/exploratory_20261214/tables](results/exploratory_20261214/tables) |",
        "| Study 2, development | 2014 to 2026, seen by the author | practice, not findings; the test is the sealed 2027 issues (OSF [4th9d](https://osf.io/4th9d)) | [global/results/dev_all_years_20261215](global/results/dev_all_years_20261215) |",
        "| Live forecasts | from December 2026 | checked month by month | [live/LIVE_RESULTS.md](live/LIVE_RESULTS.md) and the [track-record page](https://keyur140.github.io/MEWS/) |",
        "",
        "## Study 1, registered test (2019 onward): forecasts",
        "",
    ]
    L += forecast_tables(rows(S1_REG / "scores_summary.csv"), S1_MODELS, [1, 3, 6, 12, 24])
    L += ["## Study 1, registered test: early-warning list (which origin-to-destination pairs surge)", ""]
    L += ranking_table(S1_REG / "ranking_ladder.csv")
    L += ["## Study 1, practice years 2014 to 2018 (not findings): forecasts", ""]
    L += forecast_tables(rows(S1_DEV / "scores_summary.csv"), S1_MODELS, [1, 3, 6, 12, 24])
    L += ["## Study 1, practice years: early-warning list", ""]
    L += ranking_table(S1_DEV / "ranking_ladder.csv")
    L += ["## Study 2, development back-test 2014 to 2026 (not findings): forecasts on 10 routes", "",
          "`single` is the seasonal naive forecast where a route had fewer than 60 training rows.", ""]
    L += forecast_tables(s2, S2_MODELS, [1, 3, 6, 12])
    if meta:
        L += ["Registered-question results on this practice data: [global/results/dev_all_years_20261215/README.md]"
              "(global/results/dev_all_years_20261215/README.md).", ""]
    return "\n".join(L).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text = build()
    if a.check:
        ok = OUT.exists() and OUT.read_text() == text
        print("BENCHMARKS.md is up to date" if ok else "BENCHMARKS.md is out of date: run python tools/benchmarks_table.py")
        return 0 if ok else 1
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
