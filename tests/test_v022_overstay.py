# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""v0.2.2 tests: DHS overstay table reader (rows, titles, wrapped names) and coverage check."""
import pandas as pd

from mews import overstay


def test_row_footnote_and_dash():
    r = overstay.ROW.match("Australia23 1,362,199 980 6,583 7,563 0.56% 0.48%")
    assert r and r.group(1) == "Australia" and overstay._num(r.group(4)) == 6583
    r = overstay.ROW.match("Andorra 1,308 - 9 9 0.69% 0.69%")
    assert r and overstay._num(r.group(3)) == 0
    r = overstay.ROW.match("Canada (B1/B2) 9,165,203 5,059 83,056 88,115 0.96% 0.91%")
    assert r and r.group(1) == "Canada (B1/B2)"
    r = overstay.ROW.match("Côte d'Ivoire 10,000 10 100 110 1.10% 1.00%")
    assert r and r.group(1) == "Côte d'Ivoire"


def test_title_and_group():
    t = overstay.TITLE.search("FY 2016 Overstay rates for nonimmigrants admitted to the United States")
    assert t and t.group(1) == "2016"
    assert overstay._group("for non-VWP Countries (excluding Canada, Mexico, and Students)") == "B1/B2 non-VWP"
    assert overstay._group("students and exchange visitors (F, M, J)") == "F/M/J students and exchange"
    assert overstay._group("(WB/WT/B-1/B-2) via air and sea POEs for VWP Countries") == "WB/WT/B1/B2 VWP"
    assert overstay._group("Canadian and Mexican nonimmigrants") == "Canada/Mexico"


def test_clean_names():
    rows = [{"fiscal_year": y, "country": c, "visa_group": "B1/B2 non-VWP", "expected_departures": 1,
             "in_country_overstays": 0, "in_country_rate_pct": 0.0, "source_file": "x"}
            for y in (2015, 2016, 2017) for c in ("Trinidad and Tobago", "Kosovo")]
    rows += [dict(rows[0], fiscal_year=2018, country="Trinidad and"), dict(rows[0], country="and the"),
             dict(rows[0], country="Grand Total"), dict(rows[0], country="Canada (F, M, J)", visa_group="Canada/Mexico")]
    d = overstay._clean_names(pd.DataFrame(rows))
    assert "Trinidad and" not in set(d.country) and (d.country == "Trinidad and Tobago").sum() == 4
    assert "Kosovo" in set(d.country) and "and the" not in set(d.country) and "Grand Total" not in set(d.country)
    assert ((d.country == "Canada") & (d.visa_group == "Canada/Mexico F, M, J")).sum() == 1


def test_coverage():
    d = pd.DataFrame([{"fiscal_year": 2018, "visa_group": "g", "expected_departures": 99, "in_country_overstays": 9}])
    t = pd.DataFrame([{"fiscal_year": 2018, "visa_group": "g", "source_file": "x",
                       "printed_expected_departures": 100, "printed_in_country_overstays": 10}])
    c = overstay.table_coverage(d, t)[0]
    assert c["share_departures"] == 0.99 and c["share_overstays"] == 0.9
