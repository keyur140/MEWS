<p align="center">
  <img src="https://raw.githubusercontent.com/keyur140/keyur140/main/assets/kp26-banner.png" alt="KP26 Research Lab — Keyur Patel" width="720"></p> <p align="center"><img src="https://capsule-render.vercel.app/api?type=waving&color=0:257DE0,50:00B894,100:F2A600&height=150&section=header&text=MEWS&fontColor=ffffff&fontSize=48&desc=Open%2C%20preregistered%20early%20warning%20for%20irregular%20migration%20routes&descSize=15&descAlignY=72" alt="MEWS" width="100%"/>
</p>

<p align="center">
  <a href="https://keyur140.github.io/MEWS/"><img alt="LIVE PAGE: forecasts and track record" src="https://img.shields.io/badge/LIVE%20PAGE-forecasts%20and%20track%20record-257DE0?style=for-the-badge" height="44"></a>
</p>

<div align="center">

<p><b>An official project of KP26 Research Lab</b></p>

<h1>MEWS</h1>
<p><i>Open Migration Early-Warning and Scenario System</i></p>

<p>An open, preregistered system that forecasts irregular border crossings and migrant deaths together,
1 to 24 months ahead, from free public data, with every file fingerprinted by SHA-256
and every forecast checked in public.</p>

<p>
<img alt="Version 0.2.5" src="https://img.shields.io/badge/version-0.2.5-2a78d6">
<img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-2a78d6">
<a href="LICENSE"><img alt="Code licence: AGPL-3.0" src="https://img.shields.io/badge/code-AGPL--3.0%20%2B%20commercial-0ca30c"></a>
<a href="LICENSE-DATA.md"><img alt="Docs licence: CC BY 4.0" src="https://img.shields.io/badge/docs-CC%20BY%204.0-0ca30c"></a>
<a href="https://osf.io/24w5n"><img alt="OSF preregistration: osf.io/24w5n" src="https://img.shields.io/badge/OSF%20preregistered-osf.io%2F24w5n-2a9d8f"></a>
<a href="#registered-results-confirmatory-test-2019-onward"><img alt="Registered results: H1 and H4 supported, 2 of 5" src="https://img.shields.io/badge/registered%20results-H1%20%2B%20H4%20supported%20(2%20of%205)-1b9e5a"></a>
<a href="https://doi.org/10.17605/OSF.IO/24W5N"><img alt="DOI 10.17605/OSF.IO/24W5N" src="https://img.shields.io/badge/DOI-10.17605%2FOSF.IO%2F24W5N-2a9d8f"></a>
<a href="https://osf.io/qrdeg"><img alt="OSF results registration: osf.io/qrdeg" src="https://img.shields.io/badge/OSF%20results-osf.io%2Fqrdeg-2a9d8f"></a>
<a href="https://osf.io/4th9d"><img alt="Study 2 OSF preregistration: osf.io/4th9d" src="https://img.shields.io/badge/study%202%20OSF%20preregistered-osf.io%2F4th9d-2a9d8f"></a>
<img alt="Tests: 81 passing" src="https://img.shields.io/badge/tests-81%20passing-0ca30c">
<img alt="Data: free and public" src="https://img.shields.io/badge/data-free%20public%20sources-0ca30c">
<a href="https://orcid.org/0009-0008-5261-043X"><img alt="ORCID 0009-0008-5261-043X" src="https://img.shields.io/badge/ORCID-0009--0008--5261--043X-a6ce39"></a>
</p>

</div>

```mermaid
flowchart LR
    A["Free public data<br/>crossings, deaths, weather,<br/>conflict, prices, asylum"] --> B["Safety checks<br/>locked years,<br/>future-data guard"]
    B --> C["Model ladder<br/>from same month last year<br/>to pooled ensemble"]
    C --> D["Forecast<br/>middle number + range<br/>1 to 24 months"]
    D --> E["Sealed<br/>SHA-256,<br/>public before the month"]
    E --> F["Checked in public<br/>inside range,<br/>higher, lower"]
    F --> G["Track-record page<br/>Easy and Expert views"]
```

```mermaid
timeline
    title Study timeline
    Oct to Nov 2026 : Software built : Practice runs on 2014 to 2018 (2019 onward locked)
    Dec 2026 : Final practice run on the final code : Global development run (9 routes) : OSF registration (14 Dec)
    15 Dec 2026 : Registered test on the locked years 2019 onward, run once : H1 and H4 supported, H2, H3 and H5 not : Results registered on OSF (osf.io/qrdeg)
    15 Dec 2026 : Study 2 (10 routes worldwide) registered on OSF (osf.io/4th9d)
    Dec 2026 : Practice live issue (never counted)
    From Jan 2027, every month : Sealed monthly forecasts : Public track record : Study 2 test on the 12 issues of 2027
    June 2028 : Study 2 registered test, run once
```

> **Enterprise and commercial users:** MEWS is free for research, teaching and other open use under
> AGPL-3.0. Use in closed-source or proprietary products and services needs a commercial licence; see
> [COMMERCIAL.md](COMMERCIAL.md).

**Author:** KEYUR SHAILESHKUMAR PATEL, Director, KP26 Research Lab · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X) · Contact: [kp26.research.lab@gmail.com](mailto:kp26.research.lab@gmail.com)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

MEWS forecasts irregular border crossings and migrant deaths together, 1 to 24 months ahead, on six routes:
the UK Channel, the Central, Eastern and Western Mediterranean, the Western Balkans and the US southwest
border. It also gives origin-to-destination outlooks, overstay nowcasts, root-cause briefs for origin
countries and policy what-if scenarios. It is fully computational, uses only free public data, is built for
OSF preregistration, and fingerprints every file with SHA-256.

It works only with monthly totals by route and country. It never collects, stores or infers anything about
individual people. See [RESPONSIBLE_USE.md](RESPONSIBLE_USE.md).

## In easy words

- **The problem:** crossings and deaths on irregular routes rise and fall sharply, and help is usually organised after a surge is already visible.
- **What MEWS does:** every month it reads free official numbers and says, for each route, how many crossings to expect in the coming months, as a middle number and a range.
- **How it stays honest:** the years from 2019 were locked away while it was built. The plan was registered on OSF on 14 December 2026, and only then were the locked years opened, once, for the registered test (15 December 2026; results below). From January 2027 each month's forecasts are sealed before the real numbers exist, and every one is checked in public, misses included.
- **What it is not:** a border-control tool or a promise. It uses monthly totals only, never anything about a person, and a forecast means "get ready", not "it will happen".

## Registered results (confirmatory test, 2019 onward)

<!-- CONFIRMATORY:START -->
> **Registered result** (preregistered on OSF: https://osf.io/24w5n; run `20261215T004757Z_confirmatory`; forecasts for target months from 2019-01 onward, never seen while the system was built). Verification: 14 checks, 13 passed, 0 failed, 1 not applicable. Supported: H1, H4. Not supported: H2, H3, H5.

**In easy words:**

- 3 months ahead, the main model's error was smaller than the simple 'same month last year' guess on 6 of 6 routes, by 29% to 66%; on 5 of them the evidence was strong enough to count (H1 needed 4).
- Its 8-in-10 ranges held the real number 90% of the time (the aim is 80%).
- Months with 10% more crossings had about 3.4% more recorded dead and missing (range 2.0% to 4.7%): a link in recorded data, not proof of cause (H4).
- Not supported: one model trained on all routes together was not better at spotting surge months than one model per route (H2); sea-weather data did not improve 1-month forecasts on sea routes (H3); neither local AI model improved the early-warning list (H5). These are results too: they say what the system cannot do.

**The five registered questions** (12 tests, Holm-corrected together at 5%):

| | Question | Registered result |
|---|---|---|
| H1 | Beats the simple benchmark 3 months ahead on at least 4 of 6 routes | **supported** (5 of 6 routes significant; not significant: Western Med) |
| H2 | One model trained on all routes predicts surge months better than one model per route | not supported (shared model 6% worse on surge months; corrected p 1.000) |
| H3 | Sea-weather data improve 1-month forecasts on sea routes, not on land routes | not supported (sea routes: no gain, corrected p 1.000; land routes: no change as predicted, corrected p < 0.001; both parts needed) |
| H4 | Months with more crossings have more recorded deaths (positive elasticity) | **supported** (elasticity 0.34, 95% CI 0.20 to 0.47; corrected p 0.004) |
| H5 | A local AI model with names hidden improves the early-warning ranking | not supported (Qwen: NDCG@25 gain -0.006, corrected p 1.000; Llama: NDCG@25 gain -0.003, corrected p 1.000) |

**Main model against the benchmark, by route and distance ahead** ("better" = smaller weighted interval score than the same month last year):

| Route | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | Inside 8-in-10 range (3 mo) |
|---|---|---|---|---|---|---|
| EU: Central Mediterranean | 62% better | 46% better | 30% better | 4% better | 32% better | 96% |
| EU: Eastern Mediterranean | 73% better | 56% better | 33% better | 9% better | 16% better | 95% |
| UK: English Channel | 75% better | 66% better | 56% better | 32% better | 65% better | 85% |
| US: southwest land border | 72% better | 57% better | 47% better | 27% better | 40% better | 79% |
| EU: Western Balkans | 74% better | 58% better | 47% better | 17% better | 40% better | 90% |
| EU: Western Mediterranean | 48% better | 29% better | 11% better | 30% worse | 18% worse | 92% |

**All benchmarks: every model, all routes pooled** (error compared with the benchmark; range coverage should be near 80% and 95%; lower Brier is better) Every model on every route and every horizon, for both studies: **[BENCHMARKS.md](BENCHMARKS.md)**.

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | Inside 8-in-10 range (3 mo) | Inside 95-in-100 range (3 mo) | Surge Brier (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 4% worse | 2% worse | 0% better | 4% worse | 36% better | 67% | 79% | 0.164 |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 77% | 89% | 0.151 |
| ETS (exponential smoothing) | 61% better | 44% better | 26% better | 4% worse | 13% better | 86% | 92% | 0.109 |
| negative-binomial regression | 69% better | 53% better | 26% better | 4% worse | 37% better | 84% | 94% | 0.107 |
| quantile regression forest | 71% better | 40% better | 23% better | 6% better | 28% better | 84% | 94% | 0.119 |
| gradient boosting, all routes pooled | 65% better | 31% better | 11% better | 9% better | 34% better | 81% | 95% | 0.132 |
| gradient boosting, one route at a time | 53% better | 34% better | 20% better | 7% better | 26% better | 74% | 90% | 0.121 |
| **ensemble (main model)** | 72% better | 57% better | 45% better | 24% better | 39% better | 90% | 96% | 0.104 |
| ensemble without weather | 72% better | 54% better | 45% better | 23% better | 40% better | 89% | 97% | 0.105 |

**All 12 registered tests in full:**

| Test | n | Estimate [95% CI] | p | p (Holm) | Significant |
|---|---|---|---|---|---|
| H1_UK_CHANNEL | 94 | score difference -1157.698 [-1759.778, -615.153] | 4.1e-05 | 4.9e-04 | yes |
| H1_CENTRAL_MED | 92 | score difference -1366.570 [-2097.420, -748.783] | 5.1e-05 | 5.1e-04 | yes |
| H1_EASTERN_MED | 92 | score difference -1212.247 [-2027.567, -603.430] | 8.8e-04 | 0.007 | yes |
| H1_WESTERN_MED | 92 | score difference -158.192 [-498.230, 40.810] | 0.160 | 0.802 | no |
| H1_WESTERN_BALKANS | 92 | score difference -1595.400 [-2910.549, -658.323] | 0.004 | 0.021 | yes |
| H1_US_SOUTHWEST | 92 | score difference -21633.256 [-38057.010, -8148.179] | 0.003 | 0.019 | yes |
| H2_POOLED | 91 | score difference 0.007 [-0.010, 0.029] | 0.728 | 1.000 | no |
| H3_SEA | 94 | score difference -0.003 [-0.013, 0.007] | 0.294 | 1.000 | no |
| H3_LAND | 92 | relative WIS change 0.003 (margin +/-0.05) | 4.7e-05 | 5.1e-04 | yes |
| H4_ELASTICITY | 732 | elasticity 0.340 [0.201, 0.472] | 5.0e-04 | 0.004 | yes |
| H5_QWEN | 89 | NDCG@25 gain -0.006 [-0.012, -0.002] | 0.992 | 1.000 | no |
| H5_LLAMA | 89 | NDCG@25 gain -0.003 [-0.007, 0.004] | 0.844 | 1.000 | no |

**Model ladder for the early-warning list** (which origin-to-destination pairs will surge; 1 is perfect):

| Step | Model | Months | NDCG@25 | Average precision | Precision@10 | Order kept from step B (AI answer invalid) |
|---|---|---|---|---|---|---|
| R | random order | 89 | 0.262 | 0.400 | 0.381 |  |
| A | last value carried forward | 89 | 0.797 | 0.842 | 0.915 |  |
| B1 | logistic regression | 89 | 0.810 | 0.851 | 0.921 |  |
| B2 | random forest | 89 | 0.799 | 0.845 | 0.929 |  |
| B | gradient boosting (tuned on past years) | 89 | 0.799 | 0.849 | 0.928 |  |
| C | local AI re-ranking, names hidden (Llama) | 89 | 0.797 | 0.845 | 0.926 | 10 |
| C | local AI re-ranking, names hidden (Qwen) | 89 | 0.793 | 0.843 | 0.917 | 56 |

**Easy-language colour report with graphs and impact:** [results/confirmatory_20261215/report/MEWS_registered_results_report.pdf](results/confirmatory_20261215/report/MEWS_registered_results_report.pdf)

Every number above is read from the run files by `tools/readme_results.py`; nothing is typed by hand. Full tables: [results/confirmatory_20261215](results/confirmatory_20261215). Practice results on 2014 to 2018 are kept below for comparison.
<!-- CONFIRMATORY:END -->

> **Results registration on OSF:** [osf.io/qrdeg](https://osf.io/qrdeg) (DOI [10.17605/OSF.IO/QRDEG](https://doi.org/10.17605/OSF.IO/QRDEG)): the full run, both reports, the raw data and every check, each with its SHA-256; copied to the GitHub release `study1-results`.
>
> **Check made after the run (issue 29):** the UK file in the frozen data stops on 30 October 2026, so the last UK month of the registered data had 30 of its 31 days (2,673 people; 2,932 with the last day). Re-scored with the full month, all 12 test decisions and all five answers stay the same: [sensitivity check](results/confirmatory_20261215/sensitivity_uk_oct2026.md), [deviations](docs/deviations.md).

## Results so far (practice years 2014 to 2018, not findings)

<!-- RESULTS:START -->
> **Practice result, not a finding** (run `20261214T144439Z_exploratory`, years 2014 to 2018 only; everything from 2019 stayed locked): three months ahead the main model beat the simple benchmark (the same month one year earlier) on 5 of 5 routes over 300 monthly forecasts, and its 8-in-10 ranges held the real number 79% of the time.

**Error compared with the simple benchmark, by distance ahead** ("better" = smaller error):

| Route | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | Inside 8-in-10 range (3 mo) |
|---|---|---|---|---|---|---|
| EU: Central Mediterranean | 60% better | 42% better | 42% better | 35% better | 34% better | 93% |
| EU: Eastern Mediterranean | 77% better | 51% better | 18% better | 7% better | 12% better | 62% |
| US: southwest land border | 50% better | 29% better | 16% better | 16% better | 117% worse | 92% |
| EU: Western Balkans | 75% better | 49% better | 37% better | 20% better | 30% better | 62% |
| EU: Western Mediterranean | 34% better | 2% better | 3% better | 18% worse | 13% better | 85% |

**The five registered questions on the practice years** (12 tests, Holm-corrected together):

| | Question | Practice result |
|---|---|---|
| H1 | Beats the simple benchmark 3 months ahead on at least 4 of 6 routes | not supported (1 of 6 routes significant) |
| H2 | One model trained on all routes predicts surge months better than one model per route | **supported** (smallest corrected p = 0.006) |
| H3 | Sea-weather data improve 1-month forecasts on sea routes, not on land routes | not supported (smallest corrected p = 0.221) |
| H4 | Months with more crossings have more recorded deaths (positive elasticity) | **supported** (smallest corrected p = 0.006) |
| H5 | A local AI model with names hidden improves the early-warning ranking | not supported (smallest corrected p = 1.000) |

**Model ladder for the early-warning list** (which origin-to-destination pairs will surge; NDCG, 1 is perfect):

| Step | Model | Months | NDCG | Order kept from step B (AI answer invalid) |
|---|---|---|---|---|
| R | random order | 54 | 0.357 |  |
| A | last value carried forward | 54 | 0.805 |  |
| B1 | logistic regression | 54 | 0.837 |  |
| B2 | random forest | 54 | 0.842 |  |
| B | gradient boosting (tuned on past years) | 54 | 0.837 |  |
| C | local AI re-ranking, names hidden (Llama) | 18 | 0.829 | 2 |
| C | local AI re-ranking, names hidden (Qwen) | 18 | 0.817 | 10 |

Honest reading: on the practice years, supported: H2, H4; not supported: H1, H3, H5. A separate check on 25 November 2026 showed that the Central Mediterranean result depends on the 3x safety cap (it is not significant with a 10x cap). Problems and what was done about each are in [ISSUES.md](ISSUES.md) and in the preregistration, section 6.5. The registered test on the locked years decides; these numbers do not.

**Global development run** (run `20261214T053016Z_exploratory_global`, study 2, same locked years, no AI step): three more routes with official monthly data. Not part of the registered study.

| Route | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | Inside 8-in-10 range (3 mo) |
|---|---|---|---|---|---|---|
| EU: eastern land border | 32% worse | 2% better | 14% worse | 78% worse | 107% worse | 87% |
| Mexico: foreigners presented to the migration authority | 46% better | 26% better | 27% better | 15% better | 37% better | 77% |
| EU: Atlantic route to the Canary Islands | 1% worse | 27% better | 8% better | 15% worse | 109% worse | 82% |

Honest-range rule of the global version (ranges widened using only outcomes already known), 3 months ahead: Western Balkans coverage 47% to 82%; Eastern Med coverage 68% to 83%.
<!-- RESULTS:END -->

## The public track record and the monthly forecasts

One page shows every route, every month and every year: the forecast made in advance, the real number,
and whether the real number fell inside the range. Build it with
`python tools/build_site.py --out site RUN_DIR [RUN_DIR ...]`; it is published with GitHub Pages
(`.github/workflows/pages.yml`). After the registered test, the forecasts of each month are sealed with
`python tools/live_issue.py issue --month YYYY-MM` and checked two months after each forecast month.
Only complete months are used: a route's newest month is left out while it is still in progress or shows 0
before the country has reported, and every left-out month is listed in the issue (the author's rule, issue 30).
Rules: [docs/LIVE_PROTOCOL.md](docs/LIVE_PROTOCOL.md).

The page keeps every issue: the newest sealed forecasts under **Now**, every earlier issue in the **Ledger**, and
**Last time and now**, which puts the last forecast next to the new one, shows months that were forecast twice, and
lists each earlier forecast next to the real number, hit or miss. Each monthly report carries the same comparison.

**Status:** the December 2026 practice issue (never counted) was sealed by the monthly routine itself on
15 December 2026: [live/practice/2026-12](live/practice/2026-12), report
[live/reports/practice-2026-12.md](live/reports/practice-2026-12.md), release
[practice-2026-12](https://github.com/keyur140/MEWS/releases/tag/practice-2026-12), OSF registration
[osf.io/hzkad](https://osf.io/hzkad/) (DOI [10.17605/OSF.IO/HZKAD](https://doi.org/10.17605/OSF.IO/HZKAD)). Counted issues start in
January 2027 (the routine runs on the 10th and the 20th of each month).

**Worldwide routes (study 2):** the 10 routes of study 2 have their own page, **[keyur140.github.io/MEWS/global/](https://keyur140.github.io/MEWS/global/)**, with the same
parts (Now, Track record, Ledger, The test, Proof) and their own monthly routine
(`.github/workflows/live-global-monthly.yml`, on the 11th, 16th, 21st and 26th). The main page links to it.

![The track-record page (Easy view). Practice years 2014 to 2018; not findings.](docs/img/track_record_easy.png)

---

## What this project can change (in plain words)

- **Fewer deaths at sea:** rescue services can see months with high expected crossings and calm-weather windows, and get ready in time.
- **Planning instead of panic:** governments can prepare reception places, asylum staff and budgets before a surge.
- **Better policy choices:** what-if scenarios show how legal routes, faster asylum decisions or aid in origin countries could change crossings and deaths.
- **Help at the source:** briefs show which pressures are rising in each origin country (conflict, prices, jobs, governance) and which options have the strongest evidence.
- **Open science:** anyone can rerun every number and check the hashes. To our knowledge, no open, preregistered system yet forecasts crossings and deaths together across several routes.
- **A fair test of AI:** it tests, under preregistration, whether two free local AI models can improve an early-warning list when every country name, year and month is hidden from them, so they cannot "remember" history. Most AI forecasting claims skip this check.
- **Checks itself:** every run stops if any input could see the future, and checks its own numbers three different ways before writing a report.

Known problems and what was done about each are listed in [ISSUES.md](ISSUES.md).

Honest limits: MEWS supports decisions, it does not make them. Long forecasts are uncertain, and the system
shows how far ahead it still beats a simple guess. Official counts are detections, not every crossing.

The full plain-language explainer, including what recognition this work can bring, is in
[docs/MEWS_Impact_and_Recognition.pdf](docs/MEWS_Impact_and_Recognition.pdf).

---

## The engine (how it works inside)

| Part | What it does | Where |
|---|---|---|
| **Data layer** | Downloads every source once into a dated snapshot and fingerprints each file (SHA-256). Sources: UK Home Office, Frontex, US CBP, IOM Missing Migrants, weather reanalysis (Open-Meteo, NASA POWER backup), World Bank, UCDP, FAO, Eurostat, UNHCR, US DHS | `src/mews/data/` |
| **Locked years** | Everything from 2019 onward is hidden during development; a run stops if any input could see the future (values after a cut-off month are changed and no earlier feature may move) | `src/mews/guards.py`, `audit.py` |
| **Features** | Recent levels and changes, season, conflict deaths in origin countries, prices, jobs, governance, observed weather and past-only weather climatology, dated policy events | `src/mews/features.py` |
| **Forecast ladder** | From simple to strong: long-run average, same month last year (the benchmark), ETS, negative-binomial regression, quantile regression forest, pooled gradient boosting with calibrated ranges, and the **ensemble** (the main model). A Bayesian hierarchical model explains drivers | `src/mews/models/` |
| **Safety cap** | No forecast may exceed 3 times the highest month ever seen on that route; capped forecasts are counted | `config/config.yaml` |
| **Scores** | Weighted interval score, coverage of the ranges, surge Brier score, skill against the benchmark, for 1, 3, 6, 12 and 24 months ahead | `src/mews/metrics.py`, `evaluate.py` |
| **Statistics** | 12 registered tests (Diebold-Mariano with small-sample correction, equivalence tests, elasticity), Holm-corrected together; power analysis | `src/mews/hypotheses.py`, `stats_tests.py` |
| **Early-warning list** | Ranks origin-to-destination pairs by chance of a surge: random, last level, logistic regression, random forest, tuned gradient boosting, then two free local AI models that see only codes, never names or dates | `src/mews/ranking.py`, `llm.py` |
| **Scenarios and briefs** | What-if scenarios for legal routes and driver shocks, root-cause briefs per origin country, overstay nowcasts | `src/mews/scenarios.py`, `recommend.py`, `overstay.py` |
| **Triple verification** | Every number in a report is traced to a computed fact, key statistics are recomputed by a second independent route, and parts of the run are executed again | `src/mews/verify.py`, `numcheck.py` |
| **Seal and track record** | Monthly forecasts sealed before outcomes exist, checked two months later, shown on a public page | `tools/live_issue.py`, `tools/build_site.py` |

Everything is deterministic: fixed seed (20261029), pinned package versions, pinned AI model files, temperature 0.
The exact method is in [prereg/preregistration.md](prereg/preregistration.md); exact commands are in [REPRODUCE.md](REPRODUCE.md).

## Quick start

Full step-by-step reproduction (seed, model digests, fingerprints): [REPRODUCE.md](REPRODUCE.md).
Check your copy: `python tools/make_manifest.py --check`. Licences and credits: [NOTICE.md](NOTICE.md).


You need Python 3.11 or newer (tested on 3.13). No API key is needed, and nothing is sent to any cloud AI.

**Optional for exploratory runs, required for the confirmatory run:** the two local AI models for hypothesis H5.
Install [Ollama](https://ollama.com) (free, open source), then:

```bash
ollama pull qwen2.5:7b
ollama pull llama3.1:8b
python -m mews llm-check      # shows both models and their file digests (SHA-256)
```

Without Ollama, exploratory runs still work: H5 is reported as "not testable" and summaries use templates.

```bash
# macOS / Linux
./run_all.sh            # installs, runs tests, downloads data, runs the exploratory stage

# Windows
run_all.bat
```

Then open the dashboard:

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate.bat
export PYTHONPATH=src            # Windows: set PYTHONPATH=src
python -m mews app
```

Useful commands:

| Command | What it does |
| --- | --- |
| `python -m mews fetch` | Download all sources into `data/raw/<UTC time>/` and freeze them with SHA-256 |
| `python -m mews verify` | Check the latest snapshot against its `SHA256SUMS` |
| `python -m mews hash-code` | Print the code and config fingerprint for the preregistration |
| `python -m mews run` | Exploratory run (the 2019-onward locked period stays hidden) |
| `python -m mews run --stage confirmatory` | The one confirmatory run, allowed only after preregistration |
| `python -m mews run --synthetic --fast` | Pipeline test on SYNTHETIC data (never results) |
| `python -m mews llm-check` | Check the local AI models and print their digests for `config/prereg_lock.yaml` |
| `python -m mews verify-run [runs/<run>]` | Re-verify a finished run: three verification layers plus a SHA-256 check of every file |
| `python -m mews run --no-llm` | Run without the local AI (H5 then not testable; listed as a deviation in a confirmatory run) |
| `python -m mews app` | Dashboard |
| `python tools/paper_results.py runs/<run>` | Results tables for the paper |
| `python tools/make_impact_pdf.py` | Rebuild the impact PDF |

A full run takes about 1 to 3 hours on a laptop (the Bayesian model and 2,000 bootstrap resamples are the slow
parts). `--fast` takes about 10 minutes. `--no-bayes` skips the PyMC model. The AI step adds roughly 1 to 3
minutes per question on a laptop CPU, or a few seconds with a GPU: an exploratory run asks every 3rd decision
month (about 18 questions per model), the confirmatory run asks every month (about 75 per model, so plan an
overnight run without a GPU). Answers are cached, so a re-run does not ask again.

If a source cannot be downloaded automatically (websites change), download the file by hand, put it in
`data/manual/<source>/`, and run `fetch` again. The fetch log records which files came in by hand.

## The research workflow (keep this order)

1. `python -m mews fetch` to freeze the data. Note the **snapshot fingerprint**.
2. `python -m mews run` (exploratory) to check data quality and the power analysis. This never sees 2019 onward.
3. Confirm the author-judgement items marked in `config/` (origin countries per route, policy event dates, evidence ratings).
4. `python -m mews hash-code` and `python -m mews llm-check`, then fill the fingerprints and the two AI model digests into `prereg/preregistration.md` and submit it on OSF.
5. Put the OSF link, both fingerprints and the AI model digests into `config/prereg_lock.yaml`.
6. `python -m mews run --stage confirmatory` once. It refuses to run if the data or code changed.
7. Record any change after registration in `docs/deviations.md`.
8. `python -m mews verify-run` on the confirmatory run, and publish its result with the run.

## What every run saves

Each run creates `runs/<UTC time>_<stage>/` with:

- `manifest.json`: run id, authors, seed, config, code and data fingerprints, per-file code hashes, Python and package versions, machine, steps, summary, and the difference from the previous run
- `logs/run.log`, all tables (`tables/`), figures, `reports/report.html`, `reports/report.pdf` and one-page country briefs
- `SHA256SUMS` for every output and `RUN_FINGERPRINT.txt`; `runs/index.csv` lists all runs
- `verification.json`: the triple verification result (also shown at the top of every report and on the dashboard)
- `logs/audit.jsonl`: every fallback, failed fit, invalid AI answer, rejected sentence and guard result
- `logs/llm_calls.jsonl`: every AI prompt and answer with SHA-256 hashes and the model file digest
- `tables/leakage_audit.json`, `tables/ranking_*.csv` and `.json` (ladder, scores, orders, tuning, blind keys, latest list), `tables/narratives.json`, `tables/forecastable_horizon.csv`, `config_effective.json`

Checks in every run: data quality log, future-data audit (the run stops if it fails), rolling-origin scores (WIS,
MASE, coverage, surge Brier), the model ladder from a floor to the ensemble, Holm-corrected hypothesis tests
(12 tests, one family), power analysis, Model Confidence Set, PIT calibration, robustness re-tests, seed
stability, Bayesian convergence (R-hat, ESS, divergences), forecastable horizon per route, outlook skill by
horizon, the early-warning ranking ladder, number-checked summaries and triple verification.

## Guardrails (enforced in code, each checked by a test)

| Guardrail | How it works |
| --- | --- |
| No future data | Every run changes all values after three random cut-off months (×50 + 7) and confirms that no feature at or before the cut-off moves. If one moves, the run stops. Unit tests check the same, including that a deliberately leaky feature is caught. |
| Hidden names | AI prompts contain random codes (P01 to P25, reshuffled monthly) and relative facts only. Each prompt is scanned for country names, codes, route words, years and month names before sending. |
| Model ladder | Forecasts: climatology floor, seasonal naive, ETS, NB-GLM, quantile forest, LightGBM, ensemble. Ranking: R random, A classic, B1 logistic, B2 random forest, B self-tuned boosting, C local AI re-ranking B's top 25. |
| AI answers checked | The AI must return valid JSON with every code exactly once; one retry, then B's order is kept and logged. |
| Number checker | Every number, date and name in an AI-written summary must match the computed facts; one retry, then a template built from the facts. |
| Nothing hidden | Every fallback and failure goes to `logs/audit.jsonl` and is counted in the manifest and reports. |
| Deterministic | Fixed seeds, deterministic LightGBM, temperature 0, pinned package versions, pinned AI model digests, Dockerfile. |
| Triple verification | (1) number provenance, (2) independent recomputation (pinball WIS, statsmodels HAC tests and Holm, a second optimiser, scikit-learn ranking scores), (3) re-execution of seeded parts of the run. |

## Project layout

```
config/     all settings, hypotheses, policy events, evidence map (part of the preregistration)
src/mews/   the package: data, features, models, evaluation, statistics, scenarios, reports
app/        Streamlit dashboard
prereg/     OSF preregistration draft (methods only)
paper/      paper draft and generated results
docs/       data cards, model cards, deviations log, impact PDF
tests/      unit tests, including a test that no future data can leak into a forecast
tools/      helpers (paper results, impact PDF, authorship stamp)
global/     study 2: worldwide model, its plan (global/prereg), settings, tests, results and sealed issues
data/       raw snapshots (frozen, hashed), manual drops, processed tables
runs/       one folder per run
```

## Use of AI tools

The research questions, hypotheses and design choices are the author's. The code and draft documents were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author. Separately, the system tests two local open AI models (Qwen2.5 7B and Llama 3.1 8B) as one of its components (hypothesis H5).

## How to cite

KEYUR SHAILESHKUMAR PATEL (2026). *MEWS: an open, preregistered Migration Early-Warning and Scenario System
for irregular migration and migrant deaths* (version 0.2.5) [Software]. ORCID
https://orcid.org/0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.

Preregistration: KEYUR SHAILESHKUMAR PATEL (2026). *An open, preregistered multi-route early-warning and
policy-scenario system for irregular migration and migrant deaths (MEWS, study 1)* [Preregistration]. OSF
Registries, registered 14 December 2026. https://doi.org/10.17605/OSF.IO/24W5N

Study 2 preregistration: KEYUR SHAILESHKUMAR PATEL (2026). *One open, prospective early-warning model for irregular
migration routes on three continents (MEWS, study 2)* [Preregistration]. OSF Registries, registered 15 December 2026.
https://doi.org/10.17605/OSF.IO/4TH9D

Registered results: KEYUR SHAILESHKUMAR PATEL (2026). *MEWS study 1 registered results: early warning of irregular border
crossings and migrant deaths on six routes, tested once on the locked years 2019 to 2026* [Registered results]. OSF
Registries, 15 December 2026. https://doi.org/10.17605/OSF.IO/QRDEG

BibTeX:

```bibtex
@software{patel_mews_2026,
  author  = {PATEL, KEYUR SHAILESHKUMAR},
  title   = {MEWS: an open, preregistered Migration Early-Warning and Scenario System for irregular migration and migrant deaths},
  year    = {2026},
  version = {0.2.5},
  note    = {ORCID 0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.}
}
```

Machine-readable citation: [CITATION.cff](CITATION.cff). Add the Zenodo DOI here once you archive a release.

## Study 2: one worldwide model, tested on the future

> **In easy words:** study 1 looked back at years that had been locked away. Study 2 looks **forward**. From January 2027
> one model forecasts 10 routes on three continents every month. Each forecast is sealed with SHA-256 and published
> before the real numbers exist, then checked in public when they come out. Nobody, the author included, can have
> seen the answers.

**Status:** registered on OSF on 15 December 2026 at 11:21 UTC, as its own registration, separate from study 1: **[osf.io/4th9d](https://osf.io/4th9d)**, DOI [10.17605/OSF.IO/4TH9D](https://doi.org/10.17605/OSF.IO/4TH9D). The plan and the code were frozen before submission; the link and the fingerprint are in `global/config/study2_lock.yaml`. <!-- STUDY2:STATUS -->

| What | Value |
|---|---|
| Plan | [global/prereg/preregistration_study2.md](global/prereg/preregistration_study2.md), version 1.0, methods only |
| Scored routes (10) | UK English Channel · Central, Eastern and Western Mediterranean · Western Balkans · Atlantic route to the Canary Islands · EU eastern land border · US southwest land border · Mexico · Panama, Darién |
| Watch only | routes without a free official monthly series (for example Sahel, Gulf of Aden, Afghanistan to Iran and Pakistan): shown, never forecast or scored |
| The test | the 12 sealed monthly issues **2027-01 to 2027-12**, 3 months ahead; run once, on or after 1 June 2028 |
| Main model | `g_flat`: one worldwide model trained on every route (the author's choice) |
| Code fingerprint | `7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a` (`python global/live_global.py fingerprint`; per-file list in [FINGERPRINT_study2.txt](global/prereg/FINGERPRINT_study2.txt)) |
| Live page | **[keyur140.github.io/MEWS/global/](https://keyur140.github.io/MEWS/global/)**: this month's sealed forecasts for the 10 routes, the track record, the ledger of every issue and the 12 months of the test |
| Monthly routine | [live-global-monthly.yml](.github/workflows/live-global-monthly.yml): runs on the 11th, 16th, 21st and 26th; refuses to seal a real issue unless the code matches the registered fingerprint |
| Practice issue | December 2026, sealed 15 December 2026 with all 10 routes; its OSF record: [osf.io/728kb](https://osf.io/728kb). Never counted |
| After 2027 | the monthly sealed forecasts continue without a break (descriptive, never part of the test) |

### The five registered questions (3 months ahead)

G1 is the main question and is tested alone at 5%. G2 to G5 are one family, corrected together (Holm, 5%).

| | Question | On practice data (2014 to 2026, seen by the author) |
|---|---|---|
| **G1 (main)** | Does the worldwide model beat the simple "same month last year" guess? | 36% closer (18% in 2014 to 2018, 46% from 2019) |
| G2 | Does adding a region level (Europe, the Americas, Africa-Asia) help? | no: 1% further |
| G3 | Do signals from neighbouring routes and 17 dated policy shocks help? | a tiny gain: 0.8% closer |
| G4 | Does one worldwide model beat a separate model for each route, on all 10 routes? | no: 4% closer when the months without a real own-route model are counted, 8% **further** against real own-route models |
| G5 | Do the 80% ranges hold more than 70% of the real numbers? (aim: 80% or more) | 79.5% inside; the 80% aim just missed |

The practice numbers are **not findings**. The author has seen those years; only the sealed 2027 forecasts count.

### Practice results at every horizon

![Practice results by horizon](global/results/dev_all_years_20261215/figures/horizons.png)

| Months ahead | Worldwide model against the simple guess | Each route's own model | Real numbers inside the 80% range |
|---|---|---|---|
| 1 | 61% closer | 54% closer | 80% |
| **3 (registered)** | **38% closer** | 34% closer | 80% |
| 6 | 20% closer | 15% closer | 84% |
| 12 | 10% further | 18% further | 80% |

(Typical error over all route-months. The G1 test first averages the routes inside each month, which gives 36% at 3 months.)

![Practice results by route, 3 months ahead](global/results/dev_all_years_20261215/figures/routes_3m.png)

![Worldwide model against each route's own model](global/results/dev_all_years_20261215/figures/worldwide_vs_own_model.png)

Full tables, the colour report (PDF) and every figure: [global/results/dev_all_years_20261215](global/results/dev_all_years_20261215). All eight models on every route and horizon: [BENCHMARKS.md](BENCHMARKS.md#study-2-development-back-test-2014-to-2026-not-findings-forecasts-on-10-routes).

### Honest limits, said before the test

- At 12 months the model was **worse** than the simple guess on practice data. The test uses 3 months.
- G2 and G4 were not supported on practice data and are registered anyway, as honest tests.
- 12 monthly issues are a small sample. On practice data a 12-month window gave G1 a clear result in about 60% of
  windows (91% of windows from 2019). A "not supported" result for G2 to G5 will be weak evidence of no effect.
- Complete months only: a route's newest month is left out while it is unfinished or not yet reported, and every
  month left out is listed in the issue.
- The 17 policy-shock dates are frozen for the 12 scored issues. The main model does not use them.

### Run it

```bash
pip install -r requirements.txt -r global/requirements-study2.txt
python -m pytest global/tests                       # includes a test that the frozen code is unchanged
python global/live_global.py fingerprint            # must print the fingerprint above
python global/run_study2.py fetch                   # fresh official data, sealed with SHA-256
python global/run_study2.py prepare data/raw/SNAPSHOT OUT
python global/live_global.py issue --practice --month YYYY-MM --targets OUT/targets.csv --panel OUT/panel.csv
python global/live_global.py verify                 # every seal re-computed
python global/live_global.py test --interim         # labelled preview; the registered test runs once in June 2028
```

`global/` also holds the wider design (18 routes with data tiers, a backup chain for every data source):
[global/DESIGN.md](global/DESIGN.md). Study 2 sits outside the study-1 code fingerprint, which is unchanged.

## Licences

Code: GNU AGPL-3.0-only ([LICENSE](LICENSE)), free for research, teaching, non-profit and other open use.
Commercial, proprietary or enterprise use that cannot meet the AGPL terms needs a separate licence from
KP26 Research Lab ([COMMERCIAL.md](COMMERCIAL.md)). Versions 0.2.2 and earlier were released under MIT and
stay MIT. Derived data, reports, preregistration and paper: CC BY 4.0
([LICENSE-DATA.md](LICENSE-DATA.md)). Raw third-party data keep their own terms
([docs/data_cards/README.md](docs/data_cards/README.md)).
