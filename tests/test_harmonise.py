# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Parsers on tiny files shaped like each public source (made-up numbers, format checks only)."""
import json

import pandas as pd

from mews.config import load_config
from mews.data import harmonise as hz


def test_frontex_cbp_iom_weather_wb_eurostat(tmp_path):
    cfg = load_config()
    q = hz.Quality()
    # Frontex-style sheet: title rows, then Route + month columns + a yearly total column
    fx = tmp_path / "frontex"
    fx.mkdir()
    rows = [["Monthly detections"], [], ["Route", "Nationality", "2009-01", "2009-02", "2009"],
            ["Central Mediterranean", "A", 10, 20, 30], ["Central Mediterranean", "B", 1, 2, 3],
            ["Western Balkan", "A", 5, 6, 11]]
    rows = [r + [None] * (5 - len(r)) for r in rows]
    pd.DataFrame(rows).to_excel(fx / "Monthly_detections.xlsx", header=False, index=False)
    t = hz.parse_frontex(fx, cfg, q)
    cm = t[t["corridor"] == "CENTRAL_MED"].sort_values("month")["crossings"].tolist()
    assert cm == [11, 22]  # yearly total column ignored
    # CBP-style CSV: fiscal year starts in October
    cb = tmp_path / "cbp"
    cb.mkdir()
    pd.DataFrame({"Fiscal Year": ["2024", "2024", "2024"], "Month (abbv)": ["OCT", "OCT", "JAN"],
                  "Land Border Region": ["Southwest Land Border", "Northern Land Border", "Southwest Land Border"],
                  "Encounter Count": [100, 7, 50]}).to_csv(cb / "enc.csv", index=False)
    c = hz.parse_cbp(cb, q).set_index("month")["crossings"]
    assert c[pd.Timestamp("2023-10-01")] == 100 and c[pd.Timestamp("2024-01-01")] == 50
    # IOM-style CSV with an HXL tag row
    io = tmp_path / "iom"
    io.mkdir()
    pd.DataFrame({"Incident Date": ["#date", "2020-01-05", "2020-01-20", "2020-03-02"],
                  "Migration route": ["#route", "Central Mediterranean", "Central Mediterranean", "English Channel"],
                  "Total Number of Dead and Missing": ["#affected", 3, 4, 1]}).to_csv(io / "global.csv", index=False)
    d = hz.parse_iom(io, cfg, q)
    cmd = d[d["corridor"] == "CENTRAL_MED"].set_index("month")["dead_missing"]
    assert cmd[pd.Timestamp("2020-01-01")] == 7 and cmd[pd.Timestamp("2020-02-01")] == 0
    # Open-Meteo JSON
    we = tmp_path / "weather"
    we.mkdir()
    (we / "UK_CHANNEL_0.json").write_text(json.dumps({"daily": {
        "time": ["2020-01-01", "2020-01-02"], "wind_speed_10m_max": [10, 30], "wind_gusts_10m_max": [20, 50],
        "temperature_2m_max": [5, 7], "precipitation_sum": [0, 2]}}))
    w = hz.parse_weather(we, q)
    assert w["calm_share"].iloc[0] == 0.5
    # World Bank JSON
    wb = tmp_path / "wb"
    wb.mkdir()
    (wb / "inflation.json").write_text(json.dumps([{"page": 1}, [
        {"countryiso3code": "AFG", "country": {"id": "AF"}, "date": "2020", "value": 5.0}]]))
    assert hz.parse_world_bank(wb, q)["inflation"].iloc[0] == 5.0
    # Eurostat JSON-stat
    js = {"id": ["citizen", "geo", "time"], "size": [1, 1, 2],
          "dimension": {"citizen": {"category": {"index": {"AF": 0}}}, "geo": {"category": {"index": {"DE": 0}}},
                        "time": {"category": {"index": {"2024M01": 0, "2024M02": 1}}}},
          "value": {"0": 120, "1": 80}}
    eu = tmp_path / "eurostat"
    eu.mkdir()
    (eu / "asylum_DE.json").write_text(json.dumps(js))
    a, _ = hz.parse_eurostat(eu, q)
    assert a["applications"].tolist() == [120, 80] and a["origin"].iloc[0] == "AFG"
