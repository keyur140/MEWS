# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Write or check MANIFEST.sha256: the SHA-256 of every file in the repository, plus the code fingerprint.

Usage:  python tools/make_manifest.py           # write MANIFEST.sha256 (run before every release)
        python tools/make_manifest.py --check   # check this copy; exit code 1 if anything differs"""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "MANIFEST.sha256"
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "data", "runs", "live", "site"}  # live and site change every month


def files() -> list[Path]:
    out = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_file() and p != OUT and not (set(rel.parts[:-1]) & SKIP_DIRS) and ".egg-info" not in str(rel):
            out.append(p)
    return out


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code_fingerprint() -> str:
    r = subprocess.run([sys.executable, "-m", "mews", "hash-code"], cwd=ROOT, capture_output=True, text=True,
                       env={"PYTHONPATH": str(ROOT / "src"), "PATH": ""})
    for line in r.stdout.splitlines():
        if "SHA-256" in line:
            return line.split(":", 1)[1].split()[0]
    return "unavailable"


def main() -> int:
    lines = [f"{sha(p)}  {p.relative_to(ROOT).as_posix()}" for p in files()]
    if "--check" in sys.argv:
        want = {l[66:]: l[:64] for l in OUT.read_text().splitlines() if l and not l.startswith("#")}
        have = {l[66:]: l[:64] for l in lines}
        bad = sorted(k for k in want if have.get(k) != want[k]) + sorted(f"(extra) {k}" for k in have.keys() - want.keys())
        print("\n".join(bad) if bad else f"all {len(want)} files match MANIFEST.sha256")
        return 1 if bad else 0
    OUT.write_text(f"# code_fingerprint {code_fingerprint()}\n" + "\n".join(lines) + "\n")
    print(f"wrote {OUT.name}: {len(lines)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
