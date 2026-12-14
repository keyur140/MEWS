# MEWS global extension (study 2; not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Downloads for the routes added in study 2. Files are saved unchanged; parsing is in parsers.py.

Mexico: Unidad de Política Migratoria (UPM), Boletín Estadístico, table 3.1.1 (one Excel file per year).
Panama: Servicio Nacional de Migración (SNM), "Irregulares en tránsito por Darién" (one PDF per year).
Each function returns a log (file, url, status) and never raises for one missing file.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import requests

UPM_PAGE = "https://portales.segob.gob.mx/es/PoliticaMigratoria/CuadrosBOLETIN?Anual={year}&Secc=3"
UPM_HOST = "https://portales.segob.gob.mx"
SNM_PAGE = "https://www.migracion.gob.pa/inicio/estadisticas"
UA = {"User-Agent": "MEWS-research/0.3 (open science; aggregate statistics only)"}


def _get(url: str, ok=lambda r: True, tries: int = 8, wait: float = 4.0) -> requests.Response | None:
    """GET with retries. `ok` checks the answer is the real thing (some sites return an error page with 200)."""
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=90)
            if r.status_code == 200 and r.content and ok(r):
                return r
        except requests.RequestException:
            pass
        time.sleep(min(wait * (i + 1), 30))
    return None


def _is_excel(r) -> bool:
    return r.content[:8].startswith((b"\xd0\xcf\x11\xe0", b"PK"))


UPM_LINK = re.compile(r"href='([^']*[Cc]uadro_?3\.1\.1_?\.xlsx?)'")


def fetch_mexico_upm(first_year: int, last_year: int, out: Path) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    log = []
    for y in range(first_year, last_year + 1):
        page = _get(UPM_PAGE.format(year=y), ok=lambda r: bool(UPM_LINK.search(r.text)))
        m = UPM_LINK.search(page.text) if page is not None else None
        if not m:
            log.append({"file": None, "year": y, "url": UPM_PAGE.format(year=y), "status": "table 3.1.1 link not found"})
            continue
        url = UPM_HOST + m.group(1)
        f = _get(url, ok=_is_excel)
        name = f"upm_{y}_{Path(m.group(1)).name}"
        if f is None:
            log.append({"file": name, "year": y, "url": url, "status": "download failed or not an Excel file"})
            continue
        (out / name).write_bytes(f.content)
        log.append({"file": name, "year": y, "url": url, "status": "ok"})
    return log


def fetch_panama_darien(out: Path) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    page = _get(SNM_PAGE, ok=lambda r: "IRREGULARES" in r.text)
    if page is None:
        return [{"file": None, "url": SNM_PAGE, "status": "statistics page not reachable"}]
    urls = sorted(set(re.findall(r'href="(https://www\.migracion\.gob\.pa/wp-content/uploads/[^"]*IRREGULARES[^"]*\.pdf)"', page.text)))
    log = []
    for url in urls:
        f = _get(url, ok=lambda r: r.content.startswith(b"%PDF"))
        name = Path(url).name
        if f is None:
            log.append({"file": name, "url": url, "status": "download failed or not a PDF"})
            continue
        (out / name).write_bytes(f.content)
        log.append({"file": name, "url": url, "status": "ok"})
    return log or [{"file": None, "url": SNM_PAGE, "status": "no Darién file links found"}]
