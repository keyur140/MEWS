# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Stamp the approved author block (AUTHORS.yaml) wherever the placeholder appears.

Run once:  python tools/apply_authorship.py
"""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "AUTHOR" + "_BLOCK_PENDING"  # split so this file is stamped like the others
A = yaml.safe_load((ROOT / "AUTHORS.yaml").read_text(encoding="utf-8"))
AFF = "; ".join(f"({i}) {x}" for i, x in enumerate(A["affiliations"], 1))
SHORT = f"{A['name']} (ORCID {A['orcid']})"


def block(prefix: str) -> str:
    lines = [f"{A['name']}", f"ORCID: {A['orcid']}", f"Affiliations: {AFF}", A["note"]]
    return ("\n" + prefix).join(lines)


def stamp(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if TOKEN not in text:
        return False
    out = []
    for line in text.splitlines(keepends=True):
        if TOKEN in line:
            m = re.match(r"^(\s*(#|REM)\s*)Author:\s*" + TOKEN + r"\s*$", line.rstrip("\n"))
            if m:  # code comment header line
                prefix = m.group(1)
                line = f"{prefix}Author: {block(prefix)}\n"
            elif line.strip() in (f"**Author:** {TOKEN}", f"Author: {TOKEN}"):  # markdown
                lead = "**Author:** " if line.strip().startswith("**") else "Author: "
                line = (f"{lead}{A['name']} · ORCID [{A['orcid'].rsplit('/', 1)[-1]}]({A['orcid']})  \n"
                        f"{A['affiliations'][0]}; {A['affiliations'][1]}  \n*{A['note']}*\n")
            elif line.startswith("author:"):  # YAML front matter
                line = f'author: "{A["name"]} (ORCID {A["orcid"]}); {AFF}. {A["note"]}"\n'
            else:
                line = line.replace(TOKEN, SHORT)
        out.append(line)
    path.write_text("".join(out), encoding="utf-8")
    return True


if __name__ == "__main__":
    n = 0
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and p.suffix in {".py", ".md", ".sh", ".bat", ".yaml", ".yml", ".toml", ".txt", ""} \
                and p.relative_to(ROOT).parts[0] not in {".venv", "runs", "data", ".git"} \
                and "__pycache__" not in p.parts:
            try:
                n += stamp(p)
            except UnicodeDecodeError:
                continue
    print(f"stamped {n} files")
