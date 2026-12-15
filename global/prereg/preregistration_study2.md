# Preregistration (study 2): one open, prospective early-warning model for irregular migration routes on three continents

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
(1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK  
Contact: kp26.research.lab@gmail.com  
*Conducted independently; not an official Brunel University London project.*

**Template:** OSF Preregistration for secondary data analysis (adapted), prospective forecasting design.
**Version:** 1.0, 2026-12-15 · Licence: CC BY 4.0
**Related registration:** study 1, https://osf.io/24w5n (DOI 10.17605/OSF.IO/24W5N). Study 2 is a separate study with its own data, tests and code fingerprint.

> This document describes methods only. Plain-language impact information is in the README, the wiki and the study-2 report.

---

## 1. Study information

### 1.1 Title
One open, prospective early-warning model for irregular migration routes on three continents (MEWS study 2).

### 1.2 Research questions
- **RQ1.** Do sealed 3-month-ahead forecasts from one model trained on every route with official monthly data beat the simple seasonal guess on future months?
- **RQ2.** Does adding a regional level (Europe, the Americas, Africa-Asia) to one worldwide model improve forecasts?
- **RQ3.** Do signals from neighbouring routes and dated policy changes improve forecasts?
- **RQ4.** Do routes with short official histories forecast better when the model borrows from all routes than from their own history alone?
- **RQ5.** Are the published 80% ranges honest (do they hold about 8 in 10 real numbers)?

### 1.3 Hypotheses
- **G1 (main).** At the 3-month horizon the primary model `g_flat` (one worldwide model) has a lower expected loss than the seasonal naive benchmark, averaged over the scored routes.
- **G2.** At 3 months, the worldwide-plus-region model (`gr_flat`) has a lower expected loss than the worldwide model alone (`g_flat`).
- **G3.** At 3 months, the worldwide model with spillover and policy-shock signals (`g_spill`) has a lower expected loss than without them (`g_flat`).
- **G4.** At 3 months, on the short-history routes (Darién, UK Channel), `g_flat` has a lower expected loss than the route-alone model (`single`).
- **G5.** At 3 months, the share of real numbers inside the 80% ranges of `g_flat` lies between 70% and 90%.

Loss for G1 to G4: log(1 + WIS), defined in section 5.3.

## 2. Design plan

### 2.1 Study type
Observational, secondary analysis of public aggregate statistics; **prospective** forecast evaluation. Fully computational: no human participants, no personal data, monthly route totals only.

### 2.2 Blinding: the future is the hold-out
All development used data that existed before registration. The confirmatory data do not exist yet: they are the official numbers for months after each forecast is sealed. Every month a forecast issue is computed by the registered code, sealed with SHA-256 (`SHA256SUMS` and `ISSUE_ROOT.txt`) and published in the public repository before the months it forecasts. A sealed issue is never re-made or changed (the tool refuses).

### 2.3 Prior knowledge of the data
The author has seen all published data up to the snapshot in section 3.2 and has run the development back-tests in section 6.5 on it, including months 2019 to 2026, after study 1's registered test had been run (study 1's hold-out was therefore not touched before its test). No future month can have been seen.

## 3. Data

### 3.1 Sources (monthly, official, free)
Study-1 sources unchanged (UK Home Office small boats; Frontex detections; US CBP southwest border, U.S. Border Patrol; weather from Open-Meteo with NASA POWER fallback; UCDP, World Bank, FAO), plus:
- **Frontex** "Western African" (Atlantic route to the Canary Islands) and "Eastern Borders" (EU eastern land border) series.
- **Mexico, Unidad de Política Migratoria (UPM), Boletín estadístico, table 3.1.1**: people in an irregular situation presented to (and, from 2021, also channelled by) the migration authority. From 2021 the monthly value is the printed *Subtotal* (presentados + canalizados); each year must sum to the printed total.
- **Panama, Servicio Nacional de Migración**: monthly irregular transit through the Darién (yearly PDFs; monthly values from 2020); each year must sum to the printed total.
Parsers check every table against its printed totals and stop on a mismatch. IOM deaths and US overstays are not used by the study-2 models.

### 3.2 Data, code and integrity
- **Development snapshot:** `20261215T023722Z_study2`, fingerprint `ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8` (SHA-256 of its `SHA256SUMS`).
- **Study-2 code fingerprint:** `f464571a272a2d2902e55cd9945e25fbfa9ecc4ad063e0febe9a25b843a73822` (`python global/live_global.py fingerprint`; per-file hashes in `FINGERPRINT_study2.txt`). It hashes every file in `global/config/` (except the lock file), `global/mews_global/` and `global/*.py`, plus the study-1 code fingerprint (`e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659`), because study 2 runs the study-1 model code.
- After registration, `global/config/study2_lock.yaml` receives the OSF link, this fingerprint, the scored issues and routes. A real (non-practice) issue is refused unless the running code matches the fingerprint.
- Each monthly issue uses a fresh snapshot (`python global/run_study2.py fetch`), itself sealed with SHA-256; its fingerprint and the panel hash are written in the issue manifest.
- **Complete months only** (the author's rule, the same as in study 1's live routine): a month that had not ended when the data were downloaded is dropped; a month of a daily source (UK) is dropped unless the file covers its last day; a route's newest month is dropped if it is exactly 0 after 12 months all above 0 (a country has not reported yet, as seen for Frontex October 2026). Every dropped month is listed in the issue manifest. The same rule applies to the targets used for scoring.

### 3.3 Routes
**Scored routes (10):** UK English Channel; Central, Eastern and Western Mediterranean; Western Balkans; Atlantic route to the Canary Islands; EU eastern land border; US southwest land border; Mexico (irregular presented); Panama, Darién. These are every route with an official monthly crossing series and a tested parser on the date of registration.
**Watch-only routes:** Sahel (Agadez), Gulf of Aden / Yemen, Afghanistan-Iran-Pakistan and other tier-C routes. They have no free official monthly series and are not forecast or scored.

### 3.4 Sample size and power
**Scored issues:** the 12 monthly issues **2027-01 to 2027-12**. Each issue gives at most one 3-month forecast per route, so each test has at most 12 time points (each the mean over routes). In the development back-test, a G1 test on 12 consecutive forecast months passed at 5% in 60% of windows (91% of windows starting 2019 or later). The other tests are weaker with 12 points (G5 passed in 7% to 18% of windows, G2 to G4 in 17% to 64%); a "not supported" result for them is therefore weak evidence of no effect, and this is stated in advance.

### 3.5 Stopping rule and analysis date
No early stopping. The registered analysis is run once, on or after the first day of the sixth month after the last scored issue (**2028-06-01**), when every 3-month target can be scored under the vintage rule (5.3). Interim looks are allowed only as labelled previews (`live_global.py test --interim`) and never change the analysis.

## 4. Variables

### 4.1 Outcome
Monthly detected or registered irregular crossings per route (definitions in 3.1).

### 4.2 Predictors (all known at the forecast origin)
Study-1 features unchanged (lags, rolling means, seasonal reference, harmonics, conflict, economy, food prices, weather, study-1 policy steps). Signals (models `*_spill` only, and inside them only the LightGBM member): changes on neighbouring routes (route graph in `global/config/routes.yaml`) and indicators of dated policy shocks with a 6-month half-life (`global/config/policy_shocks.yaml`, 17 shocks; each date checked against an official or reliable source on 2026-12-14; 3 marked approximate).

**Shocks after registration:** a new shock may be added to the policy-shock file only after it has started, with its official source; the change is listed in `docs/deviations.md`, changes the code fingerprint, and from then on the issues say which fingerprint they used. Only `g_spill` and `reg_spill`/`gr_spill` use shocks; the main model does not.

## 5. Analysis plan

### 5.1 Forecasting design
Each issue: for every route whose newest observed month is at most 6 months older than the newest month of any route, forecasts are made from that newest month at horizons 1, 3, 6 and 12 months (24 months as an outlook, not scored in the test). Models are trained on every row whose target month is already observed. Seed 20261029.

### 5.2 Models (all sealed in every issue)
`seasonal_naive` (benchmark: same month, latest observed year); **`g_flat` (primary)**: the study-1 ensemble of ETS, NB-GLM and pooled LightGBM trained on all routes, 3x past-maximum cap; `g_spill` (the same, LightGBM also sees the signals); `reg_flat`, `reg_spill` (trained only on the route's region; skipped below 60 training rows); `gr_flat` (equal-weight quantile average of `g_flat` and `reg_flat`); `gr_spill`; `single` (route alone). No range widening is applied. Settings are fixed in `global/config/study2.yaml`.

### 5.3 Scores and the vintage rule
WIS over the study-1 quantiles; 80% coverage. A forecast for month T is scored only with data fetched on or after the first day of T + 3 months, and the first valid score is kept for ever (later revisions do not change it). Loss for G1 to G4: log(1 + WIS) per route and issue, averaged over the routes available in that issue; its mean difference d gives the typical error ratio exp(d), reported as "x% closer".

### 5.4 Statistical tests
Analysis table (`live_global.test_table`): real issues 2027-01 to 2027-12, horizon 3, scored routes. If a route's newest month did not move between two issues, the repeated forecast is kept only in the earlier issue. Time points are issue months.
- **G1 to G4:** one-sided Diebold-Mariano test with the Harvey-Leybourne-Newbold correction on the per-issue loss difference (model minus comparison), Student-t with n − 1 degrees of freedom, long-run variance with lags up to h − 1 = 2 (Bartlett weights if the estimate is negative, as in study 1).
- **G5:** two one-sided tests that the mean per-issue coverage is above 70% and below 90%, same variance; p = the larger of the two.
- Effect sizes with 95% moving-block bootstrap intervals (6-month blocks, 2,000 resamples).
Code: `global/mews_global/gtests.py`, run by `python global/live_global.py test`.

### 5.5 Inference criteria
**G1 is the main question and is tested alone at α = 0.05.** G2 to G5 form one family, Holm-corrected at family-wise α = 0.05. A test with fewer than 10 time points is reported as "not testable". Each hypothesis is "supported" if its test rejects.

### 5.6 Missing data and exclusions
A route skipped in an issue (data too old, source down, parser stopped on a total mismatch) contributes nothing to that issue; skips are listed in each issue manifest and in the report. A missing issue (for example a failed workflow that is not re-run within its month) is not made later and is reported. No other exclusions.

### 5.7 Exploratory analyses (not confirmatory)
All horizons; each route alone; `reg_flat`, `gr_spill` and `reg_spill`; coverage at 95%; results without the first 3 issues; the practice issue 2026-12; and all issues after 2027-12.

### 5.8 Guardrails
Unit tests for future-data leakage of every signal, seals, vintage rule and no re-sealing; parsers check printed totals; every snapshot and issue is SHA-256 sealed; a real issue is refused without the registration and a matching code fingerprint; failures are logged, never hidden.

### 5.9 Live forecasts after the test (descriptive)
Monthly issues continue without a break after 2027-12, with the same seals and scoring, on the public track-record page (https://keyur140.github.io/MEWS/). They are descriptive and cannot change any confirmatory result.

## 6. Other

### 6.1 Ethics
No human participants and no personal data; aggregate monthly totals only. Humanitarian early warning (rescue, reception, aid planning), not surveillance. See `RESPONSIBLE_USE.md`.

### 6.2 Deviations
Any change after registration is recorded in `docs/deviations.md` and in the results report.

### 6.3 Conflicts of interest and funding
None. Conducted independently; not an official Brunel University London project.

### 6.4 Materials
Code (AGPL-3.0-only), configuration, the development report and back-test tables (CC BY 4.0) are deposited with this registration. Data are not redistributed where a licence forbids it; every source URL and file hash is listed.

### 6.5 Development and disclosure
- **Stage 1 (2014-2018 targets only, before study 1's test):** 8 routes; 3-month forecasts about 30% closer than the seasonal guess; region level and signals gave no gain; pooling hurt small routes.
- **Stage 2 (after study 1's registered run 20261215T004757Z_confirmatory finished):** all months 2014-01 to 2026-11, 10 routes, 155 forecast months, with the complete-months rule of 3.2. `g_flat` was typically 36% closer than the seasonal guess (18% in 2014-2018, 46% from 2019; p < 0.001); G2 +1% (not supported, p = 0.63); G3 −0.8% (Holm p = 0.032); G4 −59%; 80% coverage 80%. On these results the author chose `g_flat` (one worldwide model, the simplest) as the primary model, and G1 alone with G2 to G5 as a Holm family (both by decision card, 15 December 2026). Full tables: `global/results/` and the study-2 development report.
- Weather in the development snapshot was reused from the frozen snapshot `20261214T060000Z_global` (NASA POWER, to 2026-10-31) because Open-Meteo was throttling; live issues fetch weather fresh.
- The Darién 2019 yearly total was seen on screen during data checks (no monthly values before 2020 are used).
- A practice issue for 2026-12 is sealed and registered separately; it is never counted.

### 6.6 Use of AI tools
The research questions, hypotheses and design choices are the author's. The code and draft documents were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author. No language model is used inside the study-2 models.
