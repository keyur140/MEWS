# Data card: overstay strand

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

1. Find the US DHS "Entry/Exit Overstay Report" PDFs for each fiscal year (DHS website, Office of Homeland Security Statistics).
2. Paste their PDF links into `sources.dhs_overstay_reports` in `config/config.yaml`.
3. `python -m mews fetch --only overstay` downloads and freezes them; the run parses country tables
   (country, expected departures, suspected in-country overstays, rates).
4. Check `tables/overstay_*` in the run folder: automated PDF parsing can miss rows.

UK: exit-check statistics have not been published since 2020. To include UK figures, add a CSV at
`data/manual/overstay/overstay_rates.csv` with columns
`fiscal_year,country,visa_group,expected_departures,in_country_overstays,in_country_rate_pct`.
