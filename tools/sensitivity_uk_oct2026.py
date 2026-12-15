# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Sensitivity check for issue 29 (docs/issues_log.yaml). Secondary; it does not replace any registered result.

The frozen data snapshot (20261125T120000Z) holds the Home Office file "31 October 2026 Small boats - time series",
whose daily rows end on 30 October 2026. So the registered data had October 2026 (the last UK target month) with
30 of its 31 days: 2,673 people. The Home Office file of 11 December 2026 has the missing day (31 October: 259
people), so the complete month is 2,932.

No forecast depends on that value (every forecast for October 2026 was made from an earlier month); only the
scores of the 45 UK forecasts for October 2026 (9 models x 5 horizons) do. This tool:
  1. re-scores the registered run with the registered code and checks that it reproduces the registered
     hypothesis tests exactly (otherwise it stops);
  2. re-scores with the complete October value and runs the same 12 tests (one Holm family) again;
  3. writes a JSON and a Markdown table of both.

  python tools/sensitivity_uk_oct2026.py runs/20261215T004757Z_confirmatory \
      --later-file data/raw/20261215T004816Z/uk_small_boats/11_December_2026_Small_boats_-_time_series.ods \
      --out results/confirmatory_20261215/sensitivity_uk_oct2026
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mews import evaluate, hypotheses  # noqa: E402  (registered code, used unchanged)

ROUTE, MONTH = "UK_CHANNEL", "2026-10-01"


def daily_month_total(ods: Path, month: str) -> tuple[float, str, int]:
    """Sum of 'Migrants arrived' for one month in a Home Office small-boats time series, the last date in the
    file and the number of days of that month that the file covers."""
    raw = pd.read_excel(ods, sheet_name="SB_01", header=None)
    hdr = next(i for i in range(40) if any(isinstance(v, str) and v.strip().lower() == "date" for v in raw.iloc[i]))
    df = raw.iloc[hdr + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[hdr]]
    d = pd.to_datetime(df["Date"], errors="coerce")
    v = pd.to_numeric(df["Migrants arrived"], errors="coerce")
    m = d.dt.to_period("M") == pd.Period(month[:7], "M")
    return float(v[m].sum()), str(d.max().date()), int(m.sum())


def tests_table(h: dict) -> pd.DataFrame:
    rows = []
    for k, t in h["tests"].items():
        rows.append({"test": k, "p": t.get("p"), "p_holm": t.get("p_holm"), "reject": t.get("reject"),
                     "rel_change": t.get("rel_change"), "mean_diff": t.get("mean_diff")})
    return pd.DataFrame(rows).set_index("test")


def same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def run(run_dir: Path, later_file: Path, out: Path) -> dict:
    T = run_dir / "tables"
    cfg = json.loads((run_dir / "config_effective.json").read_text())
    reg = json.loads((T / "hypothesis_tests.json").read_text())
    fc = pd.read_csv(T / "forecasts_backtest.csv.gz")
    panel = pd.read_csv(T / "panel.csv", parse_dates=["month"])
    scales = json.loads((T / "mase_scales.json").read_text())
    rs = T / "ranking_scores.csv"
    rank = {"scores": pd.read_csv(rs, parse_dates=["origin"]) if rs.exists() else pd.DataFrame(),
            "step": cfg["llm"]["every_n_decision_months_confirmatory"]}

    # 1. reproduce the registered tests from the stored forecasts
    sc0 = evaluate.score(fc, cfg, scales)
    h0 = hypotheses.run_tests(sc0, panel, cfg, rank=rank)
    t_reg, t0 = tests_table(reg), tests_table(h0)
    diffs = [(k, c) for k in t_reg.index for c in t_reg.columns if not same(t_reg.loc[k, c], t0.loc[k, c])]
    if diffs:
        raise SystemExit(f"re-scoring does not reproduce the registered tests: {diffs[:5]}")

    # 2. the complete October value from the later Home Office file
    full, last_day, days = daily_month_total(later_file, MONTH)
    if days != 31:
        raise SystemExit(f"the later file does not cover all of October 2026 ({days} days)")
    sel = (fc["corridor"] == ROUTE) & (fc["target_month"].str.startswith(MONTH[:7]))
    registered_value = float(fc.loc[sel, "y"].iloc[0])
    fc1 = fc.copy()
    fc1.loc[sel, "y"] = full
    p1 = panel.copy()
    p1.loc[(p1["corridor"] == ROUTE) & (p1["month"] == pd.Timestamp(MONTH)), "crossings"] = full
    sc1 = evaluate.score(fc1, cfg, scales)
    h1 = hypotheses.run_tests(sc1, p1, cfg, rank=rank)
    t1 = tests_table(h1)

    # h=3 route skill, as in the README route table (ensemble against seasonal naive)
    def skill(sc):
        s = sc[(sc["corridor"] == ROUTE) & (sc["h"] == 3)].groupby("model")["wis"].mean()
        return float(1 - s["ensemble"] / s["seasonal_naive"])

    res = {
        "issue": 29,
        "run": run_dir.name,
        "route": ROUTE, "month": MONTH[:7],
        "registered_value": registered_value, "complete_value": full,
        "later_file": later_file.name,
        "later_file_sha256": hashlib.sha256(later_file.read_bytes()).hexdigest(),
        "later_file_last_day": last_day,
        "forecasts_rescored": int(sel.sum()),
        "reproduces_registered_tests": True,
        "verdicts_registered": {k: v["supported"] for k, v in reg["verdicts"].items()},
        "verdicts_complete_month": {k: v["supported"] for k, v in h1["verdicts"].items()},
        "uk_h3_skill_registered": skill(sc0), "uk_h3_skill_complete_month": skill(sc1),
        "tests": {k: {"registered": {c: (None if pd.isna(t_reg.loc[k, c]) else t_reg.loc[k, c]) for c in t_reg.columns},
                      "complete_month": {c: (None if pd.isna(t1.loc[k, c]) else t1.loc[k, c]) for c in t1.columns}}
                  for k in t_reg.index},
    }
    res["verdicts_same"] = res["verdicts_registered"] == res["verdicts_complete_month"]
    res["rejections_same"] = all(bool(t_reg.loc[k, "reject"]) == bool(t1.loc[k, "reject"]) for k in t_reg.index)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")

    def f(x, d=4):
        return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else (f"{x:.2e}" if abs(x) < 1e-3 else f"{x:.{d}f}")
    lines = [
        "# Sensitivity check: UK October 2026 with all 31 days (issue 29)",
        "",
        f"Registered run `{run_dir.name}`. The frozen UK file ends on 30 October 2026, so the registered data had "
        f"October 2026 with 30 of 31 days ({registered_value:,.0f} people). The later Home Office file "
        f"`{later_file.name}` (SHA-256 `{res['later_file_sha256'][:16]}...`, last day {last_day}) gives the whole "
        f"month: {full:,.0f}. Only the scores of the {res['forecasts_rescored']} UK forecasts for October 2026 change; "
        "no forecast does. This check is secondary: the registered results stay as registered.",
        "",
        f"- Re-scoring with the registered code reproduces all 12 registered tests exactly: yes.",
        f"- Verdicts the same with the complete month: **{'yes' if res['verdicts_same'] else 'NO'}**; "
        f"every test's accept/reject the same: **{'yes' if res['rejections_same'] else 'NO'}**.",
        f"- UK 3-month skill against the simple benchmark: {res['uk_h3_skill_registered']:.1%} registered, "
        f"{res['uk_h3_skill_complete_month']:.1%} with the complete month.",
        "",
        "| Test | p (Holm) registered | p (Holm) complete month | Change in loss (registered) | (complete month) | Significant (reg. / complete) |",
        "|---|---|---|---|---|---|",
    ]
    for k in t_reg.index:
        a, b = res["tests"][k]["registered"], res["tests"][k]["complete_month"]
        lines.append(f"| {k} | {f(a['p_holm'])} | {f(b['p_holm'])} | {f(a['rel_change'], 3)} | {f(b['rel_change'], 3)} | "
                     f"{'yes' if a['reject'] else 'no'} / {'yes' if b['reject'] else 'no'} |")
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--later-file", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="path without extension; .json and .md are written")
    a = ap.parse_args()
    r = run(a.run, a.later_file, a.out)
    print(json.dumps({k: r[k] for k in ("registered_value", "complete_value", "verdicts_same", "rejections_same",
                                         "uk_h3_skill_registered", "uk_h3_skill_complete_month")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
