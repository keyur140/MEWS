# Results so far (practice years 2014 to 2018, not findings)

> Everything from 2019 onward stayed locked while MEWS was built. These numbers come from the practice years only. The registered test on the locked years, and then the live track record, decide.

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

Honest reading: on the practice years, supported: H2, H4; not supported: H1, H3, H5. A separate check on 25 November 2026 showed that the Central Mediterranean result depends on the 3x safety cap (it is not significant with a 10x cap). Problems and what was done about each are in [ISSUES.md](https://github.com/keyur140/MEWS/blob/main/ISSUES.md) and in the preregistration, section 6.5. The registered test on the locked years decides; these numbers do not.

**Global development run** (run `20261214T053016Z_exploratory_global`, study 2, same locked years, no AI step): three more routes with official monthly data. Not part of the registered study.

| Route | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | Inside 8-in-10 range (3 mo) |
|---|---|---|---|---|---|---|
| EU: eastern land border | 32% worse | 2% better | 14% worse | 78% worse | 107% worse | 87% |
| Mexico: foreigners presented to the migration authority | 46% better | 26% better | 27% better | 15% better | 37% better | 77% |
| EU: Atlantic route to the Canary Islands | 1% worse | 27% better | 8% better | 15% worse | 109% worse | 82% |

Honest-range rule of the global version (ranges widened using only outcomes already known), 3 months ahead: Western Balkans coverage 47% to 82%; Eastern Med coverage 68% to 83%.

## Study 2 practice results, all years (10 routes, 2014 to 2026)

Practice results on data the author has seen, **not findings**; made after study 1's registered test had finished.
Only the sealed 2027 forecasts count for study 2: [[Study 2|Study-2-global]].

![Practice results by horizon](https://raw.githubusercontent.com/keyur140/MEWS/main/global/results/dev_all_years_20261215/figures/horizons.png)

| Months ahead | Worldwide model against the simple guess | Each route's own model | Real numbers inside the 80% range |
|---|---|---|---|
| 1 | 61% closer | 54% closer | 80% |
| **3 (registered)** | **38% closer** | 34% closer | 80% |
| 6 | 20% closer | 15% closer | 84% |
| 12 | 10% further | 18% further | 80% |

Tables, figures and the colour report: [global/results/dev_all_years_20261215](https://github.com/keyur140/MEWS/tree/main/global/results/dev_all_years_20261215).

## Study 2 development run (8 routes, 2014-2018, December 2026)

Exploratory, not registered. A typical 3-month forecast was about 30% closer than the simple benchmark (better on all 8 routes); at 12 months the model was worse than the benchmark. Adding a region level changed little at 3 months; spillover and policy-shock signals gave no gain; for the three smaller added routes a model trained on the route alone was usually closer than the pooled model; 77 to 80% of outcomes fell inside the 80% ranges. Details: [global/results/dev_2014_2018](https://github.com/keyur140/MEWS/tree/main/global/results/dev_2014_2018).
