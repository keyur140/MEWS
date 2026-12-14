# Preregistration edits for v0.2.1 (approved by the author on 2026-11-02 and applied)

Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
Conducted independently; not an official Brunel University London project.

The first real-data exploratory run (2014-2018 only) changed the method in the ways below (see ISSUES.md).
The preregistration must describe the method that will be run, so these edits are needed before OSF submission.

## 3.1 Sources
Replace "US CBP southwest land border encounters" with:
> US CBP southwest land border encounters (U.S. Border Patrol only; each month taken from the newest release that covers it), joined before October 2018 to the official U.S. Border Patrol monthly apprehensions series FY2000-FY2019 (CBP PDF; each year's months must sum to the printed total)

Replace "Open-Meteo historical weather (ERA5-based)" with:
> Open-Meteo historical weather (ERA5-based); if Open-Meteo fails for any point after all retries, NASA POWER (MERRA-2) is used for all points, so one weather source is used for the whole study. The source used is recorded in weather_source.json and reported.

## 3.3 Routes
Add:
> The UK series starts in 2018, so the UK route has 12 development months; its results come from the confirmatory period only. US numbers are U.S. Border Patrol apprehensions/encounters (ports of entry excluded).

## 4 Features
Replace "the target month's climatology (from 2009 to 2013 only)" with:
> the target month's climatology (mean of the same calendar month over years observed by the forecast origin only)

## 5.2 Models
Add:
> Safety cap: no forecast quantile of any model may exceed 3 times the highest monthly count observed on that route up to the forecast origin. The cap is applied to each member before the ensemble average. The number of capped forecasts is reported.

## 6.x Deviations and transparency
Add:
> During data checks before registration, the analyst saw one printed line of US Border Patrol monthly totals for fiscal year 2019 (October 2018 to September 2019) in the source PDF. No analysis, tuning or choice used it.
