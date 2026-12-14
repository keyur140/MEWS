# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Apply the safety guard to a finished run's backtest and write the results to a NEW folder
(the run folder itself is never changed).   python global/apply_guard.py RUN_DIR OUT_DIR"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mews_global import guard  # noqa: E402


def main(argv):
    run, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    src = run / "tables" / "forecasts_backtest.csv.gz"
    q = json.loads((run / "config_effective.json").read_text())["evaluation"]["quantiles"]
    fc = pd.read_csv(src, parse_dates=["origin", "target_month"])
    g = guard.apply_guard(fc, q)
    s = guard.summarise(fc, g, q)
    g.to_csv(out / "forecasts_guarded.csv.gz", index=False)
    s.to_csv(out / "guard_summary.csv", index=False, float_format="%.4f")
    (out / "guard_meta.json").write_text(json.dumps({
        "run": run.name, "input_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
        "settings": {"gate": False, "widen": True, "min_history": guard.MIN_HISTORY, "target_coverage": guard.TARGET_COVERAGE,
                     "max_widen": guard.MAX_WIDEN, "primary": guard.PRIMARY, "benchmark": guard.BENCHMARK},
        "note": "exploratory; rules use only forecasts already resolved at each forecast date"}, indent=1))
    print(s.to_string(index=False, float_format=lambda x: f"{x:.2f}"))


if __name__ == "__main__":
    main(sys.argv[1:])
