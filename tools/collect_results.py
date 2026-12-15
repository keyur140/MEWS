# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Copy the small, public files of a finished run into results/<name>/ for the repository.

    python tools/collect_results.py runs/<run> results/<name> [--max-mb 2]

Copies the run's seal (RUN_FINGERPRINT.txt, SHA256SUMS, manifest.json), configuration, verification, every table
up to --max-mb (larger ones stay in the full run zip, which is deposited on OSF), the figures and the run's own
report PDFs. The copies are byte-identical, so each can be checked against the run's SHA256SUMS. Outside the code
fingerprint.

Tables that are mostly copies of source data (the modelling panel and the context tables) are left out: they keep
their publishers' terms (docs/DATA_SNAPSHOT_LICENCES.md), so they stay in the full run zip and are not put under
this repository's licences.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import shutil
from pathlib import Path

TOP = ["RUN_FINGERPRINT.txt", "SHA256SUMS", "manifest.json", "config_effective.json", "verification.json"]
SOURCE_DATA = ["tables/panel.csv", "tables/od_pair_panel.csv", "tables/context_*.csv"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def collect(run: Path, out: Path, max_mb: float = 2.0, exclude: list[str] = SOURCE_DATA) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    copied, skipped, source = [], [], []
    for n in TOP:
        if (run / n).exists():
            shutil.copy2(run / n, out / n)
            copied.append(n)
    for sub in ("tables", "figures", "reports"):
        if not (run / sub).exists():
            continue
        for p in sorted((run / sub).rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(run)
            if sub == "reports" and p.suffix.lower() != ".pdf":
                continue
            if any(fnmatch.fnmatch(rel.as_posix(), pat) for pat in exclude):
                source.append(rel.as_posix())
                continue
            if p.stat().st_size > max_mb * 1024 * 1024:
                skipped.append(f"{rel.as_posix()} ({p.stat().st_size / 1024 / 1024:.1f} MB)")
                continue
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out / rel)
            copied.append(rel.as_posix())
    (out / "COPIED_FROM_RUN.txt").write_text(
        f"Copied byte for byte from run {run.name}. Each file below can be checked against the run's SHA256SUMS.\n"
        + "".join(f"{sha(out / c)}  {c}\n" for c in copied)
        + ("\nLeft out of the repository because of size (they are in the full run zip on OSF):\n" + "".join(f"- {s}\n" for s in skipped)
           if skipped else "")
        + ("\nLeft out because they are mostly source data under their publishers' terms (docs/DATA_SNAPSHOT_LICENCES.md);"
           " they are in the full run zip on OSF:\n" + "".join(f"- {s}\n" for s in source) if source else ""), encoding="utf-8")
    return copied


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--max-mb", type=float, default=2.0)
    a = ap.parse_args()
    c = collect(a.run, a.out, a.max_mb)
    print(f"{len(c)} files copied to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
