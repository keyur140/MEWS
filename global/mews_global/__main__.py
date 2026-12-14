# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""python -m mews_global validate | probe [OUT.json [id,id]] | check-shocks | routes"""
import sys
from pathlib import Path

from . import registry


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "validate"
    if cmd == "validate":
        errs = registry.validate()
        print("\n".join(errs) if errs else "registers OK: routes, sources and shocks pass every check")
        return 1 if errs else 0
    if cmd == "probe":
        from .probe import probe
        only = set(argv[2].split(",")) if len(argv) > 2 else None
        d = probe(Path(argv[1]) if len(argv) > 1 else Path("source_status.json"), only=only)
        print(f"{d['ok']} sources answered; failed: {', '.join(d['failed']) or 'none'}")
        return 0
    if cmd == "check-shocks":
        todo = [s for s in registry.load("policy_shocks")["shocks"] if not s.get("checked")]
        for s in todo:
            print(f"{s['id']:<22} {s['start']}  {s['what']}  [check: {s['source']}]")
        print(f"{len(todo)} shock dates still to check against their source")
        return 0
    if cmd == "routes":
        for r, v in registry.load("routes")["routes"].items():
            print(f"{r:<28} tier {v['tier']}  from {v.get('series_start') or '-':<8} {v['label']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
