# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Write the paper's results tables from a finished run:  python tools/paper_results.py runs/<run_id>"""
import json
import sys
from pathlib import Path

import pandas as pd


def main(run_dir: str) -> None:
    run = Path(run_dir)
    man = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    ht = json.loads((run / "tables" / "hypothesis_tests.json").read_text(encoding="utf-8"))
    summ = pd.read_csv(run / "tables" / "scores_summary.csv")
    lines = [f"# Results from run {man['run_id']} ({man['stage']})", "",
             f"Data snapshot SHA-256: `{man.get('data_snapshot_sha256')}`  ", f"Code SHA-256: `{man['code_sha256']}`", ""]
    if man.get("synthetic_data"):
        lines += ["**SYNTHETIC TEST DATA: not results.**", ""]
    lines += ["## Hypotheses", "", "| Test | n | Effect | p | p (Holm) | Significant |", "| --- | --- | --- | --- | --- | --- |"]
    for k, v in ht["tests"].items():
        eff = v.get("rel_change", v.get("elasticity"))
        lines.append(f"| {k} | {v.get('n', '')} | {eff if eff is None else round(eff, 3)} | {v.get('p')} | {v.get('p_holm')} | {v.get('reject')} |")
    lines += [""] + [f"- **{h}**: {'supported' if r['supported'] else 'not supported'}" for h, r in ht["verdicts"].items()]
    lines += ["", "## Skill vs seasonal naive (primary model)", ""]
    s = summ[summ["model"] == "ensemble"].pivot_table(index="corridor", columns="h", values="skill_vs_naive").round(3)
    try:
        lines.append(s.to_markdown())
    except ImportError:  # optional dependency 'tabulate'
        lines += ["```", s.to_string(), "```"]
    def md(df):
        try:
            return [df.to_markdown()]
        except ImportError:  # optional dependency 'tabulate'
            return ["```", df.to_string(), "```"]

    for k, v in ht["tests"].items():
        if k.startswith("H5") and v.get("ndcg_gain") is not None:
            ci = v.get("ci95_ndcg_gain") or [None, None]
            lines.append(f"- {k}: NDCG@25 {v.get('mean_ndcg_model'):.3f} (AI) vs {v.get('mean_ndcg_benchmark'):.3f} (B), "
                         f"gain {v['ndcg_gain']:.3f} (95% CI {ci[0]:.3f} to {ci[1]:.3f}), "
                         f"{v.get('fallback_months', 0)} fallback months")
    fh = run / "tables" / "forecastable_horizon.csv"
    if fh.exists():
        f = pd.read_csv(fh)
        if not f.empty:
            lines += ["", "## Forecastable horizon (months; skill 95% lower bound above 0)", ""]
            lines += md(f.groupby("corridor")["forecastable_horizon"].first().to_frame())
    lad = run / "tables" / "ranking_ladder.csv"
    if lad.exists():
        t = pd.read_csv(lad)
        if not t.empty:
            lines += ["", "## Early-warning ranking ladder", ""]
            lines += md(t[[c for c in ("rung", "model", "decision_months", "ndcg", "ap", "p_at_k", "fallbacks") if c in t]]
                        .round(3).set_index("rung"))
    ver = run / "verification.json"
    if ver.exists():
        v = json.loads(ver.read_text(encoding="utf-8"))
        lines += ["", "## Verification", "", f"{v['n_run']} checks run, {v['n_failed']} failed, {v['n_skipped']} skipped."]
        lines += [f"- {c['id']} {'skipped' if c['passed'] is None else 'pass' if c['passed'] else 'FAIL'}: {c['what']}"
                  for c in v["checks"]]
    lines += ["", "## Audit counts", ""] + [f"- {k}: {n}" for k, n in sorted(man.get("audit_counts", {}).items())]
    out = Path(__file__).resolve().parents[1] / "paper" / f"results_{man['run_id']}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
