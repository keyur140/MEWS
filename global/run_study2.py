# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Study-2 development back-test (exploratory). Targets from the study-1 lock month onward stay hidden.

  python global/run_study2.py backtest SNAPSHOT OUT_DIR [--horizons 3]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import run_global_exploratory as rge  # noqa: E402
from mews import evaluate  # noqa: E402
from mews.features import apply_holdout, corridor_panel  # noqa: E402
from mews.integrity import verify_sha256sums  # noqa: E402
from mews.pipeline import ROOT, load_processed  # noqa: E402
from mews_global import study2  # noqa: E402


def main(argv):
    if len(argv) < 3 or argv[0] != "backtest":
        print(__doc__)
        return 2
    snap, out = Path(argv[1]).resolve(), Path(argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cfg, st = rge.load_config_global(), study2.settings()
    if "--horizons" in argv:
        st["horizons"] = [int(x) for x in argv[argv.index("--horizons") + 1].split(",")]
    ok, problems = verify_sha256sums(snap)
    assert ok, problems[:3]
    proc = ROOT / "data" / "processed" / snap.name
    rge.harmonise_global(snap, cfg, proc)
    panel, cutoff = apply_holdout(corridor_panel(load_processed(proc), cfg), cfg["holdout"]["start"])
    dev_from = pd.Timestamp(cfg["evaluation"]["dev_first_target"] + "-01")
    fc = study2.backtest(panel, cfg, st, dev_from, cutoff - pd.DateOffset(months=1), cfg["project"]["seed"])
    tag = "h" + "-".join(map(str, st["horizons"]))
    fc.to_csv(out / f"forecasts_{tag}.csv.gz", index=False)
    sc = evaluate.score(fc, cfg, evaluate.corridor_scales(panel, dev_from))
    sc.to_csv(out / f"scores_{tag}.csv.gz", index=False)
    summ = evaluate.summary_table(sc)
    summ.to_csv(out / f"summary_{tag}.csv", index=False)
    (out / f"meta_{tag}.json").write_text(json.dumps({"snapshot": snap.name, "hidden_from": str(cutoff.date()),
                                                    "settings": st, "routes": sorted(panel["corridor"].unique())}, indent=1))
    print(summ.pivot_table(index=["h", "corridor"], columns="model", values="skill_vs_naive").round(3).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
