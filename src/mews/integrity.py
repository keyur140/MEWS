# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""SHA-256 hashing for data snapshots, code and outputs."""
from __future__ import annotations

import hashlib
from pathlib import Path

from .config import ROOT

CHUNK = 1 << 20
CODE_GLOBS = ("src/**/*.py", "app/**/*.py", "config/*.yaml", "requirements*.txt", "pyproject.toml")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_tree(directory: Path, pattern: str = "**/*") -> dict[str, str]:
    """Hash every file under `directory`; keys are POSIX paths relative to it, sorted."""
    out = {}
    for p in sorted(directory.glob(pattern)):
        if p.is_file() and p.name not in ("SHA256SUMS", "RUN_FINGERPRINT.txt"):
            out[p.relative_to(directory).as_posix()] = sha256_file(p)
    return out


def write_sha256sums(directory: Path) -> str:
    """Write a SHA256SUMS file (same format as `sha256sum`) and return the hash of that file.

    The hash of SHA256SUMS is the single fingerprint of the whole snapshot.
    """
    hashes = hash_tree(directory)
    text = "".join(f"{h}  {name}\n" for name, h in hashes.items())
    (directory / "SHA256SUMS").write_text(text, encoding="utf-8")
    return sha256_bytes(text.encode("utf-8"))


def verify_sha256sums(directory: Path) -> tuple[bool, list[str]]:
    """Check every file against SHA256SUMS. Returns (ok, list of problems)."""
    sums = directory / "SHA256SUMS"
    if not sums.exists():
        return False, ["SHA256SUMS missing"]
    problems = []
    listed = set()
    for line in sums.read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        listed.add(name)
        p = directory / name
        if not p.exists():
            problems.append(f"missing: {name}")
        elif sha256_file(p) != expected:
            problems.append(f"changed: {name}")
    for name in hash_tree(directory):
        if name not in listed:
            problems.append(f"not listed: {name}")
    return not problems, problems


def snapshot_fingerprint(directory: Path) -> str:
    return sha256_bytes((directory / "SHA256SUMS").read_bytes())


def code_fingerprint() -> tuple[str, dict[str, str]]:
    """Hash all code and config files. Returns (fingerprint, per-file hashes)."""
    files: dict[str, str] = {}
    for g in CODE_GLOBS:
        for p in sorted(ROOT.glob(g)):
            if p.is_file() and "__pycache__" not in p.parts and p.name != "prereg_lock.yaml":
                files[p.relative_to(ROOT).as_posix()] = sha256_file(p)
    text = "".join(f"{h}  {n}\n" for n, h in sorted(files.items()))
    return sha256_bytes(text.encode("utf-8")), files
