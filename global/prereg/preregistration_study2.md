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
- **RQ4.** Does one worldwide model forecast better than a separate model for each route?
- **RQ5.** Are the published 80% ranges honest (the aim is that 80% or more of the real numbers fall inside; the test is that they are not overconfident)?

### 1.3 Hypotheses
- **G1 (main).** At the 3-month horizon the primary model `g_flat` (one worldwide model) has a lower expected loss than the seasonal naive benchmark, averaged over the scored routes.
- **G2.** At 3 months, the worldwide-plus-region model (`gr_flat`) has a lower expected loss than the worldwide model alone (`g_flat`).
- **G3.** At 3 months, the worldwide model with spillover and policy-shock signals (`g_spill`) has a lower expected loss than without them (`g_flat`).
- **G4.** At 3 months, `g_flat` has a lower expected loss than each route's own model (`single`), averaged over the 10 scored routes.
- **G5.** At 3 months, the share of real numbers inside the 80% ranges of `g_flat` is above 70% (the ranges are not overconfident). The aim is 80% or more; the share, its interval, and whether it reached 80% and lies in the 70% to 90% band are always reported.

Loss for G1 to G4: log(1 + WIS), defined in section 5.3.

## 2. Design plan

### 2.1 Study type
Observational, secondary analysis of public aggregate statistics; **prospective** forecast evaluation. Fully computational: no human participants, no personal data, monthly route totals only.

### 2.2 Blinding: the future is the hold-out
All development used data that existed before registration. The confirmatory data do not exist yet: they are the official numbers for months after each forecast is sealed. Every month a forecast issue is computed by the registered code, sealed with SHA-256 (`SHA256SUMS` and `ISSUE_ROOT.txt`) and committed to the public repository at once, before the official numbers for the forecast months exist in any downloaded file. A sealed issue is never re-made or changed (the tool refuses). In the test only forecasts whose target month had not ended when the issue was sealed are counted (5.4).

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
- **Study-2 code fingerprint:** `7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a` (`python global/live_global.py fingerprint`; per-file hashes in `FINGERPRINT_study2.txt`). It hashes every `.yaml` file in `global/config/` (except the lock file) and every `.py` file in `global/mews_global/` and `global/`, plus the study-1 code fingerprint (`e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659`), because study 2 runs the study-1 model code.
- After registration, `global/config/study2_lock.yaml` receives the OSF link, this fingerprint, the scored issues and routes. A real (non-practice) issue is refused unless the running code matches the fingerprint.
- Each monthly issue uses a fresh snapshot (`python global/run_study2.py fetch`), itself sealed with SHA-256; its name and fingerprint, the hashes of the prepared tables, the expected and the missing routes and every dropped month are written in the issue manifest.
- **Complete months only** (the author's rule, the same as in study 1's live routine): a month that had not ended when the data were downloaded is dropped; a month of a daily source (UK) is dropped unless the file covers its last day; a route's newest months are dropped if they are exactly 0 after 12 months all above 0 (a country has not reported yet, as seen for Frontex October 2026). Every dropped month is listed in the issue manifest. The same rule applies to the targets used for scoring.

### 3.3 Routes
**Scored routes (10):** UK English Channel; Central, Eastern and Western Mediterranean; Western Balkans; Atlantic route to the Canary Islands; EU eastern land border; US southwest land border; Mexico (irregular presented); Panama, Darién. These are every route with an official monthly crossing series and a tested parser on the date of registration.
**Watch-only routes:** Sahel (Agadez), Gulf of Aden / Yemen, Afghanistan-Iran-Pakistan and other tier-C routes. They have no free official monthly series and are not forecast or scored.

### 3.4 Sample size and power
**Scored issues:** the 12 monthly issues **2027-01 to 2027-12**. Each issue gives at most one 3-month forecast per route, so each test has at most 12 time points (each the mean over routes). In the development back-test, a G1 test on 12 consecutive forecast months passed at 5% in 60% of windows (91% of windows starting 2019 or later). The other tests are weaker with 12 points (G5 passed in 61% to 80% of windows, G2 and G3 in 17% to 35%, G4 in 7% to 11%); a "not supported" result for them is therefore weak evidence of no effect, and this is stated in advance.

### 3.5 Stopping rule and analysis date
No early stopping. The registered analysis is run once, on or after the first day of the sixth month after the last scored issue (**2028-06-01**), when every 3-month target can be scored under the vintage rule (5.3). Interim looks are allowed only as labelled previews (`live_global.py test --interim`) and never change the analysis.

## 4. Variables

### 4.1 Outcome
Monthly detected or registered irregular crossings per route (definitions in 3.1).

### 4.2 Predictors (all known at the forecast origin)
Study-1 features unchanged (lags, rolling means, seasonal reference, harmonics, conflict, economy, food prices, weather, study-1 policy steps). Signals (models `*_spill` only, and inside them only the LightGBM member): changes on neighbouring routes (route graph in `global/config/routes.yaml`) and indicators of dated policy shocks with a 6-month half-life (`global/config/policy_shocks.yaml`, 17 shocks; each date checked against an official or reliable source on 2026-12-14; 3 marked approximate).

**The shock list is frozen.** It is part of the code fingerprint, and no shock is added or changed during the 12 scored issues. A policy change that starts later is recorded in `docs/deviations.md` as context only; it can enter the descriptive live stage after the test, under a new fingerprint. The main model does not use shocks (only `g_spill`, `reg_spill` and `gr_spill` do).

## 5. Analysis plan

### 5.1 Forecasting design
Each issue: for every route whose newest observed month is at most 6 months older than the newest month of any route, forecasts are made from that newest month at horizons 1, 3, 6 and 12 months (24 months as an outlook, not scored in the test). Models are trained on every row whose target month is already observed. Seed 20261029.

**Sealing dates.** Issue YYYY-MM is sealed inside that month (UTC); the tool refuses any other month. The routine runs on the 11th, 16th, 21st and 26th. On the 11th and 16th it seals only if every scored route has a fresh forecast of the primary model at 3 months, so that a source that is down for a few days does not cost a route its month; from the 21st it seals with the routes available and lists the missing ones. Once sealed, a month is never sealed again.

### 5.2 Models (all sealed in every issue)
`seasonal_naive` (benchmark: same month, latest observed year); **`g_flat` (primary)**: the study-1 ensemble of ETS, NB-GLM and pooled LightGBM trained on all routes, 3x past-maximum cap; `g_spill` (the same, LightGBM also sees the signals); `reg_flat`, `reg_spill` (trained only on the route's region; skipped below 60 training rows or with fewer than 2 routes); `gr_flat` (equal-weight quantile average of `g_flat` and `reg_flat`; equal to `g_flat` where the regional model is skipped); `gr_spill`; `single` (the same ensemble trained on the route alone; with fewer than 60 training rows it is the seasonal naive forecast). At the 3-month horizon every scored route has more than 60 training rows from January 2026 on, so `single` is a real own-route model throughout the test. A model fit that fails is logged and that model is missing for those forecasts. No range widening is applied. Settings are fixed in `global/config/study2.yaml`.

### 5.3 Scores and the vintage rule
WIS over the study-1 quantiles; 80% coverage. A forecast for month T is scored only with data fetched on or after the first day of T + 3 months, and the first valid score is kept for ever (later revisions do not change it). Loss for G1 to G4: log(1 + WIS) per route and issue, averaged over the routes available in that issue; its mean difference d gives the typical error ratio exp(d), reported as "x% closer".

### 5.4 Statistical tests
Analysis table (`live_global.test_table`): real issues 2027-01 to 2027-12, horizon 3, scored routes. (1) Truly future only: a forecast counts only if its target month had not ended when its issue was sealed (target month on or after the issue month); with data at most 3 months old this holds for every 3-month forecast, and an older route's forecast is published but not counted. (2) If a route's newest month did not move between two issues, the repeated forecast is kept only in the earlier issue. (3) Time points are issue months.
- **G1 to G4:** one-sided Diebold-Mariano test with the Harvey-Leybourne-Newbold correction on the per-issue loss difference (model minus comparison), Student-t with n − 1 degrees of freedom, long-run variance with lags up to h − 1 = 2 (Bartlett weights if the estimate is negative, as in study 1).
- **G5:** one-sided t-test that the mean per-issue coverage (share of the routes' real numbers inside the 80% range, per issue) is above 70%, same long-run variance. Reported with it, without a test: whether the share reached the 80% aim, and whether it lies in the 70% to 90% band.
- Effect sizes (G1 to G4: typical error ratio; G5: coverage) with 95% moving-block bootstrap intervals (6-month blocks, 2,000 resamples).
Code: `global/mews_global/gtests.py`, run by `python global/live_global.py test`.

### 5.5 Inference criteria
**G1 is the main question and is tested alone at α = 0.05.** G2 to G5 form one family, Holm-corrected at family-wise α = 0.05. A test with fewer than 10 time points is reported as "not testable" and leaves the family. Each hypothesis is "supported" if its test rejects. The family and the G5 rule are fixed in `global/config/study2.yaml` (part of the fingerprint).

### 5.6 Missing data and exclusions
A route without a forecast in an issue (data more than 6 months old, source down, parser stopped on a total mismatch) contributes nothing to that issue; missing routes are listed in each issue manifest and in the report. A missing issue (no successful run inside its month) is not made later and is reported. No other exclusions.

### 5.7 Exploratory analyses (not confirmatory)
All horizons; each route alone; `g_flat` against `single` on the two short-history routes (Darién, UK Channel); `reg_flat`, `gr_spill` and `reg_spill`; coverage at 95%; results without the first 3 issues; the practice issue 2026-12; and all issues after 2027-12.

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
- **Stage 2 (after study 1's registered run 20261215T004757Z_confirmatory finished):** all months 2014-01 to 2026-11, 10 routes, 155 forecast months, with the complete-months rule of 3.2. `g_flat` was typically 36% closer than the seasonal guess (18% in 2014-2018, 46% from 2019; p below 0.001); G2 +1% (not supported, p = 0.63); G3 −0.8% (Holm p = 0.048); 80% coverage 80% (95% interval 73% to 84%; G5 as registered: Holm p = 0.002; the 80% aim was just missed at 79.5%).
- **G4, stated openly.** Over all practice months `g_flat` was typically 4% closer than `single` on the 10 routes (p = 0.25), but in 231 of the 1,396 forecasts the route had fewer than 60 training rows, so `single` was the seasonal naive forecast (most of the Darién and UK months). Counting only forecasts with a real own-route model, `g_flat` was typically 8% further than `single` (p = 0.89 for "worldwide is better"): closer on the Eastern Mediterranean, Western Balkans, US border and Darién; further on the Western and Central Mediterranean, the Atlantic route, the eastern land border, and slightly on the UK and Mexico. On the two short-history routes alone (Darién, UK; 32 months with a real own-route model) it was 23% closer, not significant (p = 0.18). In 2027 the test is against real own-route models on every route. On practice data G4 is therefore not supported; the author registers it anyway as an honest test of whether one worldwide model beats separate models (decision card, 15 December 2026).
- **Why the worldwide model is still the primary model.** The study asks whether one open model can serve every route, including routes with little history, where an own-route model cannot be built. `single` is sealed in every issue, so the comparison continues in public.
- **Choices.** On these results the author chose `g_flat` as the primary model, G1 alone with G2 to G5 as a Holm family, the G5 rule and the frozen shock list (decision cards, 15 December 2026). Full tables: `global/results/` and the study-2 development report.
- Weather in the development snapshot was reused from the frozen snapshot `20261214T060000Z_global` (NASA POWER, to 2026-10-31) because Open-Meteo was throttling; live issues fetch weather fresh.
- The Darién 2019 yearly total was seen on screen during data checks (no monthly values before 2020 are used).
- A practice issue for 2026-12 is sealed and registered separately; it is never counted.

### 6.6 Use of AI tools
The research questions, hypotheses and design choices are the author's. The code and draft documents were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author. No language model is used inside the study-2 models.
