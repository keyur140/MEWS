# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK;
#               KP26 Research Lab, London, UK
# Note: Conducted independently; not an official Brunel University London project.
# Licence: AGPL-3.0-only (commercial licence available, see COMMERCIAL.md)
"""Write ISSUES.md from docs/issues_log.yaml.  Usage: python tools/issues_md.py"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    issues = yaml.safe_load((ROOT / "docs" / "issues_log.yaml").read_text())["issues"]
    n = {s: sum(str(i["status"]).startswith(s) for i in issues) for s in ("fixed", "open", "disclosed")}
    lines = ["# MEWS issues log", "",
             "**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  ",
             "*Conducted independently; not an official Brunel University London project.*", "",
             "Every problem found while building or running MEWS, in easy words, with what was done. The source is",
             "`docs/issues_log.yaml`; the exploratory report shows the same table.", "",
             f"Totals: {len(issues)} issues, {n['fixed']} fixed, {n['open']} open, {n['disclosed']} disclosed.", "",
             "| # | Date | Problem | How it was found | What was done | Status |", "|---|---|---|---|---|---|"]
    lines += ["| {id} | {date} | {problem} | {found} | {action} | {status} |".format(**i) for i in issues]
    lines += ["", "To add a problem: add an entry to `docs/issues_log.yaml` and run `python tools/issues_md.py`."]
    (ROOT / "ISSUES.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
