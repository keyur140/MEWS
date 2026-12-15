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
| 2 | Register the study plan on OSF | done: https://osf.io/24w5n, 14 Dec 2026 |
| 3 | Registered test: one run on the locked years 2019 onward | done: run `20261215T004757Z_confirmatory`, 15 Dec 2026 |
| 4 | Live stage: sealed monthly issues and the public track record | counted issues from January 2027, the month after step 3; one practice issue in December 2026 (never counted) |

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
| `issue_manifest.json` | issue month, run, code fingerprint, data fingerprint, newest data month of each route, the months left out as not complete yet |
| `SHA256SUMS`, `ISSUE_ROOT.txt` | the seal: SHA-256 of every file, and one fingerprint of the whole issue |

Next to the sealed folder, outside the seal: `ISSUE_ROOT.txt.ots` (OpenTimestamps proof of the seal),
`YYYY-MM_osf_registration.json` (its OSF registration) and the plain-language report `live/reports/live-YYYY-MM.md`
and `.pdf` (`tools/issue_report.py`). A practice issue (`live/practice/YYYY-MM/`, tag `practice-YYYY-MM`) is allowed
only in the month of the registered test; it rehearses the whole routine and is never counted.

### Complete months only (the author's rule, 15 December 2026, issue 30)

> **In easy words:** on the day of the monthly download the newest month of a route can be unfinished: the UK
> publishes day by day, so the current month is only partly counted, and a country can show a month as 0 before it
> has reported. Forecasts made from such a month would be far too low. So a month that is not complete yet is left
> out, and that route's forecasts start from its newest complete month.

Before the registered code reads the data, `tools/live_issue.py` leaves out a route's newest month when

1. the route's numbers are sums of daily rows (UK small boats) and the daily file does not reach the last day of
   that month (a month in progress, or a file that stops before the month's end); or
2. the newest month (or a run of newest months) is exactly 0 while each of the 12 months before it is above 0
   (a month not reported yet; in the download of 15 December 2026, Frontex showed the Western Mediterranean route's
   October 2026 as 0 before Spain had reported).

Nothing else is changed: a zero with another zero among the 12 months before it is kept as published, and so is
any month that is not among a route's newest. Every left-out month is listed in `issue_manifest.json`
(`months_left_out`, with the number as published and the reason), in the issue report and on the page. The same
rule is applied to the numbers used for checking (below), so a forecast is never checked against a month that is
not complete; it is checked at a later run instead. The registered code and its fingerprint are unchanged.

The rule was chosen by the author on 15 December 2026, after the December rehearsal showed both problems and before
the first counted issue (January 2027); it is listed in `docs/deviations.md`. Checked on the frozen snapshot of the
registered test, it would have left out exactly one month: UK October 2026, whose file stops on 30 October (issue 29).

The command refuses to run when: the study is not registered, the registered test has not been run, the
code is not the registered code, the newest data are more than 6 months old, or the month is already
sealed. **A sealed issue is never made again or changed.**

## Publishing the seal (before the month ends)

1. Commit `live/issues/YYYY-MM/` to the public GitHub repository (the commit time is public).
2. Time-stamp the seal with OpenTimestamps (`ots stamp live/issues/YYYY-MM/ISSUE_ROOT.txt`).
3. Keep a copy as the GitHub release `live-YYYY-MM` (zip of the folder, its SHA-256, `ISSUE_ROOT.txt` and the report).
4. Register the folder on OSF as its own public registration (`python tools/osf_register_issue.py live/issues/YYYY-MM`;
   OSF no longer creates projects). The tool first asks OSF whether the same issue is already registered, so an issue
   is never registered twice.
5. Rebuild the page: `python tools/build_site.py --out site RUN_DIR --results-run results/confirmatory_20261215
   --now-issue live/issues/YYYY-MM ...` and publish `site/` with GitHub Pages.

The monthly workflow does all five by itself (below).

## Checking the forecasts (vintage rule)

> **In easy words:** official numbers are often corrected for a few weeks after they first appear. To be
> fair, each forecast is checked only after waiting two full months, with the first download made after
> that wait, and that first check is kept for ever.

`python tools/live_issue.py score --targets data/processed/<snapshot>/targets.csv --fetched YYYY-MM-DD`

- A forecast for month T is checked only with data fetched on or after the first day of T + 3 months.
- Every seal is re-checked first; a changed issue is not scored.
- A month that is not complete yet (rule above) is not used; the forecast is checked at a later run.
- The first valid check of a forecast is kept and never replaced.
- Results go to `live/scores/` and the summary to `live/LIVE_RESULTS.md`: forecasts checked, share inside
  the 8-in-10 range, and error compared with the simple benchmark (the same month one year earlier).

## The public page

`tools/build_site.py` builds one self-contained page (`site/index.html`): an Easy and an Expert view, a
chart of forecast against real number for every route and distance ahead, a month-by-month grid for every
year (inside the range, higher, lower), a scoreboard for all routes, the latest outlook, country pairs, and
the fingerprints it was built from. Until the registered test is done it shows the practice years 2014 to
2018 only and says so in a banner; the builder stops if an exploratory run ever contains a locked outcome.

From the first sealed issue the page also has a **Ledger** (every issue with its seal, its OSF registration and
its forecasts, the newest one marked) and **Last time and now**: (1) the last issue's 3-month forecast next to the
new one for every route, (2) months that an earlier issue and the new issue both forecast, side by side, and
(3) every checked forecast next to the real number, with how far off it was and whether the real number fell inside
the range. These tables are drawn only from the sealed files and the checked scores; they are descriptive and are
not part of any registered test. The worldwide page (`site/global/`) has the same part for the main model, and
each monthly report (`tools/issue_report.py`) carries the same comparison. Page address:
https://keyur140.github.io/MEWS/ (worldwide routes: https://keyur140.github.io/MEWS/global/).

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

The workflow is `.github/workflows/live-monthly.yml`. It restores every issue kept as a release (so no month is
ever made twice, even if a commit failed), re-checks every seal, and asks `python tools/live_issue.py plan --month
YYYY-MM` what to do: nothing until (1) `config/prereg_lock.yaml` holds the OSF registration link, (2) the
registered test has been run and its run id is written there as `confirmatory_run`, and (3) the code is the
registered code; then a practice issue in the month of the registered test (December 2026) and a counted issue in
every month from the next one (January 2027). It then fetches fresh data, seals, time-stamps, writes the report,
keeps the release, registers the issue on OSF, checks old-enough forecasts, rebuilds the page and commits the
public record. No forecast for the locked years can be made by accident.

**OSF registration needs one repository secret.** Settings, Secrets and variables, Actions, New repository
secret: name `OSF_TOKEN`, value a personal access token from https://osf.io/settings/tokens with the scopes
`osf.full_read` and `osf.full_write`. Without it, a counted issue is still sealed, released and committed, and
the run fails at the end so you get an email and can register it by hand before the month ends; a practice
issue only gets a warning.

The local AI step is not part of the live routine: it only re-orders the early-warning list and its models do
not fit a free runner. Live issues keep the order of the boosting step and say so.

**One-time setup (the author):** repository Settings, Pages, Source "GitHub Actions". To check everything
without making an issue: Actions tab, "live-monthly", "Run workflow" with "dry run" ticked (the default).

## Study 2: the worldwide routes (registered 15 December 2026, https://osf.io/4th9d)

> **In easy words:** the 10 worldwide routes have their own registered plan and their own monthly routine. It works
> like the routine above: download, seal, publish at once, check 3 months later. Its 12 issues of 2027 are the
> registered test of study 2; after that the monthly issues simply continue.

The rules are in the registered plan, `global/prereg/preregistration_study2.md` (sections 3.2, 5.1, 5.3, 5.4 and 5.6).
In short:

| Rule | Study 2 |
|---|---|
| Routine | `.github/workflows/live-global-monthly.yml`, on the 11th, 16th, 21st and 26th at 06:00 UTC (one day after the study-1 routine) |
| May it run? | only if `global/config/study2_lock.yaml` holds the OSF link and the running code has the registered fingerprint `7e849673...ab4a` (`python global/live_global.py ready`) |
| Which month | an issue is sealed only inside its own month (UTC) and only once; a missed month stays missed and is reported |
| All routes or some | on the 11th and 16th an issue is sealed only if all 10 scored routes have a fresh forecast; from the 21st it is sealed with the routes available, and the missing ones are listed |
| Complete months only | the same rule as above (unfinished month, UK daily file, newest months shown as 0); months left out are listed in the issue |
| What is sealed | `live/global/issues/YYYY-MM/`: forecasts of all eight models at 1, 3, 6, 12 and 24 months, the manifest (data snapshot and its fingerprint, code fingerprint, routes expected and missing, months left out), `SHA256SUMS` and `ISSUE_ROOT.txt`; committed at once |
| OSF record | each sealed issue is also registered on OSF as its own public registration, linked to the study-2 registration (the author's choice, 15 December 2026; `tools/osf_register_issue.py --study2`; needs the repository secret `OSF_TOKEN`; the record is `live/global/<kind>/YYYY-MM_osf_registration.json`). If OSF reports an archiving error for one, delete that record file and the next run registers it again |
| Download record | for every download the routine keeps `live/global/snapshots/<name>/`: `SHA256SUMS` of the raw files (its SHA-256 is the snapshot fingerprint written into the issue), the download logs, the weather source that answered and the prepare report (issue 36) |
| Practice | a month before the first scored issue (December 2026) goes to `live/global/practice/` and is never counted |
| Scoring | a forecast for month T is scored only with data fetched on or after the first day of T + 3 months; the first score is kept (`live/global/scores.csv`) |
| The test | `python global/live_global.py test`: issues 2027-01 to 2027-12, 3 months ahead, run once on or after 2028-06-01 (`--interim` gives a labelled preview) |
| Public page | https://keyur140.github.io/MEWS/global/ (`tools/build_site_global.py`), rebuilt and deployed by the routine; linked from the main page |
| Ledger | `live/global/LEDGER.csv`: every issue with its seal, and whether the seal still checks |

Commands by hand: `python global/run_study2.py fetch`, `python global/run_study2.py prepare data/raw/SNAPSHOT work/global`,
`python global/live_global.py issue --month YYYY-MM --targets work/global/targets.csv --panel work/global/panel.csv`,
`python global/live_global.py verify`, `python global/live_global.py score --targets work/global/targets.csv --fetched YYYY-MM-DD`,
`python global/live_global.py ledger`, `python tools/build_site_global.py --recent work/global/targets.csv`.
