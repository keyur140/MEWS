# Data cards

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

Every source is public and free. Every file is saved into a dated snapshot under `data/raw/<UTC time>/`
and fingerprinted with SHA-256 (`SHA256SUMS`). If a live download fails, put the file you downloaded by
hand into `data/manual/<source>/` and run `python -m mews fetch` again; the fetch log records it as `manual`.

Licence notes are the author's reading at the time of writing. **Check each source's current terms before
redistributing raw files** (rows marked "verify").

| Source id | Publisher | What we use | Unit and period | Known limits | Terms (verify before redistribution) |
| --- | --- | --- | --- | --- | --- |
| `uk_small_boats` | UK Home Office (gov.uk) | People detected crossing the Channel in small boats; irregular-migration detailed dataset | daily/monthly, 2018 onward | Detections, not all crossings; revisions between releases | Open Government Licence v3.0 |
| `frontex` | Frontex | Monthly detections of illegal border crossings by route | monthly, 2009 onward | Detections; the same person can be counted more than once; routes defined by Frontex | Reuse with acknowledgement (verify) |
| `cbp` | US Customs and Border Protection | Southwest land border: U.S. Border Patrol encounters (open CSVs, FY2019 onward; newest release per month) joined to the official USBP monthly apprehensions table FY2000-FY2019 (PDF) before October 2018 | monthly, October 1999 onward | Encounters/apprehensions, not unique people; ports of entry excluded; policy changes (Title 42) alter counting; the two sources match exactly for Oct-Dec 2018 | US government work, public domain |
| `iom_missing_migrants` | IOM Missing Migrants Project (HDX) | Dead and missing by migration route and date | incident records, aggregated to route-month on load | Undercount; only recorded incidents; aggregated immediately, never shown per incident | See HDX dataset page (verify) |
| `weather` | Open-Meteo historical archive (ERA5-based); backup NASA POWER (MERRA-2), used for ALL points if Open-Meteo fails for any | Daily max wind, gusts (Open-Meteo only), max temperature, precipitation at departure points | daily, 2009 onward | Point values stand for a whole route; NASA POWER is coarser (about 0.5 degrees) and has no gusts; the source used is in `weather_source.json` | Open-Meteo CC BY 4.0; NASA POWER free and open (cite NASA LaRC POWER) |
| `world_bank` | World Bank WDI and WGI | GDP per person growth, unemployment, inflation, population, political stability, rule of law | annual | Published with a lag; we use year Y only from July of Y + 1 | CC BY 4.0 |
| `eurostat` | Eurostat `migr_asyappctzm`, `migr_resfirst` | First-time asylum applicants by citizenship and destination (used for the origin-to-destination outlooks and the early-warning ranking, H5); first residence permits | monthly / annual | EU+ only; UK not included after 2020; published about two months after the month ends, so a warning arrives about two months after its decision month | Reuse with acknowledgement (Commission Decision 2011/833/EU) |
| `unhcr` | UNHCR Refugee Data Finder API | Asylum applications in the UK by origin | annual | Annual only | CC BY 4.0 (verify) |
| `ucdp` | Uppsala Conflict Data Program, GED and candidate releases | Conflict fatalities by country and month | event data aggregated to country-month | Candidate data revised later; country names mapped to ISO3 (unmapped names logged) | CC BY 4.0 (verify) |
| `fao` | FAO Food Price Index | Global food prices | monthly | Global, not country level | CC BY-NC-SA 3.0 IGO (verify) |
| `overstay` | US DHS Entry/Exit Overstay Reports | Suspected in-country overstay rates by country | annual, by fiscal year | All yearly reports found on the DHS report page are downloaded; every country table is read and checked against the TOTAL row printed under it (`tables/overstay_parse_check.json`); the FY2017 report is a scanned image, so its tables come from the FY2018 report appendix; exploratory runs use fiscal years before 2019 only; UK exit-check statistics unpublished since 2020 (manual only) | US government work, public domain |

## Privacy

No source used contains names or personal identifiers in the form we keep it. IOM incident records are
summed to route-month totals as soon as they are read. MEWS stores and shows totals only.

## Quality log

Each run writes `tables/data_quality.json`: rows, first and last month, missing values and missing months per
series, and every parsing issue. Reports show this section so readers can judge coverage.
