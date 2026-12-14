# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Turn a raw snapshot into tidy monthly tables, with a data-quality log.

Output tables (all aggregate):
  targets        corridor, month, crossings
  deaths         corridor, month, dead_missing
  weather        corridor, month, wind_mean, calm_share, gust_mean, tmax_mean, precip_sum
  conflict       iso3, month, fatalities
  wb             iso3, year, <indicators>
  food           month, food_price_index
  od_asylum      origin, destination, month, applications
  uk_asylum_year origin, year, applications
  permits        origin, destination, year, first_permits
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from .sources import ISO3_TO_ISO2

ISO2_TO_ISO3 = {v: k for k, v in ISO3_TO_ISO2.items()}
MONTHS = {m: i for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}
GED_NAME_FIX = {
    "DR Congo (Zaire)": "COD", "Yemen (North Yemen)": "YEM", "Myanmar (Burma)": "MMR", "Russia (Soviet Union)": "RUS",
    "Serbia (Yugoslavia)": "SRB", "Ivory Coast": "CIV", "Iran": "IRN", "Syria": "SYR", "Turkey": "TUR",
    "Cambodia (Kampuchea)": "KHM", "Madagascar (Malagasy)": "MDG", "Zimbabwe (Rhodesia)": "ZWE", "Bosnia-Herzegovina": "BIH",
    "Venezuela": "VEN", "Bolivia": "BOL", "Laos": "LAO", "Vietnam (North Vietnam)": "VNM", "Tanzania": "TZA",
    "Kingdom of eSwatini (Swaziland)": "SWZ", "Macedonia, FYR": "MKD", "Moldova": "MDA", "Palestine": "PSE",
}


class Quality:
    def __init__(self):
        self.issues: list[dict] = []
        self.series: dict[str, dict] = {}

    def issue(self, source: str, msg: str, severity: str = "warning"):
        self.issues.append({"source": source, "severity": severity, "message": msg})

    def describe(self, name: str, df: pd.DataFrame, time_col: str = "month", group: str | None = None):
        if df is None or df.empty:
            self.series[name] = {"rows": 0}
            return
        info = {"rows": int(len(df)), "start": str(df[time_col].min())[:10], "end": str(df[time_col].max())[:10],
                "missing_values": int(df.isna().sum().sum())}
        if group and time_col == "month":
            gaps = {}
            for g, sub in df.groupby(group):
                full = pd.date_range(sub[time_col].min(), sub[time_col].max(), freq="MS")
                gaps[str(g)] = int(len(full) - sub[time_col].nunique())
            info["missing_months_by_group"] = gaps
        self.series[name] = info

    def to_dict(self):
        return {"series": self.series, "issues": self.issues}


def _month(s) -> pd.Series:
    return pd.to_datetime(s, errors="coerce").dt.to_period("M").dt.to_timestamp()


def _suffix(path: Path) -> str:
    """File type from the name, ignoring a URL query string; sniff files saved without one."""
    name = path.name.split("?")[0].lower()
    suf = Path(name).suffix
    if suf:
        return suf
    with open(path, "rb") as f:
        head = f.read(4)
    if head.startswith(b"PK"):
        return ".xlsx"
    return ".csv" if b"\x00" not in head else ""


def _read_any(path: Path) -> dict[str, pd.DataFrame]:
    suf = _suffix(path)
    if suf == ".csv":
        for enc in ("utf-8", "latin-1"):
            try:
                return {"csv": pd.read_csv(path, low_memory=False, encoding=enc)}
            except UnicodeDecodeError:
                continue
    if suf in (".xlsx", ".xls"):
        return pd.read_excel(path, sheet_name=None, header=None)
    if suf == ".ods":
        return pd.read_excel(path, sheet_name=None, header=None, engine="odf")
    return {}


def _header_at(df: pd.DataFrame, must: str) -> pd.DataFrame | None:
    """Find the first row containing `must` (regex) and use it as header."""
    rx = re.compile(must, re.I)
    for i in range(min(len(df), 40)):
        row = df.iloc[i].astype(str)
        if row.str.contains(rx).any():
            out = df.iloc[i + 1:].copy()
            out.columns = [str(c).strip() for c in df.iloc[i]]
            return out.reset_index(drop=True)
    return None


# ---------------------------------------------------------------- targets
def parse_uk(folder: Path, q: Quality) -> pd.DataFrame:
    """Daily or monthly small-boat arrivals -> monthly totals."""
    best = None
    for p in sorted(folder.glob("*")):
        if p.suffix.lower() not in (".ods", ".xlsx", ".csv"):
            continue
        try:
            sheets = _read_any(p)
        except Exception as exc:  # noqa: BLE001
            q.issue("uk_small_boats", f"cannot read {p.name}: {exc}")
            continue
        for sname, raw in sheets.items():
            df = _header_at(raw, r"^date$") if sname != "csv" else raw
            if df is None:
                continue
            cols = {c.lower(): c for c in df.columns}
            dcol = cols.get("date")
            vcol = next((cols[c] for c in cols if re.search(r"migrants|people|arriv", c)), None)
            if not dcol or not vcol:
                continue
            m = pd.DataFrame({"month": _month(df[dcol]), "v": pd.to_numeric(df[vcol], errors="coerce")}).dropna()
            if len(m) > (0 if best is None else len(best)):
                best = m
    if best is None:
        q.issue("uk_small_boats", "no date + arrivals sheet found", "error")
        return pd.DataFrame(columns=["corridor", "month", "crossings"])
    out = best.groupby("month", as_index=False)["v"].sum().rename(columns={"v": "crossings"})
    out.insert(0, "corridor", "UK_CHANNEL")
    return out


def parse_frontex(folder: Path, cfg, q: Quality) -> pd.DataFrame:
    frames = []
    for p in sorted(folder.glob("*.xls*")):
        for sname, raw in _read_any(p).items():
            df = _header_at(raw, r"^route$")
            if df is None:
                continue
            route_col = next(c for c in df.columns if c.lower() == "route")
            month_cols = [c for c in df.columns if pd.notna(pd.to_datetime(c, errors="coerce", format="mixed"))
                          and re.search(r"\d{4}", c) and not re.fullmatch(r"\s*\d{4}(\.0)?\s*", c)]  # skip yearly totals
            if not month_cols:
                continue
            long = df.melt(id_vars=[route_col], value_vars=month_cols, var_name="m", value_name="v")
            long["month"] = _month(pd.to_datetime(long["m"], errors="coerce", format="mixed"))
            long["v"] = pd.to_numeric(long["v"], errors="coerce")
            frames.append(long.rename(columns={route_col: "route"})[["route", "month", "v"]])
    if not frames:
        q.issue("frontex", "no sheet with a Route column and month columns", "error")
        return pd.DataFrame(columns=["corridor", "month", "crossings"])
    allr = pd.concat(frames).dropna(subset=["month"])
    out = []
    for cname, c in cfg["corridors"].items():
        if c["target_source"] != "frontex":
            continue
        sub = allr[allr["route"].astype(str).str.contains(c["frontex_route"], case=False, regex=False)]
        if sub.empty:
            q.issue("frontex", f"route '{c['frontex_route']}' not found", "error")
            continue
        g = sub.groupby("month", as_index=False)["v"].sum(min_count=1).rename(columns={"v": "crossings"})
        g.insert(0, "corridor", cname)
        out.append(g)
    return pd.concat(out) if out else pd.DataFrame(columns=["corridor", "month", "crossings"])


FY_MONTHS = ["OCT", "NOV", "DEC", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP"]


def _cbp_vintage(name: str) -> tuple:
    """Order CBP files from oldest to newest release, e.g. sbo-encounters-fy23-fy26-aug.csv.

    The files overlap (each covers about four fiscal years), so every month must come from ONE file,
    the newest that covers it; summing across files would count the same people several times.
    """
    m = re.search(r"fy(\d{2})-fy(\d{2})(?:-([a-z]{3}))?", name.lower())
    if not m:
        return (0, 0, name)
    rel = m.group(3)
    return (int(m.group(2)), FY_MONTHS.index(rel.upper()) + 1 if rel and rel.upper() in FY_MONTHS else 13, name)


def parse_usbp_history_pdf(path: Path, q: Quality) -> pd.DataFrame:
    """'Southwest Border' row of the official USBP monthly apprehensions tables, FY2000-FY2019.

    Each page is one fiscal year (October to September). The 12 months must add up to the printed
    yearly total, or the page is rejected.
    """
    import pdfplumber
    rows = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            fy = re.search(r"FY\s*(\d{4})", text)
            line = next((ln for ln in text.splitlines() if ln.startswith("Southwest Border")), None)
            if line is None:
                continue
            nums = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", line)]
            if fy is None:  # the FY2019 page has no title line; it follows FY2018
                fy_year = (max(r[0] for r in rows) + 1) if rows else None
            else:
                fy_year = int(fy.group(1))
            if fy_year is None or len(nums) < 13:
                q.issue("cbp", f"USBP history PDF: page {page.page_number} not read")
                continue
            months, total = nums[:12], nums[12]
            if sum(months) != total:
                q.issue("cbp", f"USBP history PDF FY{fy_year}: months add to {sum(months)}, total says {total}", "error")
                continue
            rows.append((fy_year, months))
    out = []
    for fy_year, months in rows:
        for k, v in enumerate(months):
            cal_m = (k + 9) % 12 + 1
            out.append({"month": pd.Timestamp(fy_year - 1 if cal_m >= 10 else fy_year, cal_m, 1), "crossings": float(v)})
    return pd.DataFrame(out)


def parse_cbp(folder: Path, q: Quality, component: str | None = "U.S. Border Patrol") -> pd.DataFrame:
    by_month: dict[pd.Timestamp, float] = {}
    files = sorted(folder.glob("*.csv"), key=lambda p: _cbp_vintage(p.name))
    for p in files:  # oldest first, so newer releases overwrite older ones month by month
        df = _read_any(p)["csv"]
        cols = {c.lower().strip(): c for c in df.columns}
        need = ["fiscal year", "month (abbv)", "encounter count"]
        if not all(n in cols for n in need):
            q.issue("cbp", f"{p.name}: expected columns {need}")
            continue
        region = next((cols[c] for c in cols if "land border region" in c), None)
        if region is not None:
            df = df[df[region].astype(str).str.contains("southwest", case=False)]
        if component and "component" in cols:  # same definition as the older USBP series
            df = df[df[cols["component"]].astype(str).str.strip().str.lower() == component.lower()]
        mon = df[cols["month (abbv)"]].astype(str).str.upper().str[:3].map(MONTHS)
        fy = pd.to_numeric(df[cols["fiscal year"]].astype(str).str.extract(r"(\d{4})")[0], errors="coerce")
        year = np.where(mon >= 10, fy - 1, fy)
        f = pd.DataFrame({"month": pd.to_datetime(dict(year=year, month=mon, day=1), errors="coerce"),
                          "v": pd.to_numeric(df[cols["encounter count"]], errors="coerce")}).dropna()
        for m, v in f.groupby("month")["v"].sum().items():
            by_month[m] = float(v)
    if not by_month:
        q.issue("cbp", "no usable CBP encounters file", "error")
    out = pd.DataFrame({"month": list(by_month), "crossings": list(by_month.values())})
    pdfs = sorted(folder.glob("usbp_monthly_apprehensions*.pdf"))
    if pdfs:
        hist = parse_usbp_history_pdf(pdfs[0], q)
        first_csv = out["month"].min() if not out.empty else pd.Timestamp.max
        hist = hist[hist["month"] < first_csv]  # the newer files win where both exist
        out = pd.concat([hist, out], ignore_index=True)
    if out.empty:
        return pd.DataFrame(columns=["corridor", "month", "crossings"])
    out = out.sort_values("month").reset_index(drop=True)
    out.insert(0, "corridor", "US_SOUTHWEST")
    return out


def parse_iom(folder: Path, cfg, q: Quality) -> pd.DataFrame:
    frames = []
    for p in sorted(folder.glob("*")):
        if not p.is_file() or _suffix(p) not in (".csv", ".xlsx"):
            continue
        sheets = _read_any(p) if _suffix(p) == ".csv" else {
            k: _header_at(v, r"migration route") for k, v in _read_any(p).items()}
        for df in sheets.values():
            if df is None or df.empty:
                continue
            if str(df.iloc[0, 0]).startswith("#"):  # HXL tag row on HDX files
                df = df.iloc[1:]
            # IOM has used both "Migration route" and "migration_route" style headers
            cols = {str(c).lower().strip().replace("_", " "): c for c in df.columns}
            route = next((cols[c] for c in cols if "migration route" in c), None)
            date = next((cols[c] for c in cols if c in ("incident date", "reported date", "website date")), None)
            total = next((cols[c] for c in cols if "total number of dead and missing" in c
                          or c == "total dead and missing"), None)
            if route is None or date is None:
                continue
            if total is None:
                dead = pd.to_numeric(df.get(cols.get("number of dead")), errors="coerce").fillna(0)
                miss = pd.to_numeric(df.get(cols.get("minimum estimated number of missing")), errors="coerce").fillna(0)
                val = dead + miss
            else:
                val = pd.to_numeric(df[total], errors="coerce")
            frames.append(pd.DataFrame({"route": df[route].astype(str), "month": _month(df[date]), "v": val}))
    if not frames:
        q.issue("iom_missing_migrants", "no usable file", "error")
        return pd.DataFrame(columns=["corridor", "month", "dead_missing"])
    allr = pd.concat(frames).dropna(subset=["month"])
    out = []
    for cname, c in cfg["corridors"].items():
        mask = np.zeros(len(allr), bool)
        for r in c["deaths_route"]:
            mask |= allr["route"].str.contains(r, case=False, regex=False).to_numpy()
        sub = allr[mask]
        if sub.empty:
            q.issue("iom_missing_migrants", f"{cname}: route names {c['deaths_route']} not found")
            continue
        g = sub.groupby("month", as_index=False)["v"].sum().rename(columns={"v": "dead_missing"})
        full = pd.DataFrame({"month": pd.date_range(g["month"].min(), allr["month"].max(), freq="MS")})
        g = full.merge(g, how="left").fillna({"dead_missing": 0})  # no record in a month = zero recorded
        g.insert(0, "corridor", cname)
        out.append(g)
    return pd.concat(out)


# ---------------------------------------------------------------- drivers
def parse_weather(folder: Path, q: Quality) -> pd.DataFrame:
    frames = []
    src = folder / "weather_source.json"
    if src.exists():
        info = json.loads(src.read_text(encoding="utf-8"))
        if info.get("open_meteo_errors"):
            q.issue("weather", f"Open-Meteo failed, all points taken from backup: {', '.join(info['source'])}")
    for p in sorted(folder.glob("*.json")):
        if p.name == "weather_source.json":
            continue
        corridor = p.stem.rsplit("_", 1)[0]
        d = json.loads(p.read_text(encoding="utf-8")).get("daily", {})
        if not d:
            q.issue("weather", f"{p.name}: no daily block")
            continue
        df = pd.DataFrame(d)
        for col in ("wind_speed_10m_max", "wind_gusts_10m_max", "temperature_2m_max", "precipitation_sum"):
            df[col] = pd.to_numeric(df.get(col), errors="coerce")  # backup source has no gusts
        df["month"] = _month(df["time"])
        df["corridor"] = corridor
        frames.append(df)
    if not frames:
        q.issue("weather", "no weather files", "error")
        return pd.DataFrame(columns=["corridor", "month"])
    df = pd.concat(frames)
    df["calm"] = (df["wind_speed_10m_max"] < 20).astype(float).where(df["wind_speed_10m_max"].notna())  # < 20 km/h max wind = calm day
    return (df.groupby(["corridor", "month"], as_index=False)
              .agg(wind_mean=("wind_speed_10m_max", "mean"), calm_share=("calm", "mean"),
                   gust_mean=("wind_gusts_10m_max", "mean"), tmax_mean=("temperature_2m_max", "mean"),
                   precip_sum=("precipitation_sum", "sum")))


def parse_world_bank(folder: Path, q: Quality) -> pd.DataFrame:
    frames = []
    for p in sorted(folder.glob("*.json")):
        try:
            js = json.loads(p.read_text(encoding="utf-8"))
            rows = js[1] if isinstance(js, list) and len(js) > 1 else []
        except json.JSONDecodeError:
            q.issue("world_bank", f"{p.name}: invalid JSON")
            continue
        df = pd.DataFrame([{"iso3": r.get("countryiso3code") or r["country"]["id"], "year": int(r["date"]),
                            p.stem: r["value"]} for r in rows if r.get("value") is not None])
        if not df.empty:
            frames.append(df.groupby(["iso3", "year"], as_index=False).first())
    if not frames:
        q.issue("world_bank", "no indicator data", "error")
        return pd.DataFrame(columns=["iso3", "year"])
    out = frames[0]
    for f in frames[1:]:
        out = out.merge(f, on=["iso3", "year"], how="outer")
    return out


def _ged_iso3(name: str) -> str | None:
    if name in GED_NAME_FIX:
        return GED_NAME_FIX[name]
    try:
        import pycountry
        return pycountry.countries.lookup(re.sub(r"\s*\(.*\)", "", name)).alpha_3
    except Exception:  # noqa: BLE001
        return None


def parse_ucdp(folder: Path, q: Quality) -> pd.DataFrame:
    frames = []
    for p in sorted(folder.glob("*")):
        try:
            if p.suffix == ".zip":
                with zipfile.ZipFile(p) as z:
                    name = next(n for n in z.namelist() if n.endswith(".csv"))
                    df = pd.read_csv(z.open(name), usecols=["country", "date_start", "best"], low_memory=False)
            elif p.suffix == ".csv":
                df = pd.read_csv(p, usecols=["country", "date_start", "best"], low_memory=False)
            else:
                continue
        except Exception as exc:  # noqa: BLE001
            q.issue("ucdp", f"{p.name}: {exc}")
            continue
        frames.append(df)
    if not frames:
        q.issue("ucdp", "no GED data", "error")
        return pd.DataFrame(columns=["iso3", "month", "fatalities"])
    df = pd.concat(frames)
    names = {n: _ged_iso3(n) for n in df["country"].unique()}
    unmapped = [n for n, v in names.items() if v is None]
    if unmapped:
        q.issue("ucdp", f"unmapped country names (dropped): {unmapped[:20]}")
    df["iso3"] = df["country"].map(names)
    df["month"] = _month(df["date_start"])
    out = df.dropna(subset=["iso3"]).groupby(["iso3", "month"], as_index=False)["best"].sum()
    return out.rename(columns={"best": "fatalities"}).drop_duplicates(["iso3", "month"], keep="last")


def parse_fao(folder: Path, q: Quality) -> pd.DataFrame:
    for p in sorted(folder.glob("*")):
        if not p.is_file() or _suffix(p) != ".csv":  # the FAO link carries a query string after ".csv"
            continue
        raw = pd.read_csv(p, header=None, encoding="latin-1")
        df = _header_at(raw, r"^date$")
        if df is None:
            continue
        fcol = next((c for c in df.columns if "food price index" in c.lower()), None)
        if fcol is None:
            continue
        out = pd.DataFrame({"month": _month(df["Date"]), "food_price_index": pd.to_numeric(df[fcol], errors="coerce")})
        return out.dropna()
    q.issue("fao", "no food price index column found")
    return pd.DataFrame(columns=["month", "food_price_index"])


def _jsonstat(js: dict) -> pd.DataFrame:
    """Minimal JSON-stat 2.0 reader (Eurostat)."""
    ids, sizes = js["id"], js["size"]
    cats = []
    for d in ids:
        idx = js["dimension"][d]["category"]["index"]
        order = sorted(idx, key=idx.get) if isinstance(idx, dict) else idx
        cats.append(order)
    rows = []
    for k, v in js.get("value", {}).items():
        k = int(k)
        coords = []
        for s in reversed(sizes):
            coords.append(k % s)
            k //= s
        coords = coords[::-1]
        rows.append([cats[i][c] for i, c in enumerate(coords)] + [v])
    return pd.DataFrame(rows, columns=ids + ["value"])


def parse_eurostat(folder: Path, q: Quality) -> tuple[pd.DataFrame, pd.DataFrame]:
    asy, per = [], []
    for p in sorted(folder.glob("*.json")):
        try:
            df = _jsonstat(json.loads(p.read_text(encoding="utf-8")))
        except Exception as exc:  # noqa: BLE001
            q.issue("eurostat", f"{p.name}: {exc}")
            continue
        df["origin"] = df["citizen"].map(ISO2_TO_ISO3)
        if p.stem.startswith("asylum"):
            df["month"] = _month(df["time"].str.replace("M", "-"))
            asy.append(df.rename(columns={"geo": "destination", "value": "applications"})
                       [["origin", "destination", "month", "applications"]])
        else:
            df["year"] = pd.to_numeric(df["time"], errors="coerce")
            per.append(df.rename(columns={"geo": "destination", "value": "first_permits"})
                       [["origin", "destination", "year", "first_permits"]])
    a = pd.concat(asy).dropna() if asy else pd.DataFrame(columns=["origin", "destination", "month", "applications"])
    b = pd.concat(per).dropna() if per else pd.DataFrame(columns=["origin", "destination", "year", "first_permits"])
    if a.empty:
        q.issue("eurostat", "no asylum application data", "error")
    return a, b


def parse_unhcr(folder: Path, q: Quality) -> pd.DataFrame:
    for p in folder.glob("*.json"):
        items = json.loads(p.read_text(encoding="utf-8")).get("items", [])
        df = pd.DataFrame(items)
        if df.empty:
            continue
        col = "applied" if "applied" in df else next((c for c in df.columns if "applied" in c.lower()), None)
        return (df.assign(applications=pd.to_numeric(df[col], errors="coerce"))
                  .groupby(["coo_iso", "year"], as_index=False)["applications"].sum()
                  .rename(columns={"coo_iso": "origin"}))
    q.issue("unhcr", "no UK asylum data")
    return pd.DataFrame(columns=["origin", "year", "applications"])


def harmonise(snapshot: Path, cfg, out_dir: Path) -> dict:
    """Parse every source in `snapshot` into CSVs in `out_dir`. Returns the quality report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    q = Quality()
    tables: dict[str, pd.DataFrame] = {}
    parts = []
    if (snapshot / "uk_small_boats").exists():
        parts.append(parse_uk(snapshot / "uk_small_boats", q))
    if (snapshot / "frontex").exists():
        parts.append(parse_frontex(snapshot / "frontex", cfg, q))
    if (snapshot / "cbp").exists():
        parts.append(parse_cbp(snapshot / "cbp", q))
    tables["targets"] = pd.concat(parts) if parts else pd.DataFrame(columns=["corridor", "month", "crossings"])
    sub = lambda n: snapshot / n  # noqa: E731
    tables["deaths"] = parse_iom(sub("iom_missing_migrants"), cfg, q)
    tables["weather"] = parse_weather(sub("weather"), q)
    tables["wb"] = parse_world_bank(sub("world_bank"), q)
    tables["conflict"] = parse_ucdp(sub("ucdp"), q)
    tables["food"] = parse_fao(sub("fao"), q)
    tables["od_asylum"], tables["permits"] = parse_eurostat(sub("eurostat"), q)
    tables["uk_asylum_year"] = parse_unhcr(sub("unhcr"), q)
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
        tcol = "month" if "month" in df.columns else ("year" if "year" in df.columns else None)
        group = "corridor" if "corridor" in df.columns else None
        if tcol:
            q.describe(name, df, tcol, group)
    report = q.to_dict()
    (out_dir / "quality.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report


def load_processed(out_dir: Path) -> dict[str, pd.DataFrame]:
    tables = {}
    for p in out_dir.glob("*.csv"):
        df = pd.read_csv(p)
        if "month" in df.columns:
            df["month"] = pd.to_datetime(df["month"])
        tables[p.stem] = df
    return tables
