# Live protocol: sealed monthly forecasts and a public track record

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X  
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

---

> **In easy words: the monthly routine**
> - Once a month the system downloads the newest official numbers and makes forecasts for the next 1 to 24 months.
> - The forecasts are locked with a fingerprint and published **before** the real numbers exist, so nobody, including the author, can change them later.
> - When a month's official number is at least two months old, it is compared with the locked forecast.
> - Every month, every route and every result is shown on one public page, misses included.

## Order of the whole study (this order is fixed)

| Step | What | Status |
|---|---|---|
| 1 | Build and practise on 2014 to 2018 only (2019 onward locked) | done |
| 2 | Register the study plan on OSF | the author's next step |
| 3 | Registered test: one run on the locked years 2019 onward | after step 2 |
| 4 | Live stage: sealed monthly issues and the public track record | starts the month after step 3 |

The live stage is **descriptive**. It is not one of the 12 registered tests and cannot change them. It is
described in the preregistration (section 5.10) so that doing it is not a deviation.

## What is sealed each month

`python tools/live_issue.py issue --month YYYY-MM` runs the registered code, unchanged, on a fresh data
snapshot and writes `live/issues/YYYY-MM/`:

| File | Content |
|---|---|
| `forecasts.csv` | every route, 1, 3, 6, 12 and 24 months ahead: middle forecast and ranges |
| `forecasts_country_pairs.csv` | asylum applications by origin and destination country, 6, 12 and 24 months ahead |
| `early_warning.csv` | which country pairs are flagged as a possible surge |
| `issue_manifest.json` | issue month, run, code fingerprint, data fingerprint, newest data month |
| `SHA256SUMS`, `ISSUE_ROOT.txt` | the seal: SHA-256 of every file, and one fingerprint of the whole issue |

The command refuses to run when: the study is not registered, the registered test has not been run, the
code is not the registered code, the newest data are more than 6 months old, or the month is already
sealed. **A sealed issue is never made again or changed.**

## Publishing the seal (before the month ends)

1. Commit `live/issues/YYYY-MM/` to the public GitHub repository (the commit time is public).
2. Optional and recommended: time-stamp the seal with OpenTimestamps
   (`pip install opentimestamps-client`, then `ots stamp live/issues/YYYY-MM/ISSUE_ROOT.txt`), and upload the
   folder to the OSF project.
3. Rebuild the page: `python tools/build_site.py --out site RUN_DIR ...` and publish `site/` with GitHub Pages
   (workflow `.github/workflows/pages.yml`).

## Checking the forecasts (vintage rule)

> **In easy words:** official numbers are often corrected for a few weeks after they first appear. To be
> fair, each forecast is checked only after waiting two full months, with the first download made after
> that wait, and that first check is kept for ever.

`python tools/live_issue.py score --targets data/processed/<snapshot>/targets.csv --fetched YYYY-MM-DD`

- A forecast for month T is checked only with data fetched on or after the first day of T + 3 months.
- Every seal is re-checked first; a changed issue is not scored.
- The first valid check of a forecast is kept and never replaced.
- Results go to `live/scores/` and the summary to `live/LIVE_RESULTS.md`: forecasts checked, share inside
  the 8-in-10 range, and error compared with the simple benchmark (the same month one year earlier).

## The public page

`tools/build_site.py` builds one self-contained page (`site/index.html`): an Easy and an Expert view, a
chart of forecast against real number for every route and distance ahead, a month-by-month grid for every
year (inside the range, higher, lower), a scoreboard for all routes, the latest outlook, country pairs, and
the fingerprints it was built from. Until the registered test is done it shows the practice years 2014 to
2018 only and says so in a banner; the builder stops if an exploratory run ever contains a locked outcome.

## Safety rules for the live stage

- Monthly totals per route or country pair only. Never individuals, never places where people are.
- A forecast means "get ready", not "it will happen". The track record is always shown beside it.
- Humanitarian early warning only (see `RESPONSIBLE_USE.md`; commercial licences forbid push-backs and
  targeting people, `COMMERCIAL.md`).
- Any problem in a live month is written into `docs/issues_log.yaml` and `docs/deviations.md`; nothing is
  quietly repaired.

## Automated routine on GitHub

> **In easy words:** GitHub does the monthly routine for you, for free. On the 10th of every month (with a
> retry on the 20th) it downloads new data, seals the month's forecasts, checks older forecasts that are old
> enough, rebuilds the public page and commits the record. You get an email if anything fails.

The workflow is `.github/workflows/live-monthly.yml`. It is already in the repository, and it is safe to
leave switched on: its first step asks `python tools/live_issue.py ready`, which says no until (1)
`config/prereg_lock.yaml` holds the OSF registration link, (2) the registered test has been run and its run id
is written there as `confirmatory_run`, and (3) the code is the registered code. Until all three are true the
workflow stops without downloading or forecasting anything, so no forecast for the locked years can be made
by accident.

The local AI step is not part of the live routine: it only re-orders the early-warning list and its models do
not fit a free runner. Live issues keep the order of the boosting step and say so.

**One-time setup (the author):** repository Settings, Pages, Source "GitHub Actions". To check everything
without making an issue: Actions tab, "live-monthly", "Run workflow" with "dry run" ticked (the default).
