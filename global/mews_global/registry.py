# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Load and check the global route, source and shock registers (global/config/*.yaml)."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

CONF = Path(__file__).resolve().parents[1] / "config"
TIERS = {"A", "B", "C"}
EFFECTS = {"close", "open", "push"}
MONTH = re.compile(r"^(19|20)\d\d-(0[1-9]|1[0-2])$")


def load(name: str, conf: Path = CONF) -> dict:
    return yaml.safe_load((conf / f"{name}.yaml").read_text(encoding="utf-8"))


def point_in_polygon(lon: float, lat: float, poly: list[list[float]]) -> bool:
    """Ray casting; poly is a closed list of [lon, lat]."""
    inside = False
    for (x1, y1), (x2, y2) in zip(poly[:-1], poly[1:]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def routes_for_point(lon: float, lat: float, routes: dict) -> list[str]:
    return [r for r, v in routes.items() if point_in_polygon(lon, lat, v["area"])]


def neighbour_graph(routes: dict) -> dict[str, set[str]]:
    """Symmetric neighbour sets: if A lists B, B also counts A."""
    g = {r: set(v.get("neighbours") or {}) for r, v in routes.items()}
    for r, nb in list(g.items()):
        for n in nb:
            g.setdefault(n, set()).add(r)
    return g


def validate(conf: Path = CONF) -> list[str]:
    """Every problem found in the three registers; an empty list means all is well."""
    errs: list[str] = []
    routes = load("routes", conf)["routes"]
    src = load("sources", conf)
    known = set(src["sources"])
    for r, v in routes.items():
        if v.get("tier") not in TIERS:
            errs.append(f"{r}: tier must be A, B or C")
        a = v.get("area") or []
        if len(a) < 4 or a[0] != a[-1]:
            errs.append(f"{r}: area must be a closed polygon (first point = last point, at least 3 corners)")
        for lon, lat in a:
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                errs.append(f"{r}: area point {lon},{lat} is not a valid [lon, lat]")
        for n in v.get("neighbours") or {}:
            if n not in routes:
                errs.append(f"{r}: neighbour {n} is not a route")
        for strand, chain in (v.get("sources") or {}).items():
            for s in chain:
                if s not in known:
                    errs.append(f"{r}: {strand} source {s} is not in sources.yaml")
        if v.get("tier") in ("A", "B") and not (v.get("sources") or {}).get("crossings"):
            errs.append(f"{r}: tier {v.get('tier')} needs at least one crossings source")
        if v.get("tier") in ("A", "B") and not MONTH.match(str(v.get("series_start"))):
            errs.append(f"{r}: tier {v.get('tier')} needs series_start as YYYY-MM")
    for strand, v in src["strands"].items():
        chain = v.get("chain")
        if chain is None:
            continue
        for s in chain:
            if s not in known:
                errs.append(f"strand {strand}: source {s} is not defined")
        if not chain or src["sources"][chain[-1]].get("access") != "manual":
            errs.append(f"strand {strand}: the last link must be a manual file (no single point of failure)")
        if len(chain) < 2:
            errs.append(f"strand {strand}: needs at least one backup")
    for s, v in src["sources"].items():
        if v.get("access") not in ("open", "free_key", "manual"):
            errs.append(f"source {s}: access must be open, free_key or manual")
        if v.get("access") == "free_key" and not v.get("key_env"):
            errs.append(f"source {s}: free_key sources must name key_env (keys never go in files)")
    for sh in load("policy_shocks", conf)["shocks"]:
        if not MONTH.match(str(sh.get("start"))):
            errs.append(f"shock {sh.get('id')}: start must be YYYY-MM")
        if sh.get("end") and not MONTH.match(str(sh["end"])):
            errs.append(f"shock {sh.get('id')}: end must be YYYY-MM")
        if sh.get("effect") not in EFFECTS:
            errs.append(f"shock {sh.get('id')}: effect must be close, open or push")
        if not sh.get("source"):
            errs.append(f"shock {sh.get('id')}: needs a source")
        for r in sh.get("routes", []):
            if r != "ALL" and r not in routes:
                errs.append(f"shock {sh.get('id')}: route {r} is not a route")
    return errs
