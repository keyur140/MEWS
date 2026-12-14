# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Download raw open data into a dated snapshot folder.

Every source follows the same rule: try the live public source; if that fails, copy files the
user placed in data/manual/<source>/ ; record exactly what happened in fetch_log.json.
Only aggregate statistics are downloaded. No source contains records about individual people
except IOM Missing Migrants, which is aggregated to route-month totals on load and never shown
at incident level.
"""
from __future__ import annotations

import datetime as dt
import json
import time
import shutil
import traceback
from pathlib import Path
from typing import Callable

from ..config import ROOT
from .http import FetchError, download, find_links, get

ISO3_TO_ISO2 = {
    "AFG": "AF", "PAK": "PK", "IND": "IN", "BGD": "BD", "SYR": "SY", "IRQ": "IQ", "IRN": "IR",
    "ERI": "ER", "SDN": "SD", "TUR": "TR", "VEN": "VE", "COL": "CO", "NGA": "NG", "EGY": "EG",
    "TUN": "TN", "MAR": "MA", "DZA": "DZ", "MLI": "ML", "GIN": "GN", "SEN": "SN", "CIV": "CI",
    "SOM": "SO", "PSE": "PS", "VNM": "VN", "ALB": "AL", "MEX": "MX", "GTM": "GT", "HND": "HN",
    "SLV": "SV", "CUB": "CU", "NIC": "NI", "ECU": "EC", "HTI": "HT",
}
WB_INDICATORS = {
    "gdp_pc_growth": ("NY.GDP.PCAP.KD.ZG", 2),
    "unemployment": ("SL.UEM.TOTL.ZS", 2),
    "inflation": ("FP.CPI.TOTL.ZG", 2),
    "population": ("SP.POP.TOTL", 2),
    "political_stability": ("PV.EST", 3),
    "rule_of_law": ("RL.EST", 3),
}
SPREADSHEET = r"\.(xlsx|xls|ods|csv)(\?|$)"


def _all_origins(cfg) -> list[str]:
    s = set(cfg["origin_destination"]["origins"])
    for c in cfg["corridors"].values():
        s.update(c["origins"])
    return sorted(s)


def fetch_uk_small_boats(cfg, out: Path) -> list[str]:
    """Home Office small-boat time series and the irregular-migration detailed dataset (gov.uk content API)."""
    saved = []
    pages = [
        cfg["sources"]["govuk_irregular_dataset"],
        "https://www.gov.uk/api/content/government/publications/migrants-detected-crossing-the-english-channel-in-small-boats",
    ]
    for page in pages:
        meta = get(page).json()
        (out / f"govuk_{len(saved)}_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        atts = meta.get("details", {}).get("attachments", [])
        for a in atts:
            url = a.get("url", "")
            if url and any(url.lower().endswith(e) for e in (".ods", ".xlsx", ".csv")):
                name = url.rsplit("/", 1)[-1]
                download(url, out / name)
                saved.append(name)
    if not saved:
        raise FetchError("no spreadsheet attachments found on gov.uk pages")
    return saved


def fetch_frontex(cfg, out: Path) -> list[str]:
    links = find_links(cfg["sources"]["frontex_page"], r"(monthly|detections).*" + SPREADSHEET)
    if not links:
        raise FetchError("no Frontex monthly detections spreadsheet found on page")
    name = links[0].rsplit("/", 1)[-1].split("?")[0]
    download(links[0], out / name)
    return [name]


def fetch_cbp(cfg, out: Path) -> list[str]:
    links = find_links(cfg["sources"]["cbp_page"], r"encounter.*\.csv(\?|$)")
    if not links:
        raise FetchError("no CBP encounters CSV found on page")
    saved = []
    for url in links:
        name = url.rsplit("/", 1)[-1].split("?")[0]
        download(url, out / name)
        saved.append(name)
    # v0.2.1: the encounters files start in FY2019 (October 2018), so the older official
    # U.S. Border Patrol monthly series (FY2000-FY2019, PDF) is added for the development years.
    hist = cfg["sources"].get("cbp_usbp_history_pdf")
    if hist:
        download(hist, out / "usbp_monthly_apprehensions_fy2000_fy2019.pdf", timeout=300)
        saved.append("usbp_monthly_apprehensions_fy2000_fy2019.pdf")
    return saved


def fetch_iom(cfg, out: Path) -> list[str]:
    meta = get(cfg["sources"]["hdx_missing_migrants"]).json()
    saved = []
    for res in meta["result"]["resources"]:
        url = res.get("url", "")
        if res.get("format", "").lower() in ("csv", "xlsx") and "global" in (res.get("name", "") + url).lower():
            name = url.rsplit("/", 1)[-1].split("?")[0]
            download(url, out / name)
            saved.append(name)
    if not saved:  # fall back to the first CSV resource
        for res in meta["result"]["resources"]:
            if res.get("format", "").lower() == "csv":
                name = res["url"].rsplit("/", 1)[-1].split("?")[0]
                download(res["url"], out / name)
                saved.append(name)
                break
    if not saved:
        raise FetchError("no CSV resource in HDX package")
    return saved


WEATHER_VARS = ["wind_speed_10m_max", "wind_gusts_10m_max", "temperature_2m_max", "precipitation_sum"]
NASA_POWER = "https://power.larc.nasa.gov/api/temporal/daily/point"


def _open_meteo_point(cfg, lat, lon, start: int, end: dt.date, parts: Path) -> dict:
    """One point from Open-Meteo, one calendar year per request; finished years are kept on disk,
    so a re-run resumes where the last one stopped."""
    wc = cfg.get("weather", {})
    daily: dict[str, list] = {"time": [], **{v: [] for v in WEATHER_VARS}}
    for year in range(start, end.year + 1):
        part = parts / f"{year}.json"
        if not part.exists():
            y_end = min(dt.date(year, 12, 31), end)
            params = {"latitude": lat, "longitude": lon, "start_date": f"{year}-01-01",
                      "end_date": y_end.isoformat(), "daily": ",".join(WEATHER_VARS), "timezone": "UTC"}
            r = get(cfg["sources"]["open_meteo_archive"], params=params, timeout=180,
                    retries=int(wc.get("retries", 8)), max_wait=float(wc.get("max_wait_seconds", 90)))
            js = r.json()
            if "daily" not in js:
                raise FetchError(f"Open-Meteo: no daily block for {lat},{lon} {year}")
            parts.mkdir(parents=True, exist_ok=True)
            part.write_text(json.dumps(js), encoding="utf-8")
            time.sleep(float(wc.get("pause_seconds", 1.0)))  # be polite to a free service
        d = json.loads(part.read_text(encoding="utf-8"))["daily"]
        for k in daily:
            daily[k] += d.get(k, [None] * len(d["time"]))
    return {"source": "open-meteo (ERA5 reanalysis)", "latitude": lat, "longitude": lon,
            "units": {"wind": "km/h", "temperature": "C", "precipitation": "mm"}, "daily": daily}


def _nasa_power_point(cfg, lat, lon, start: int, end: dt.date) -> dict:
    """Backup source: NASA POWER (MERRA-2), converted to the same layout and units as Open-Meteo."""
    params = {"parameters": "WS10M_MAX,T2M_MAX,PRECTOTCORR", "community": "RE", "latitude": lat,
              "longitude": lon, "start": f"{start}0101", "end": end.strftime("%Y%m%d"), "format": "JSON"}
    url = cfg["sources"].get("nasa_power_daily", NASA_POWER)
    js = get(url, params=params, timeout=300, retries=6, ok_json_error=True).json()
    par = js["properties"]["parameter"]
    fill = js.get("header", {}).get("fill_value", -999.0)
    days = sorted(par["WS10M_MAX"])

    def col(k, f=1.0):
        return [None if par[k][t] == fill else round(par[k][t] * f, 3) for t in days]

    daily = {"time": [f"{t[:4]}-{t[4:6]}-{t[6:]}" for t in days],
             "wind_speed_10m_max": col("WS10M_MAX", 3.6),  # m/s -> km/h, to match Open-Meteo
             "wind_gusts_10m_max": [None] * len(days),       # POWER has no gusts
             "temperature_2m_max": col("T2M_MAX"), "precipitation_sum": col("PRECTOTCORR")}
    return {"source": "NASA POWER (MERRA-2 reanalysis)", "latitude": lat, "longitude": lon,
            "units": {"wind": "km/h (converted from m/s)", "temperature": "C", "precipitation": "mm"},
            "daily": daily}


def fetch_weather(cfg, out: Path) -> list[str]:
    """Daily sea and land weather for every route's points.

    Robust by design (v0.2.1): yearly requests with retries and backoff, resumable year files, and a
    backup source. To keep the weather comparable across routes, if Open-Meteo fails for ANY point after
    all retries, every point is taken from NASA POWER instead (one source for the whole study).
    Which source was used is written to weather_source.json and reported.
    """
    wc = cfg.get("weather", {})
    end = dt.date.today().replace(day=1) - dt.timedelta(days=1)
    start = int(wc.get("first_year", 2009))
    points = [(c, i, lat, lon) for c, v in cfg["corridors"].items() for i, (lat, lon) in enumerate(v["weather_points"])]
    results, errors = {}, []
    for cname, i, lat, lon in points:
        try:
            results[(cname, i)] = _open_meteo_point(cfg, lat, lon, start, end, out / "_parts" / f"{cname}_{i}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{cname}_{i}: {exc}")
            break  # one failure decides the source for all points; no need to keep hammering the service
    if errors:
        if not wc.get("fallback", "nasa_power"):
            raise FetchError("Open-Meteo failed and no fallback is set: " + "; ".join(errors))
        results = {(c, i): _nasa_power_point(cfg, lat, lon, start, end) for c, i, lat, lon in points}
    saved = []
    for (cname, i), js in results.items():
        name = f"{cname}_{i}.json"
        (out / name).write_text(json.dumps(js), encoding="utf-8")
        saved.append(name)
    src = sorted({js["source"] for js in results.values()})
    (out / "weather_source.json").write_text(json.dumps(
        {"source": src, "open_meteo_errors": errors, "points": len(points)}, indent=1), encoding="utf-8")
    saved.append("weather_source.json")
    return saved


def fetch_world_bank(cfg, out: Path) -> list[str]:
    codes = ";".join(_all_origins(cfg))
    saved = []
    for key, (ind, src) in WB_INDICATORS.items():
        url = f"{cfg['sources']['world_bank_api']}/country/{codes}/indicator/{ind}"
        r = get(url, params={"format": "json", "per_page": 20000, "date": "2000:2030", "source": src})
        (out / f"{key}.json").write_text(r.text, encoding="utf-8")
        saved.append(f"{key}.json")
    return saved


def fetch_eurostat(cfg, out: Path) -> list[str]:
    od = cfg["origin_destination"]
    citizens = [ISO3_TO_ISO2[c] for c in od["origins"] if c in ISO3_TO_ISO2]
    saved = []
    base = cfg["sources"]["eurostat_api"]
    for geo in [d for d in od["destinations"] if d != "UK"]:
        params = [("format", "JSON"), ("lang", "EN"), ("geo", geo), ("sex", "T"), ("age", "TOTAL"),
                  ("applicant", "FRST")] + [("citizen", c) for c in citizens]
        r = get(f"{base}/migr_asyappctzm", params=params, timeout=300)
        (out / f"asylum_{geo}.json").write_text(r.text, encoding="utf-8")
        saved.append(f"asylum_{geo}.json")
        params = [("format", "JSON"), ("lang", "EN"), ("geo", geo), ("reason", "TOTAL"),
                  ("duration", "TOTAL")] + [("citizen", c) for c in citizens]
        try:
            r = get(f"{base}/migr_resfirst", params=params, timeout=300)
            (out / f"permits_{geo}.json").write_text(r.text, encoding="utf-8")
            saved.append(f"permits_{geo}.json")
        except FetchError:
            pass  # legal-permit series is secondary; absence is logged by harmonise
    return saved


def fetch_unhcr(cfg, out: Path) -> list[str]:
    params = {"yearFrom": 2009, "coa": "GBR", "coo_all": "true", "cf_type": "ISO", "limit": 10000}
    r = get(f"{cfg['sources']['unhcr_api']}/asylum-applications/", params=params)
    (out / "asylum_applications_GBR.json").write_text(r.text, encoding="utf-8")
    return ["asylum_applications_GBR.json"]


def fetch_ucdp(cfg, out: Path) -> list[str]:
    links = find_links(cfg["sources"]["ucdp_ged_candidate"], r"ged\d+-csv\.zip|GEDEvent_v\d+_0_\d+\.csv")
    if not links:
        raise FetchError("no UCDP GED files found on downloads page")
    main = [u for u in links if u.lower().endswith("-csv.zip")]
    cand = [u for u in links if "gedevent" in u.lower()]
    saved = []
    for url in sorted(main)[-1:] + cand:
        name = url.rsplit("/", 1)[-1]
        download(url, out / name, timeout=600)
        saved.append(name)
    return saved


def fetch_fao(cfg, out: Path) -> list[str]:
    links = find_links(cfg["sources"]["fao_food_price_index"], r"food_price_ind.*\.csv")
    if not links:
        raise FetchError("no FAO food price index CSV found")
    url = links[0].replace("&amp;", "&")
    name = url.rsplit("/", 1)[-1].split("?")[0]  # keep the file name, drop the query string
    download(url, out / name)
    return [name]


def fetch_overstay(cfg, out: Path) -> list[str]:
    """DHS Entry/Exit Overstay Reports (yearly PDFs).

    v0.2.2: the links are read from the DHS publication page, plus any fixed URLs in the config.
    The reports cover fiscal years; the exploratory stage keeps only FY2018 and earlier (see pipeline).
    """
    from urllib.parse import unquote
    urls = list(cfg["sources"].get("dhs_overstay_reports") or [])
    page = cfg["sources"].get("dhs_overstay_page")
    if page:
        urls += [u for u in find_links(page, r"overstay.*\.pdf|\.pdf") if "overstay" in unquote(u).lower()]
    saved, seen = [], set()
    for url in urls:
        name = unquote(url.rsplit("/", 1)[-1].split("?")[0]).replace(" ", "_").replace(",", "")
        if name in seen:
            continue
        seen.add(name)
        download(url, out / name, timeout=300)
        saved.append(name)
    if not saved:
        raise FetchError("no overstay report found (set sources.dhs_overstay_page or dhs_overstay_reports)")
    return saved


FETCHERS: dict[str, Callable] = {
    "uk_small_boats": fetch_uk_small_boats,
    "frontex": fetch_frontex,
    "cbp": fetch_cbp,
    "iom_missing_migrants": fetch_iom,
    "weather": fetch_weather,
    "world_bank": fetch_world_bank,
    "eurostat": fetch_eurostat,
    "unhcr": fetch_unhcr,
    "ucdp": fetch_ucdp,
    "fao": fetch_fao,
    "overstay": fetch_overstay,
}


def fetch_all(cfg, snapshot_dir: Path, only: list[str] | None = None, log_name: str = "fetch_log.json") -> dict:
    """Run every fetcher. Never raises for a single source: failures are logged."""
    log = {"started_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "sources": {}}
    for name, fn in FETCHERS.items():
        if only and name not in only:
            continue
        out = snapshot_dir / name
        out.mkdir(parents=True, exist_ok=True)
        entry = {"mode": "live"}
        try:
            entry["files"] = fn(cfg, out)
            entry["status"] = "ok"
        except Exception as exc:  # noqa: BLE001 - every failure is recorded, then manual fallback
            entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["trace"] = traceback.format_exc(limit=3)
            manual = ROOT / "data" / "manual" / name
            files = [p for p in manual.glob("*") if p.is_file()] if manual.exists() else []
            if files:
                for p in files:
                    shutil.copy2(p, out / p.name)
                entry.update(mode="manual", status="ok", files=[p.name for p in files])
            else:
                entry["status"] = "failed"
        log["sources"][name] = entry
        print(f"[fetch] {name:22s} {entry['status']:6s} ({entry['mode']})")
    log["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    (snapshot_dir / log_name).write_text(json.dumps(log, indent=2), encoding="utf-8")
    return log
