# Preregistration: An open, multi-route early-warning and policy-scenario system for irregular migration and migrant deaths

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
Contact: kp26.research.lab@gmail.com  
*Conducted independently; not an official Brunel University London project.*

**Template:** OSF Preregistration for secondary data analysis (adapted). Submit at https://osf.io/registries
**Version:** 0.1 draft, 2026-10-29 · Licence: CC BY 4.0

> This document describes methods only. Plain-language impact information is in the README and the impact PDF.

---

## 1. Study information

### 1.1 Title
An open, preregistered multi-route early-warning and policy-scenario system for irregular migration and migrant deaths.

### 1.2 Research questions
- **RQ1.** How accurately can monthly irregular crossings be forecast 1, 3, 6, 12 and 24 months ahead on six routes using only open data?
- **RQ2.** Does training one model on all routes together detect surge months better than route-by-route models?
- **RQ3.** Do sea-weather variables improve short-range forecasts on sea routes but not on land routes?
- **RQ4.** After controlling for weather, season and route, are months with more crossings associated with more recorded deaths and missing?
- **RQ5.** When the origin-to-destination pairs most likely to surge in the next 6 months are ranked, does a local language model that sees only computed facts, with every name hidden, improve on a strong gradient-boosting ranker?

### 1.3 Hypotheses (all five co-primary)
- **H1.** At the 3-month horizon the primary model (equal-weight ensemble of ETS, NB-GLM and pooled LightGBM) has lower expected weighted interval score (WIS) than the seasonal naive benchmark in at least 4 of the 6 routes.
- **H2.** At the 3-month horizon, pooled LightGBM has lower expected Brier score for "target above the surge threshold" than route-by-route LightGBM, averaged across routes.
- **H3.** At the 1-month horizon, the ensemble with weather features has lower expected scaled WIS than the ensemble without them, averaged over the four sea routes; and on the two land routes the relative WIS difference lies within ±5% (equivalence).
- **H4.** The elasticity of monthly dead and missing with respect to monthly crossings is positive, controlling for weather, month of year and route.
- **H5.** For the early-warning ranking of origin-to-destination pairs, re-ranking the top 25 pairs of the self-tuned gradient-boosting ranker (rung B) by a local language model that sees only computed facts, with every country name, code, route, year and month hidden, gives a higher expected NDCG@25 than rung B's own order. Tested separately for Qwen2.5 7B and Llama 3.1 8B (two tests).

The exact test for each hypothesis is listed in `config/hypotheses.yaml`, whose SHA-256 is part of the code fingerprint below.

## 2. Design plan

### 2.1 Study type
Observational, secondary analysis of public aggregate statistics. Fully computational: no human participants, no personal data.

### 2.2 Blinding and the locked period
Model development uses target months 2014-01 to 2018-12 only ("exploratory stage"). Every target value from **2019-01** onward is hidden in code (`apply_holdout`) during development. The confirmatory analysis evaluates forecasts whose target month is 2019-01 or later, up to the last month in the frozen data snapshot.

### 2.3 Prior knowledge of the data
The data are public and the author has seen headline figures in the news and in official releases. The author has not run any model, test or descriptive comparison on the locked period before this registration. Exploratory runs (on 2014 to 2018 targets, and on synthetic data for software testing) are listed in `runs/index.csv` with their hashes.

## 3. Data

### 3.1 Sources
UK Home Office small-boat statistics; Frontex monthly detections; US CBP southwest land border encounters (U.S. Border Patrol only; each month taken from the newest release that covers it), joined before October 2018 to the official U.S. Border Patrol monthly apprehensions series FY2000-FY2019 (CBP PDF; each year's months must sum to the printed total); IOM Missing Migrants Project; Open-Meteo historical weather (ERA5-based); if Open-Meteo fails for any point after all retries, NASA POWER (MERRA-2) is used for all points, so one weather source is used for the whole study (the source used is recorded in `weather_source.json` and reported); World Bank WDI and WGI; UCDP GED; FAO Food Price Index; Eurostat asylum and first-permit statistics; UNHCR asylum applications; US DHS overstay reports. Details and limits: `docs/data_cards/README.md`.

### 3.2 Data freeze and integrity
All data are downloaded once by `python -m mews fetch` into a dated snapshot. Every file is hashed with SHA-256 (`SHA256SUMS`); the snapshot fingerprint is the SHA-256 of that file.

- **Data snapshot fingerprint:** `e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1` (snapshot `20261125T120000Z`)
- **Code and configuration fingerprint:** `e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659` (release 0.2.5; `python -m mews hash-code`)
- **AI model file digests (SHA-256):** Qwen2.5 7B (`qwen2.5:7b`) `sha256:845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`; Llama 3.1 8B (`llama3.1:8b`) `sha256:46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` (run locally with Ollama; `python -m mews llm-check`)

The confirmatory run refuses to start unless the snapshot and code fingerprints and the AI model digests match these values (`check_stage`, `check_llm`).

### 3.3 Routes (units of analysis)
UK English Channel; Central, Eastern and Western Mediterranean; Western Balkans; US southwest land border. Each is a monthly time series of detected crossings (U.S. Border Patrol apprehensions/encounters for the US; ports of entry excluded). The UK series starts in 2018, so the UK route has 12 development months; its results come from the confirmatory period only.

### 3.4 Sample size and power
All months available in the snapshot are used; there is no sampling. With the locked period 2019-01 onward, each route provides about 80 target months (fewer for the UK, where data start in 2018, and the US, where the open series starts in October 2019). The early-warning ranking provides one decision month per month from 2019-01 to six months before the end of the snapshot (about 75). The exploratory run reports the minimum detectable WIS improvement for each H1 test and the minimum detectable NDCG@25 gain for each H5 test by simulation (`tables/power_analysis.json`), at the Bonferroni worst-case level (0.05 / 12).

### 3.5 Stopping rule
None needed: one confirmatory run on the frozen snapshot.

## 4. Variables

### 4.1 Outcomes
Monthly detected crossings per route; monthly recorded dead and missing per route (IOM, aggregated to route-month; months with no record count as zero).

### 4.2 Predictors (all known at the forecast origin)
Lags of the log target (0, 1, 2 months), 3- and 12-month means, 12-month change, seasonal reference value, month-of-year harmonics; conflict fatalities in the route's main origin countries (log, 1-month publication lag); World Bank indicators (year Y used from July of Y + 1); FAO food price index (1-month lag); observed weather in the origin month and the target month's climatology (mean of the same calendar month over years observed by the forecast origin only); policy step indicators (`config/policy_events.yaml`). Origin-country lists per route are fixed in `config/config.yaml`.

### 4.3 Surge definition
A target value above the 90th percentile of that route's series up to the forecast origin (expanding window, at least 24 months).

### 4.4 Early-warning ranking (H5)
Units: origin-to-destination pairs of monthly first-time asylum applications (Eurostat), for the 16 origins and 9 EU destinations in `config/config.yaml`. At each decision month t a pair is eligible if it has at least 24 observed months, an observed value at t and at least 60 applications in the last 12 months; months with fewer than 30 eligible pairs, or with no surging pair, are skipped. Relevance = the number of months t+1 to t+6 above the pair's surge threshold at t (90th percentile of its values up to t); a pair "surges" if relevance is at least 1; at least 4 of the 6 future months must be published. Features (all known at t): recent level against the threshold, 3-month and 12-month change, 36-month level z-score, volatility, months above the threshold in the last year, the destination's share of the origin's applications, the origin's total 3-month growth, the usual seasonal change in the next 6 months (from the three previous years), conflict change and z-score at the origin (1-month lag), and z-scores of inflation, growth per person and political stability (year Y from July of Y + 1).

## 5. Analysis plan

### 5.1 Forecasting design
Direct multi-horizon forecasting with rolling origins and an expanding window. Models are refit every 3 origins using only rows whose target month is on or before the refit origin. ETS is refit at every origin. Seeds are fixed (20261029).

### 5.2 Models
Forecasting ladder: `climatology` (floor), `seasonal_naive`, `ets`, `nb_glm`, `qrf` (quantile regression forest), `lgbm_quantile` (pooled, conformalized), `lgbm_quantile_single`, `ensemble` (primary), `ensemble_no_weather`; `bayes_hnb` for driver inference only. Hyper-parameters are fixed in `config/config.yaml`; no tuning on the locked period. Safety cap: no forecast quantile of any model may exceed 3 times the highest monthly count observed on that route up to the forecast origin (`forecast_cap_multiple`); the cap is applied to each member before the ensemble average, and the number of capped forecasts is reported.

Ranking ladder: R random (mean of 20 seeded orders), A recent level against the threshold, B1 logistic regression, B2 random forest, B LightGBM classifier tuned once per test year by a nested time split that uses only rows whose labels were known before that year (8 settings, fixed grid), C each AI model re-ranking B's top 25. Training rows at decision month t have label windows that ended by t. The AI runs locally (Ollama) at temperature 0 with top_k 1 and a fixed seed, sees random codes and relative facts only, and must return all 25 codes exactly once as JSON (one retry; after a second failure B's order is kept for that month).

### 5.3 Scores
WIS (Bracher et al. 2021) over 4 central intervals plus the median; scaled WIS (WIS divided by the route's mean absolute 12-month difference before 2014, or over its first 36 months when shorter); absolute error of the median; 80% and 95% interval coverage; Brier score for surge exceedance from the interpolated predictive CDF. Ranking: NDCG@25 with linear gain (primary), average precision and precision@10.

### 5.4 Statistical tests
- **H1:** for each route, one-sided Diebold-Mariano test with the Harvey-Leybourne-Newbold correction on WIS differences (ensemble minus seasonal naive) at h = 3; Student-t with n - 1 degrees of freedom; long-run variance with lags up to h - 1 (Bartlett weights if negative).
- **H2:** cross-route mean of Brier score differences per origin, then one-sided DM-HLN.
- **H3 (sea):** cross-route mean of scaled-WIS differences per origin over sea routes, one-sided DM-HLN at h = 1. **H3 (land):** two one-sided tests (TOST) for equivalence of the relative WIS difference within ±5%, HAC variance.
- **H4:** negative binomial regression of dead and missing on log(1 + crossings), standardised weather (calm-day share, mean wind, mean maximum temperature), month and route effects; one-sided null-centred moving-block bootstrap p-value (2,000 resamples, 6-month blocks drawn over calendar months shared by all routes).
- **H5:** for each AI model, one-sided DM-HLN test on the per-decision-month difference in 1 − NDCG@25 (AI re-rank minus rung B), paired by decision month, with long-run variance lags up to h − 1 where h = 6 (the overlap of the 6-month label windows; in exploratory runs, where the AI is asked every k-th month, h = ceil(6 / k)). Months where the AI failed twice count with rung B's order (difference 0).

### 5.5 Multiplicity and inference criteria
All 12 confirmatory tests (6 for H1, 1 for H2, 2 for H3, 1 for H4, 2 for H5) form one family, Holm-Bonferroni corrected at family-wise α = 0.05. Tests that cannot be computed (for example a route with fewer than 10 paired forecasts) are reported as "not testable" and leave the family. Decision rules: H1 supported if at least 4 of 6 route tests are significant; H2 if its test is significant; H3 if both its tests are significant; H4 if its test is significant; H5 is reported per AI model (supported for a model if its test is significant) and as "supported" if at least one is. Effect sizes are reported with 95% moving-block bootstrap intervals.

### 5.6 Data exclusion
None in the primary analysis. Months with a missing target are not scored.

### 5.7 Missing data
Up to 2 missing months are linearly interpolated for ETS only. Missing predictors are left missing (LightGBM) or set to the training mean after standardisation (NB-GLM).

### 5.8 Exploratory and robustness analyses (not confirmatory)
Skill by horizon for all models; Model Confidence Set (Hansen, Lunde and Nason 2011) at 10%; PIT calibration histograms; re-tests without COVID-19 months (March 2020 to June 2021), dropping the first 12 locked months, and with absolute error loss; seed stability of LightGBM; Bayesian hierarchical driver effects with R-hat, effective sample size and divergences; origin-to-destination outlooks at 6, 12 and 24 months with skill; overstay nowcasts; policy scenarios; the full ranking ladder (R, A, B1, B2, B, C) on all three ranking scores; the same robustness variants for H5 (decision months whose window touches the COVID-19 period removed; first 12 decision months dropped); and the forecastable horizon of each route (the longest horizon whose skill has a 95% bootstrap lower bound above zero at that and every shorter horizon).

### 5.9 Guardrails and verification (every run)
1. **No future data.** Besides the unit tests, each run perturbs every input value after three seeded cut-off months (×50 + 7) and checks that no feature at or before the cut-off changes, for the forecasting and the ranking features. The run stops if any feature changes.
2. **Name blinding.** Every AI prompt is scanned for country names, country codes, route words, years and month names before sending; a prompt that fails is not sent.
3. **Determinism.** Fixed seeds, deterministic LightGBM, temperature 0 and top_k 1 for the AI, pinned package versions (`requirements.txt`, `Dockerfile`) and pinned AI model digests.
4. **Audit trail.** Every fallback, failed fit, invalid AI answer, rejected sentence and guard result is written to `logs/audit.jsonl` and counted in the manifest.
5. **Triple verification.** (V1) every number, date and name in generated text is traced to computed facts; (V2) WIS, coverage, skill, every DM and TOST test, the Holm correction, the H4 elasticity and the ranking scores are recomputed by independent routes (pinball identity, statsmodels HAC regression, statsmodels multipletests, a second optimiser, scikit-learn); (V3) one seeded backtest block, one ranking test year, the future-data audit at new cut-offs and one stored AI prompt are executed again and must match. Any failed check is shown on every report page and listed as a deviation; no confirmatory claim is made from a run with a failed check.

### 5.10 Live monthly forecasts after the registered test (descriptive, not confirmatory)
After the confirmatory run, and never before it, the registered code is run unchanged each month on a fresh data snapshot. That month's forecasts (routes at 1, 3, 6, 12 and 24 months; origin-to-destination outlooks) are sealed with SHA-256 (`tools/live_issue.py`: `SHA256SUMS` and `ISSUE_ROOT.txt`) and published in the public repository before the forecast months end; a sealed issue is never re-made or changed. A forecast for month T is scored only with data fetched on or after the first day of T + 3 months, and the first valid score is kept. Results (share inside the 80% range, error relative to the seasonal naive benchmark, misses included) are shown on a public track-record page (`tools/build_site.py`) and in `live/LIVE_RESULTS.md`. The local AI re-ranking step is not used in the live routine (live early-warning lists keep step B's order, and say so). These results are descriptive: they are not part of the 12-test family and cannot change any confirmatory conclusion. Full rules: `docs/LIVE_PROTOCOL.md`. The tools are outside the code fingerprint and only read the outputs of the registered code.

## 6. Other

### 6.1 Ethics
No human participants and no personal data. Outputs are aggregate. See `RESPONSIBLE_USE.md`.

### 6.2 Deviations
Any change after registration is recorded in `docs/deviations.md` and in every confirmatory report.

### 6.3 Conflicts of interest and funding
None. Conducted independently; not an official Brunel University London project.

### 6.4 Materials
Code (AGPL-3.0-only from version 0.2.3; earlier versions MIT), derived data and reports (CC BY 4.0), the frozen snapshot hashes and all run manifests are deposited with this registration.

### 6.5 Changes made before registration, and a disclosure
The method above is version 0.2.1. It differs from 0.2.0 after the exploratory run on 2014-2018 real data (no 2019 or later data used): US data definition and older USBP series, weather backup source, past-only weather climatology, the safety cap, and a corrected start for the H4 model. Each change and its reason is in `ISSUES.md` and `CHANGELOG.md`. Disclosure: during data checks before registration, the analyst saw one printed line of US Border Patrol monthly totals for fiscal year 2019 (October 2018 to September 2019) in the source PDF. No analysis, tuning or choice used it.

**Added in version 0.2.2 (exploratory, 2014-2018 only).**
(a) *Cap sensitivity.* With a looser 10x cap, the H2, H3 and H4 decisions are unchanged. The H1 Central
Mediterranean result (significant at 3x) is not significant at 10x. The 3x cap stays as registered. In the
confirmatory report, the 10x result will be shown next to it as a sensitivity check, without changing any
decision.
(b) *Local AI (H5).* On 2014-2018 neither local model improved the ranking. Qwen2.5 7B often returned invalid
lists. The registered rule applies unchanged: one retry, then keep step B's order, and report the count.
The prompt is not changed.
(c) *US overstays.* All yearly DHS Entry/Exit Overstay Reports are downloaded and read automatically, and
each table is checked against its printed total. Exploratory runs use fiscal years before 2019 only. This strand
stays descriptive and is not one of the 12 tests.
(d) *Robustness.* An AI call that fails with a server error is retried up to 3 times and logged. The answer
cannot change, because temperature is 0 and the seed is fixed.

**Added in version 0.2.5 (no change to the method or to any test).**
(a) *Policy dates.* Each of the five policy events in `config/policy_events.yaml` now carries its official source and the date it was checked (14 December 2026). No date, route or end date changed. The end of the COVID-19 border closures (June 2021) has no single official date and is an approximate, declared choice of the author.
(b) *Live stage.* Section 5.10 was added: sealed monthly forecasts and a public track record after the confirmatory run, descriptive only.
(c) *Final exploratory run.* The exploratory run was repeated in full on the final code (the fingerprint in section 3.2) and the frozen snapshot, with both local AI models.

### 6.6 Use of AI tools
The research questions, hypotheses and design choices are the author's. The code and draft documents were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author. Separately, the system tests two local open AI models (Qwen2.5 7B and Llama 3.1 8B) as one of its components (hypothesis H5).
