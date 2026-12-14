# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Compare the fingerprinted code of two MEWS folders, ignoring the comment header at the top of each file.

Usage: python tools/compare_code_ignoring_headers.py OLD_FOLDER NEW_FOLDER
Prints every file whose code differs once the leading '#' comment block is removed. Used to show that
0.2.3 changes only headers, licence strings and the version number compared with 0.2.2."""
import difflib
import sys
from pathlib import Path

PATTERNS = ["src/**/*.py", "app/**/*.py", "config/*.yaml", "requirements*.txt", "pyproject.toml"]


def body(p: Path) -> list[str]:
    lines = p.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines) and lines[i].startswith("#"):
        i += 1
    return lines[i:]


def files(root: Path) -> set[str]:
    out = set()
    for pat in PATTERNS:
        out |= {str(p.relative_to(root)) for p in root.glob(pat) if p.name != "prereg_lock.yaml"}
    return out


def main(a: Path, b: Path) -> int:
    fa, fb = files(a), files(b)
    for name in sorted(fa ^ fb):
        print(f"only in one folder: {name}")
    n = 0
    for name in sorted(fa & fb):
        d = list(difflib.unified_diff(body(a / name), body(b / name), name, name, lineterm="", n=0))
        if d:
            n += 1
            print("\n".join(d))
    print(f"\n{len(fa & fb)} files compared; {n} differ after removing comment headers.")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
