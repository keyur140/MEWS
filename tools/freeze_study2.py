# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Write the study-2 code fingerprint into the plan and the per-file hash list (used once, before registration).

    python tools/freeze_study2.py

Outside both code fingerprints. After registration the fingerprint must not change (a test checks it)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "global"), str(ROOT / "src")]
import live_global as lg  # noqa: E402

fp, files = lg.fingerprint()
(ROOT / "global" / "prereg" / "FINGERPRINT_study2.txt").write_text(
    "# MEWS study 2: code fingerprint (SHA-256 of the lines below, as made by `python global/live_global.py fingerprint`)\n# "
    + fp + "\n" + "".join(f"{h}  {n}\n" for n, h in sorted(files.items())), encoding="utf-8")
plan = ROOT / "global" / "prereg" / "preregistration_study2.md"
s, n = re.subn(r"(Study-2 code fingerprint:\*\* `)[0-9a-f]{64}(`)", r"\g<1>" + fp + r"\g<2>", plan.read_text(encoding="utf-8"))
assert n == 1, "fingerprint line not found in the plan"
plan.write_text(s, encoding="utf-8")
print(fp, len(files), "files")
