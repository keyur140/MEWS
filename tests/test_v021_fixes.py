# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""v0.2.1 fixes found by the first real-data run: file-type sniffing, IOM snake_case headers, FAO
query-string file names, and the past-maximum forecast cap."""
import numpy as np
import pandas as pd

from mews.config import load_config
from mews.data import harmonise as h
from mews.models.core import Capped, build_model


def test_iom_file_without_suffix_and_snake_case(tmp_path):
    (tmp_path / "pub").write_text(
        "web_id,reported_date,total_dead_and_missing,migration_route\n"
        "a,2016-03-04,5,Central Mediterranean\nb,2016-03-20,2,Central Mediterranean\n", encoding="utf-8")
    q = h.Quality()
    d = h.parse_iom(tmp_path, load_config(), q)
    cm = d[d.corridor == "CENTRAL_MED"]
    assert cm.dead_missing.sum() == 7
    assert not [i for i in q.issues if i["message"] == "no usable file"]


def test_fao_query_string_name(tmp_path):
    (tmp_path / "food_price_indices_data.csv?sfvrsn=1&amp;download=true").write_text(
        "FAO Food Price Index,,\n2014-2016=100,,\nDate,Food Price Index,Meat\n,,\n2015-01,100.1,99\n", encoding="latin-1")
    f = h.parse_fao(tmp_path, h.Quality())
    assert len(f) == 1 and abs(f.food_price_index.iloc[0] - 100.1) < 1e-9


class _Runaway:
    name, q, info = "runaway", np.array([0.1, 0.5, 0.9]), {}

    def fit(self, d, panel=None, origin=None):
        return self

    def predict(self, d):
        return np.tile([1e6, 1e7, 1e8], (len(d), 1))


def test_cap_uses_only_past_maximum():
    panel = pd.DataFrame({"corridor": "X", "month": pd.date_range("2015-01-01", periods=24, freq="MS"),
                          "crossings": [100.0] * 12 + [10_000.0] * 12})  # the big months are after the origin
    m = Capped(_Runaway(), 3).fit(None, panel, pd.Timestamp("2015-12-01"))
    Q = m.predict(pd.DataFrame({"corridor": ["X", "X"]}))
    assert np.all(Q <= 300) and m.info["n_capped"] == 2


def test_build_model_wraps_ensemble_members():
    m = build_model("ensemble", load_config(), 0)
    assert isinstance(m, Capped) and all(isinstance(x, Capped) for x in m.inner.members)


def _cbp_csv(path, rows):
    pd.DataFrame(rows, columns=["Fiscal Year", "Month (abbv)", "Component", "Encounter Count"]).to_csv(path, index=False)


def test_cbp_overlapping_files_not_double_counted(tmp_path):
    # two releases cover the same month; the newer one must win, and nothing is summed across files
    _cbp_csv(tmp_path / "sbo-encounters-fy19-fy22.csv", [["2019", "OCT", "U.S. Border Patrol", 100],
                                                         ["2019", "OCT", "U.S. Border Patrol", 100],
                                                         ["2019", "OCT", "Office of Field Operations", 50]])
    _cbp_csv(tmp_path / "sbo-encounters-fy20-fy23.csv", [["2019", "OCT", "U.S. Border Patrol", 205]])
    out = h.parse_cbp(tmp_path, h.Quality())
    assert len(out) == 1 and out.crossings.iloc[0] == 205


def test_cbp_vintage_order():
    names = ["sbo-encounters-fy23-fy26-aug.csv", "sbo-encounters-fy22-fy25.csv", "sbo-encounters-fy23-fy26-oct.csv"]
    assert sorted(names, key=h._cbp_vintage) == ["sbo-encounters-fy22-fy25.csv", "sbo-encounters-fy23-fy26-oct.csv",
                                                 "sbo-encounters-fy23-fy26-aug.csv"]


def test_open_meteo_overload_json_is_retried(monkeypatch):
    from mews.data import http

    class R:
        def __init__(self, code, text):
            self.status_code, self.text, self.url, self.headers = code, text, "u", {}

    answers = iter([R(200, '{"error":true,"reason":"The service is overloaded"}'), R(200, '{"daily": {}}')])
    monkeypatch.setattr(http.requests, "get", lambda *a, **k: next(answers))
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    assert http.get("u", retries=2).text == '{"daily": {}}'


def test_weather_falls_back_to_one_source(monkeypatch, tmp_path):
    from mews.data import sources

    def boom(*a, **k):
        raise sources.FetchError("overloaded")

    def nasa(cfg, lat, lon, start, end):
        return {"source": "NASA POWER (MERRA-2 reanalysis)", "daily": {"time": ["2014-01-01"],
                "wind_speed_10m_max": [10.0], "wind_gusts_10m_max": [None], "temperature_2m_max": [5.0],
                "precipitation_sum": [0.0]}}

    monkeypatch.setattr(sources, "_open_meteo_point", boom)
    monkeypatch.setattr(sources, "_nasa_power_point", nasa)
    cfg = load_config()
    sources.fetch_weather(cfg, tmp_path)
    w = h.parse_weather(tmp_path, h.Quality())
    n_points = sum(len(c["weather_points"]) for c in cfg["corridors"].values())
    assert len([p for p in tmp_path.glob("*.json") if p.name != "weather_source.json"]) == n_points
    assert set(w.corridor) == set(cfg["corridors"]) and w.calm_share.eq(1.0).all()


def test_cap_accepts_design_only_fit():
    d = pd.DataFrame({"corridor": ["X"] * 3, "y": [10.0, 20.0, 30.0]})
    m = Capped(_Runaway(), 3).fit(d)
    assert np.all(m.predict(d) <= 90)
