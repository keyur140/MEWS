# Changelog

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)

## December practice issue on OSF, all benchmarks in one place (2026-12-15)

- The December 2026 practice issue (never counted), sealed by the monthly routine, is registered on OSF:
  https://osf.io/hzkad (record in `live/practice/2026-12_osf_registration.json`).
- `BENCHMARKS.md`: every model against the benchmark on every route and horizon, for study 1 (registered test and
  practice years, forecasts and early-warning list) and study 2 (development back-test, 8 models, 10 routes). Made by
  `tools/benchmarks_table.py` from the result tables; a test fails if it is out of date.
- `live-monthly.yml`: the Pages deploy is retried once (GitHub answered "Fetching artifact metadata failed" in the
  December run; the issue itself was sealed, released and committed).
- The ledger on the page links each issue's OSF registration; `tools/build_site.py --refresh-ledger` re-reads the
  sealed issues into the existing page without touching anything else. The practice report carries its OSF link.
- `release-study1-results.yml`: the release is tagged on the tip of main (no `--target`).
- The live page link (https://keyur140.github.io/MEWS/) is now written into every issue's report, GitHub release
  notes and OSF registration, into `live/LIVE_RESULTS.md`, `OSF_REGISTRATION.md` and `CITATION.cff`. The ledger opens
  with a line that names the newest issue and when the next one appears, and marks the newest issue.
- Both live pages (six routes and worldwide): new part "Last time and now" (the last issue's 3-month forecast against
  the new one, months forecast by two issues side by side, and every checked forecast next to the real number with
  hit or miss), drawn from the sealed issues. Each monthly report carries the same comparison
  (`tools/issue_report.py`), with the error of the simple guess next to the model's.
- Check of 17 December 2026: the README's registered-results block is exactly what `tools/readme_results.py` makes
  from the run files (now a test; the tool also writes the BENCHMARKS.md link); the practice issue's DOI
  (10.17605/OSF.IO/HZKAD) is in the README and OSF_REGISTRATION.md.
- Study-1 and study-2 code fingerprints unchanged. 81 tests.

## Study 2 registered (2026-12-15), study-1 code still 0.2.5

Study 2 (one worldwide model, 10 routes, prospective test on the 12 monthly issues of 2027) was frozen and registered
on OSF on 15 December 2026 at 11:21 UTC: https://osf.io/4th9d (DOI 10.17605/OSF.IO/4TH9D). `global/config/study2_lock.yaml` holds the link,
the fingerprint, the scored issues and the scored routes.
The study-1 code fingerprint is unchanged (`e4c76cb1...1659`); everything below is in `global/`, `tools/`, the
workflows and the documents.

- **Plan:** `global/prereg/preregistration_study2.md` version 1.0. Study-2 code fingerprint
  `7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a` (`global/prereg/FINGERPRINT_study2.txt`; a test fails if a fingerprinted
  file changes; `tools/freeze_study2.py`).
- **Models** (`global/mews_global/study2.py`): seasonal naive benchmark, the worldwide model `g_flat` (main), with
  signals, by region, worldwide plus region, and each route alone. Settings in `global/config/study2.yaml`.
- **Tests** (`global/mews_global/gtests.py`): G1 alone at 5%; G2 to G5 one Holm family; G4 on all 10 routes; G5 as a
  one-sided test above 70% with the 80% aim always reported (the author's choices of 15 December 2026).
- **Data** (`global/run_study2.py`): official monthly series for 10 routes (new parsers for Mexico and Panama check
  the printed totals), sealed snapshots, complete months only.
- **Live routine** (`global/live_global.py`, `.github/workflows/live-global-monthly.yml`): sealed monthly issues,
  each inside its own month and only once, scoring 3 months later with the first official numbers, ledger, and the
  registered test (`test`, with `--interim` for labelled previews). Does nothing until the lock file holds the OSF
  link and the matching fingerprint. A month before the first scored issue (December 2026) is sealed as a practice
  issue, never counted.
- **Practice results** on all years, at 1, 3, 6 and 12 months: `global/results/dev_all_years_20261215/` with a
  colour report (`tools/study2_dev_report.py`).
- `tools/osf_prereg_study2.py` builds the OSF draft from the plan (it never submits).
- **Live page of the worldwide routes:** https://keyur140.github.io/MEWS/global/ (`tools/build_site_global.py`, `tools/site_global_template.html`; Easy and
  Expert views; Now cards with the official numbers and the sealed forecast, track record, ledger, the 12 issues of the
  test, proof). Built only from the sealed public files, rebuilt and deployed by the monthly routine, linked from the
  main page. Test added.
- **OSF record of every study-2 issue** (the author's choice): the monthly routine registers each sealed issue on OSF
  as its own public registration (`tools/osf_register_issue.py --study2`), starting with the December practice issue.
- **December 2026 practice issue** of study 2 sealed by the GitHub routine (15 December, 17:05 UTC; 10 routes, 400
  forecast rows) and registered on OSF: https://osf.io/728kb. It is on the worldwide live page.
- `docs/LIVE_PROTOCOL.md`, `REPRODUCE.md`, `docs/deviations.md` and the wiki quick start now cover study 2.
- README, wiki, `READINESS.md`, `OSF_REGISTRATION.md` and `global/DESIGN.md` brought up to date. 76 tests. Issues 31 to 36 added.

## Registered results and live routine (2026-12-15), code still 0.2.5

The registered code is unchanged (fingerprint `e4c76cb1...1659`); everything below is in `tools/`, the workflows,
the documents and the results.

- **Registered test done:** run `20261215T004757Z_confirmatory` on the frozen snapshot with both local AI models
  (Ollama 0.40.22); 14 integrity checks, 13 passed, 0 failed, 1 not applicable. H1 and H4 supported; H2, H3 and H5
  not. Results in `results/confirmatory_20261215/` (tables, figures, run reports, `COPIED_FROM_RUN.txt`), a colour
  easy-language report (`report/MEWS_registered_results_report.pdf`), the README and the live page. The run was
  started three times because the cloud machine paused twice (issue 26, `docs/deviations.md`).
- `config/prereg_lock.yaml`: `confirmatory_run` and its output fingerprint.
- New tools: `tools/collect_results.py` (copies the public files of a run; source-data tables stay in the run zip),
  `tools/confirmatory_report.py` (colour report), `tools/issue_report.py` (plain-language report of each sealed
  issue), `tools/osf_register_issue.py` (each sealed issue as its own OSF registration, never twice).
- Live routine (`.github/workflows/live-monthly.yml`) brought up to the lab's EARLY-ACT routine: restores issues
  from releases, `tools/live_issue.py plan` (practice issue in December 2026, counted issues from January 2027,
  issue 27), OpenTimestamps, a release and an OSF registration per issue, a report per issue, scoring on retry days.
- Sealing check fixed for routes with different newest months (issue 28).
- Live page: registered results with specific details, the sealed issue under "Now" (`--now-issue`), mobile layout
  of the answers; six registered routes only until study 2 is registered.
- 3 new tests (first live month, routes with different newest months, monthly plan); 65 in all with the global tests. Issues 26 to 28 added.
- Check made after the run (issue 29): the frozen UK file stops on 30 October 2026, so the last UK month had 30
  of 31 days. `tools/sensitivity_uk_oct2026.py` first reproduces the 12 registered tests exactly, then re-scores
  with the full month: every test decision and every verdict is the same
  (`results/confirmatory_20261215/sensitivity_uk_oct2026.md`). Issue 30 (open): incomplete newest months in
  live downloads, found in the December rehearsal.
- **Complete months only** (issue 30, the author's rule, chosen 15 December 2026 before the first counted issue): a live
  issue leaves out a route's newest month while the UK daily file does not reach its last day, or while it shows 0 after
  12 months above 0 (not reported yet). Listed in each issue (`months_left_out`), its report and the page; the same
  rule applies to scoring. In `tools/live_issue.py`; registered code unchanged. 2 new tests.
- **Results registered on OSF:** https://osf.io/qrdeg (DOI 10.17605/OSF.IO/QRDEG), 15 files, each SHA-256 checked
  on OSF. New `.github/workflows/release-study1-results.yml` copies them to GitHub (the data snapshot to release
  v0.2.5; every file to the new release `study1-results`), downloading each from OSF and checking its SHA-256.
  Linked from the README (badge, results note, how to cite), `OSF_REGISTRATION.md`, `CITATION.cff` and the live
  page (`tools/build_site.py --results-osf/--results-doi`, also used by the monthly routine).

## 0.2.5 (2026-12-14)

The version prepared for OSF registration. No change to the method, the models or any test.

- `config/policy_events.yaml`: each of the five policy dates now has its official source and a checked date.
  No date, route or end date changed. The COVID-19 closure end (June 2021) is marked as an approximate,
  declared choice. This changes the code fingerprint.
- Final exploratory run repeated in full on this code and the frozen snapshot, with both local AI models.
- Preregistration: section 3.2 holds the real fingerprints; section 5.10 (live monthly forecasts, descriptive)
  and the 0.2.5 paragraph in 6.5 added.
- Live stage: `tools/live_issue.py` (seal a month, vintage-rule scoring, seal check, readiness check),
  `docs/LIVE_PROTOCOL.md`, `.github/workflows/live-monthly.yml` (does nothing until the study is registered
  and the registered test has been run).
- Public track record: `tools/build_site.py` and `tools/site_template.html` build one page (Easy and Expert
  views) with every route, month and year; `site/`; `.github/workflows/pages.yml`.
- README: banner, badges, diagrams, engine table, benchmark tables written from the run files by
  `tools/readme_results.py`.
- Lab-standard files: `OSF_REGISTRATION.md`, `.zenodo.json`, `.github/workflows/tests.yml`, `scorecard.yml`.
- 4 new tests (`tests/test_live_site.py`); 57 in all.
- Issues 23 to 25 added.

## Global extension 0.3.0 (2026-12-14), alongside 0.2.4

- `mews_global/guard.py` + `global/apply_guard.py`: honest-range rule (stretches ranges that were too
  narrow, using only outcomes already known). A skill gate was tested and not adopted. 3 new tests.
- Preregistration section 3.2 filled with the real data, code and AI-model fingerprints (study 1).
  Method text unchanged. `config/prereg_lock.yaml` stays empty until OSF gives the registration link.
- READINESS.md: what is ready for OSF and GitHub and what the author still has to do.
- Issues 21-22 added to the issues log.

## Global extension 0.2.0 (2026-12-14), alongside 0.2.4

- `global/run_global_exploratory.py`: 2014-2018 exploratory run on 9 routes (the 6 preregistered plus
  Atlantic/Canaries, EU eastern land border, Mexico). It changes the configuration in memory only.
- `mews_global/parsers.py`: Mexico UPM table 3.1.1 (months must sum to the printed total; locked years
  are never read). Reading the old .xls files needs `python-calamine` (global extension only).
- Darién moved to tier B (monthly data only from 2020); issues 19-20.

## Global extension 0.1.0 (2026-12-14), alongside 0.2.4

Development of study 2 (worldwide); the preregistered 6-route study, its code fingerprint and its
results are unchanged.

- `global/config/routes.yaml`: 18 routes with study areas, origins, data tier (A/B/C) and neighbours.
- `global/config/sources.yaml`: a source chain with backups and a manual last resort for every strand;
  `mews_global/chain.py` switches automatically, logs every attempt and marks series breaks.
- `global/config/policy_shocks.yaml`: 17 dated shocks with sources (dates still to be checked).
- `mews_global/spillover.py` and `shocks.py`: neighbour-route and policy-shock features, leak-tested.
- `python -m mews_global probe`: source health check (2026-12-14: 21 of 24 open sources answered; the 3 that did not (Spain interior ministry, GDELT, Open-Meteo) each have a working backup).
- COMMERCIAL.md: commercial licences forbid push-backs, border militarisation and targeting people.
- 10 new tests (`global/tests`).

## 0.2.4 (2026-12-10)

Reproducibility metadata kept inside the repository; method and results unchanged.

- REPRODUCE.md: exact commands, Python and package versions, frozen seed, AI settings, open-weight model
  names and Ollama digests, and the published data and run fingerprints.
- NOTICE.md: copyright, licences, third-party data and software.
- MANIFEST.sha256 and `tools/make_manifest.py`: SHA-256 of every file plus the code fingerprint;
  `--check` verifies a copy.

## 0.2.3 (2026-12-03)

Branding and licence only; the method, models, tests and results are identical to 0.2.2.

- MEWS is now an official project of KP26 Research Lab (London, UK). Author affiliations: Department of
  Computer Science, Brunel University London (MSc AI student) and KP26 Research Lab; lab contact email added.
  "Conducted independently; not an official Brunel University London project." is kept everywhere.
- Code licence changed from MIT to GNU AGPL-3.0-only (official GNU text), with a separate commercial licence
  for closed-source or enterprise use (COMMERCIAL.md). Versions 0.2.2 and earlier stay MIT. Data, reports,
  preregistration and paper stay CC BY 4.0.
- README header, CITATION.cff, pyproject, SPDX lines in every source file and report footers updated. Because
  the source-file headers changed, the code fingerprint changes; `tools/compare_code_ignoring_headers.py`
  shows the code is otherwise identical to 0.2.2.

## 0.2.2 (2026-11-25)

The three items left open after the first real-data run (details in ISSUES.md).

- US overstay links: the fetcher now reads the DHS Entry/Exit Overstay Report page and downloads every yearly
  report linked there (FY2015-FY2025 on 2026-11-25), plus any fixed URLs in the config (issue 9).
- Overstay table reader rebuilt: the fiscal year and visa group come from each table title (reports reprint the
  previous year in an appendix, which also recovers FY2017, whose own report is a scanned image); footnote
  numbers after country names, dashes for zero, Canada/Mexico sub-groups and names wrapped over two lines are
  handled; each table is checked against the TOTAL row DHS printed under it (`tables/overstay_parse_check.json`).
- Exploratory runs keep overstay fiscal years before the holdout year only (the lock now covers this strand too;
  logged in `logs/audit.jsonl`).
- `python -m mews run --cap-multiple N` runs the safety-cap sensitivity check at any level (issue 16).
- Local AI test (H5) run on CPU in the cloud test machine with Ollama (issue 10). Neither model improved the
  ranking on 2014-2018 (H5 not supported in this preview); the small Qwen model often gave invalid lists (issue 18).
- AI calls: a server error is retried up to 3 times and logged; the AI server keeps one model in memory at a time
  (the first AI run ran out of memory; issue 17).
- 10x-cap sensitivity run: H2, H3 and H4 decisions unchanged; H1 Central Mediterranean is not significant at 10x
  (report section 6c; issue 16).
- Exploratory report: sections 6c (looser cap), 7a (local AI test) and 7d (US overstays); `--loose <run>`; runs
  on snapshots that differ only in the overstay reports are accepted as the same input (checked file by file).
- 4 new tests (40 in total).

## 0.2.1 (2026-11-02)

First run on real open data (exploratory stage, 2014-2018 only). Fixes for what it exposed; details in ISSUES.md.

- IOM deaths file read by content (no file type) and with snake_case headers; FAO file name cleaned (issues 1-2).
- Safety cap chosen by the author: no forecast above 3x the highest month seen so far on that route, applied
  to every model before averaging, counted and logged (`forecast_cap_multiple` in config; issue 3).
- Weather download rebuilt: yearly requests, 8 retries with backoff and Retry-After, resumable year files, and a
  NASA POWER backup used for ALL points if Open-Meteo fails for any point (one source; issue 4).
- `python -m mews fetch --only <source> --into <snapshot>` adds sources to an existing snapshot and re-fingerprints it.
- H3 is "not testable" when weather is missing, instead of a false pass (issue 5).
- CBP: each month from the newest overlapping file only (was summed across files); U.S. Border Patrol only; older
  official USBP monthly series FY2000-FY2019 (PDF) joined before October 2018, with month-sum checks (issues 6-7).
- Exploratory easy-language report (`tools/exploratory_report.py`): model vs real data at 1, 3, 6, 12 and 24
  months ahead, data-sources table, safety-cap count, and the issues log.
- Weather "normal for this month" feature now uses earlier years only (the future-data guard caught the old fixed
  2009-2013 average once real weather was loaded; issue 12).
- H4 negative binomial fit starts from the Poisson solution; non-converged fits are rejected (the verification
  layer caught a diverged BFGS fit on real data; issue 14).
- ISSUES.md, `docs/issues_log.yaml` and `tools/issues_md.py` added; 9 new tests (36 in total).

## 0.2.0 (2026-10-29)

- Guardrails adopted from the author's earlier project: a runtime future-data audit in every run (the run stops
  if any feature changes when future values change), an audit trail of every fallback and failure
  (`logs/audit.jsonl`), and deterministic settings throughout.
- Model ladder: climatology floor and quantile regression forest added to the forecasting backtest.
- Early-warning ranking of origin-to-destination pairs with a full ladder: random, classic, logistic regression,
  random forest, self-tuned gradient boosting (nested per-year tuning on past data), and a name-blinded local AI
  re-rank (Qwen2.5 7B and Llama 3.1 8B through Ollama, temperature 0, pinned model digests, answers validated,
  one retry, logged fallback).
- New confirmatory hypothesis H5 (two tests) in the same Holm family: 12 tests in total.
- Number checker for every AI-written summary (retry once, then a template built from the facts).
- Triple verification in every run (`verification.json`) and `python -m mews verify-run` for finished runs.
- Forecastable horizon per route with bootstrap intervals; robustness variants now cover H5.
- Dashboard pages "Early-warning ranking" and "Verification and audit"; 14 new tests.

## 0.1.0 (2026-10-29)

- First complete version: 11 open data sources with SHA-256 snapshots, six routes, seven forecasting models
  plus a Bayesian hierarchical model, rolling-origin evaluation, four co-primary preregistered hypotheses with
  Holm correction, Model Confidence Set, conformalized intervals, PIT calibration, robustness and seed checks,
  scenarios, origin-to-destination outlooks, overstay nowcasts, root-cause briefs, HTML/PDF reports, run
  manifests, Streamlit dashboard, OSF preregistration draft, paper draft and impact PDF.
- Tested end to end on SYNTHETIC data only. Live downloads were not tested in the build environment
  (its network blocks the data hosts), so the first real `fetch` should be checked against `fetch_log.json`.
