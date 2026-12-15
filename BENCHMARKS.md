# MEWS: every benchmark, every model, every route

Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · KP26 Research Lab

*Made by `python tools/benchmarks_table.py` from the result tables in this repository; nothing is typed by hand.*

> **In easy words:** every forecast model is compared with the simplest honest guess, "the same month last
> year" (the benchmark). "40% better" means its typical error (weighted interval score) was 40% smaller.
> "Inside 80% range" should be near 80%. Misses and losses are shown as clearly as wins.

| Part | Years | Status | Source tables |
|---|---|---|---|
| Study 1, registered test | 2019 onward (locked until the test) | **findings** (OSF [24w5n](https://osf.io/24w5n), results [qrdeg](https://osf.io/qrdeg)) | [results/confirmatory_20261215/tables](results/confirmatory_20261215/tables) |
| Study 1, practice | 2014 to 2018 | practice, not findings | [results/exploratory_20261214/tables](results/exploratory_20261214/tables) |
| Study 2, development | 2014 to 2026, seen by the author | practice, not findings; the test is the sealed 2027 issues (OSF [4th9d](https://osf.io/4th9d)) | [global/results/dev_all_years_20261215](global/results/dev_all_years_20261215) |
| Live forecasts | from December 2026 | checked month by month | [live/LIVE_RESULTS.md](live/LIVE_RESULTS.md) and the [track-record page](https://keyur140.github.io/MEWS/) |

## Study 1, registered test (2019 onward): forecasts

#### EU: Central Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 39% better | 40% better | 41% better | 40% better | 66% better | 92 | 87% | 97% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 92 | 93% | 100% |
| ETS (exponential smoothing) | 40% better | 8% better | 24% worse | 64% worse | 16% worse | 92 | 100% | 100% |
| negative-binomial regression | 69% better | 58% better | 53% better | 27% better | 49% better | 92 | 77% | 96% |
| quantile regression forest | 68% better | 53% better | 34% better | 31% better | 44% better | 92 | 93% | 100% |
| gradient boosting, all routes pooled | 69% better | 53% better | 42% better | 25% better | 38% better | 92 | 91% | 97% |
| gradient boosting, one route at a time | 64% better | 52% better | 35% better | 23% better | 36% better | 89 | 82% | 96% |
| **ensemble (main model)** | 62% better | 46% better | 30% better | 4% better | 32% better | 92 | 96% | 99% |
| ensemble without weather | 62% better | 45% better | 30% better | 6% better | 31% better | 92 | 96% | 98% |

#### EU: Eastern Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 42% better | 43% better | 44% better | 44% better | 70% better | 92 | 79% | 91% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 92 | 91% | 100% |
| ETS (exponential smoothing) | 66% better | 52% better | 34% better | 24% worse | same | 92 | 90% | 93% |
| negative-binomial regression | 74% better | 57% better | 35% better | 44% better | 53% better | 92 | 92% | 96% |
| quantile regression forest | 74% better | 42% better | 18% better | 19% better | 44% better | 92 | 90% | 97% |
| gradient boosting, all routes pooled | 73% better | 52% better | 17% better | 13% worse | 19% worse | 92 | 91% | 97% |
| gradient boosting, one route at a time | 57% better | 28% better | 54% worse | 58% worse | 58% worse | 89 | 78% | 93% |
| **ensemble (main model)** | 73% better | 56% better | 33% better | 9% better | 16% better | 92 | 95% | 97% |
| ensemble without weather | 73% better | 54% better | 35% better | 9% better | 13% better | 92 | 96% | 97% |

#### EU: Western Balkans

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 26% better | 27% better | 29% better | 27% better | 69% better | 92 | 77% | 93% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 92 | 87% | 99% |
| ETS (exponential smoothing) | 65% better | 44% better | 24% better | 27% worse | 13% worse | 92 | 83% | 92% |
| negative-binomial regression | 77% better | 65% better | 64% better | 31% better | 71% better | 92 | 91% | 96% |
| quantile regression forest | 76% better | 43% better | 13% better | 19% better | 47% better | 92 | 88% | 92% |
| gradient boosting, all routes pooled | 76% better | 56% better | 43% better | 30% better | 54% better | 92 | 83% | 96% |
| gradient boosting, one route at a time | 59% better | 45% better | 1% better | 61% worse | 21% better | 89 | 84% | 97% |
| **ensemble (main model)** | 74% better | 58% better | 47% better | 17% better | 40% better | 92 | 90% | 96% |
| ensemble without weather | 74% better | 56% better | 47% better | 18% better | 38% better | 92 | 90% | 97% |

#### EU: Western Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 37% better | 38% better | 39% better | 36% better | 51% better | 92 | 79% | 93% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 92 | 85% | 96% |
| ETS (exponential smoothing) | 43% better | 19% better | 17% worse | 78% worse | 66% worse | 92 | 93% | 98% |
| negative-binomial regression | 47% better | 36% better | 40% better | 6% better | 30% better | 92 | 87% | 98% |
| quantile regression forest | 46% better | 25% better | 17% worse | 30% worse | 3% worse | 92 | 93% | 99% |
| gradient boosting, all routes pooled | 43% better | 18% better | 5% worse | 39% worse | 46% worse | 92 | 87% | 98% |
| gradient boosting, one route at a time | 40% better | 40% better | 41% better | 30% better | 47% better | 89 | 84% | 98% |
| **ensemble (main model)** | 48% better | 29% better | 11% better | 30% worse | 18% worse | 92 | 92% | 98% |
| ensemble without weather | 48% better | 28% better | 11% better | 30% worse | 18% worse | 92 | 91% | 98% |

#### UK: English Channel

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 49% better | 49% better | 50% better | 42% better | 69% better | 94 | 46% | 52% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 94 | 62% | 83% |
| ETS (exponential smoothing) | 51% better | 27% better | 8% better | 20% worse | 35% better | 67 | 91% | 97% |
| negative-binomial regression | 73% better | 64% better | 63% better | 21% better | 77% better | 94 | 64% | 79% |
| quantile regression forest | 75% better | 70% better | 60% better | 51% better | 65% better | 94 | 80% | 97% |
| gradient boosting, all routes pooled | 76% better | 69% better | 58% better | 39% better | 64% better | 94 | 84% | 98% |
| gradient boosting, one route at a time | 69% better | 63% better | 58% better | 42% better | 73% better | 88 | 51% | 74% |
| **ensemble (main model)** | 75% better | 66% better | 56% better | 32% better | 65% better | 94 | 85% | 94% |
| ensemble without weather | 75% better | 65% better | 54% better | 30% better | 64% better | 94 | 85% | 97% |

#### US: southwest land border

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 16% worse | 13% worse | 11% worse | 15% worse | 24% better | 92 | 34% | 47% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 92 | 45% | 58% |
| ETS (exponential smoothing) | 63% better | 48% better | 32% better | 5% better | 20% better | 92 | 59% | 73% |
| negative-binomial regression | 69% better | 51% better | 19% better | 14% worse | 28% better | 92 | 90% | 99% |
| quantile regression forest | 71% better | 38% better | 22% better | 1% better | 21% better | 92 | 59% | 78% |
| gradient boosting, all routes pooled | 63% better | 25% better | 5% better | 6% better | 35% better | 92 | 49% | 86% |
| gradient boosting, one route at a time | 51% better | 31% better | 23% better | 13% better | 28% better | 89 | 67% | 82% |
| **ensemble (main model)** | 72% better | 57% better | 47% better | 27% better | 40% better | 92 | 79% | 93% |
| ensemble without weather | 72% better | 55% better | 47% better | 26% better | 43% better | 92 | 78% | 93% |

## Study 1, registered test: early-warning list (which origin-to-destination pairs surge)

| Rung | Method | Decision months | NDCG@25 (1 is perfect) | Average precision | AI fallbacks |
|---|---|---|---|---|---|
| R (random) | random | 89 | 0.262 | 0.400 | 0 |
| A (classic) | persistence | 89 | 0.797 | 0.842 | 0 |
| B1 (statistical) | logit | 89 | 0.810 | 0.851 | 0 |
| B2 (statistical) | forest | 89 | 0.799 | 0.845 | 0 |
| B (statistical) | lgbm_rank | 89 | 0.799 | 0.849 | 0 |
| C (local AI) | llm_LLAMA | 89 | 0.797 | 0.845 | 10.0 |
| C (local AI) | llm_QWEN | 89 | 0.793 | 0.843 | 56.0 |

## Study 1, practice years 2014 to 2018 (not findings): forecasts

#### EU: Central Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 18% better | 19% better | 21% better | 9% better | 41% better | 60 | 53% | 62% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 60 | 82% | 100% |
| ETS (exponential smoothing) | 38% better | 23% better | 6% better | 5% worse | 32% better | 60 | 100% | 100% |
| negative-binomial regression | 61% better | 1% worse | 44% better | 19% better | 44% worse | 57 | 61% | 79% |
| quantile regression forest | 64% better | 41% better | 27% better | 26% better | 32% better | 60 | 82% | 95% |
| gradient boosting, all routes pooled | 61% better | 42% better | 34% better | 34% better | 47% better | 60 | 70% | 98% |
| gradient boosting, one route at a time | 40% better | 21% better | 21% better | 16% better | 27% better | 60 | 58% | 75% |
| **ensemble (main model)** | 60% better | 42% better | 42% better | 35% better | 34% better | 60 | 93% | 97% |
| ensemble without weather | 61% better | 44% better | 42% better | 35% better | 31% better | 60 | 95% | 97% |

#### EU: Eastern Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 33% better | 37% better | 40% better | 38% better | 41% better | 60 | 68% | 72% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 60 | 52% | 62% |
| ETS (exponential smoothing) | 75% better | 44% better | 2% worse | 8% worse | 1% worse | 60 | 57% | 68% |
| negative-binomial regression | 75% better | 53% better | 34% better | 11% better | 6% worse | 57 | 67% | 77% |
| quantile regression forest | 74% better | 48% better | 40% better | 19% better | 23% better | 60 | 73% | 83% |
| gradient boosting, all routes pooled | 69% better | 50% better | 36% better | 27% better | 35% better | 60 | 70% | 88% |
| gradient boosting, one route at a time | 49% better | 42% better | 36% better | 32% better | 37% better | 60 | 67% | 75% |
| **ensemble (main model)** | 77% better | 51% better | 18% better | 7% better | 12% better | 60 | 62% | 73% |
| ensemble without weather | 72% better | 12% better | 20% better | 7% better | 9% better | 60 | 62% | 78% |

#### EU: Western Balkans

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 33% better | 39% better | 44% better | 42% better | 62% better | 60 | 60% | 63% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 60 | 45% | 58% |
| ETS (exponential smoothing) | 73% better | 46% better | 31% better | 8% better | 26% better | 60 | 70% | 77% |
| negative-binomial regression | 74% better | 43% better | 35% better | 29% better | 6% better | 57 | 54% | 65% |
| quantile regression forest | 76% better | 51% better | 46% better | 28% better | 48% better | 60 | 63% | 82% |
| gradient boosting, all routes pooled | 67% better | 53% better | 47% better | 37% better | 58% better | 60 | 63% | 88% |
| gradient boosting, one route at a time | 49% better | 43% better | 40% better | 38% better | 57% better | 60 | 62% | 73% |
| **ensemble (main model)** | 75% better | 49% better | 37% better | 20% better | 30% better | 60 | 62% | 72% |
| ensemble without weather | 71% better | 8% better | 38% better | 19% better | 29% better | 60 | 62% | 72% |

#### EU: Western Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 136% worse | 130% worse | 127% worse | 129% worse | 24% worse | 60 | 25% | 32% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 60 | 63% | 88% |
| ETS (exponential smoothing) | 23% better | 19% better | 17% better | 3% better | 28% better | 60 | 90% | 97% |
| negative-binomial regression | 23% better | 71% worse | 69% worse | 109% worse | 24% worse | 57 | 67% | 77% |
| quantile regression forest | 30% better | 1% better | 19% worse | 27% worse | 30% better | 60 | 85% | 98% |
| gradient boosting, all routes pooled | 26% better | 1% worse | 12% worse | 9% worse | 4% worse | 60 | 87% | 97% |
| gradient boosting, one route at a time | 57% worse | 64% worse | 86% worse | 97% worse | 22% worse | 60 | 38% | 67% |
| **ensemble (main model)** | 34% better | 2% better | 3% better | 18% worse | 13% better | 60 | 85% | 93% |
| ensemble without weather | 18% better | 1% better | 2% worse | 19% worse | 12% better | 60 | 90% | 95% |

#### US: southwest land border

| Model | 1 mo | 3 mo | 6 mo | 12 mo | 24 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|---|
| long-run average (floor) | 63% worse | 60% worse | 56% worse | 63% worse | 165% worse | 60 | 67% | 75% |
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | benchmark | 60 | 38% | 65% |
| ETS (exponential smoothing) | 25% better | 10% worse | 8% worse | 15% better | 14% worse | 60 | 45% | 60% |
| negative-binomial regression | 36% better | 9% worse | 6% better | 6% worse | 62% worse | 57 | 88% | 89% |
| quantile regression forest | 59% better | 30% better | 26% better | 28% better | 3% worse | 60 | 63% | 95% |
| gradient boosting, all routes pooled | 51% better | 19% better | 6% worse | 17% worse | 355% worse | 60 | 92% | 97% |
| gradient boosting, one route at a time | 43% better | 26% better | 24% better | 26% better | 4% better | 60 | 77% | 90% |
| **ensemble (main model)** | 50% better | 29% better | 16% better | 16% better | 117% worse | 60 | 92% | 95% |
| ensemble without weather | 48% better | 33% better | 17% better | 16% better | 117% worse | 60 | 93% | 95% |

## Study 1, practice years: early-warning list

| Rung | Method | Decision months | NDCG@25 (1 is perfect) | Average precision | AI fallbacks |
|---|---|---|---|---|---|
| R (random) | random | 54 | 0.357 | 0.579 | 0 |
| A (classic) | persistence | 54 | 0.805 | 0.898 | 0 |
| B1 (statistical) | logit | 54 | 0.837 | 0.901 | 0 |
| B2 (statistical) | forest | 54 | 0.842 | 0.902 | 0 |
| B (statistical) | lgbm_rank | 54 | 0.837 | 0.900 | 0 |
| C (local AI) | llm_LLAMA | 18 | 0.829 | 0.907 | 2.0 |
| C (local AI) | llm_QWEN | 18 | 0.817 | 0.907 | 10.0 |

## Study 2, development back-test 2014 to 2026 (not findings): forecasts on 10 routes

`single` is the seasonal naive forecast where a route had fewer than 60 training rows.

#### EU: Atlantic route to the Canary Islands

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 153 | 87% | 94% |
| own-route model (`single`) | 50% better | 41% better | 29% better | 8% better | 153 | 89% | 97% |
| **worldwide model (`g_flat`, main)** | 41% better | 38% better | 31% better | 19% better | 153 | 80% | 84% |
| worldwide + neighbour and policy signals | 41% better | 38% better | 32% better | 19% better | 153 | 78% | 84% |
| region models | 38% better | 44% better | 34% better | 19% better | 153 | 89% | 94% |
| region models + signals | 38% better | 43% better | 34% better | 19% better | 153 | 89% | 95% |
| worldwide + region level | 43% better | 42% better | 33% better | 20% better | 153 | 82% | 86% |
| worldwide + region level + signals | 43% better | 42% better | 33% better | 20% better | 153 | 80% | 85% |

#### EU: Central Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 154 | 89% | 100% |
| own-route model (`single`) | 56% better | 46% better | 37% better | 7% worse | 154 | 96% | 99% |
| **worldwide model (`g_flat`, main)** | 38% better | 7% better | 38% better | 25% better | 154 | 87% | 90% |
| worldwide + neighbour and policy signals | 38% better | 7% better | 39% better | 27% better | 154 | 88% | 90% |
| region models | 47% better | 48% better | 37% better | 21% better | 154 | 99% | 99% |
| region models + signals | 47% better | 48% better | 37% better | 21% better | 154 | 99% | 100% |
| worldwide + region level | 44% better | 29% better | 38% better | 25% better | 154 | 90% | 92% |
| worldwide + region level + signals | 44% better | 29% better | 38% better | 26% better | 154 | 90% | 92% |

#### EU: Eastern Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 154 | 76% | 85% |
| own-route model (`single`) | 72% better | 16% better | 62% worse | 164% worse | 154 | 80% | 86% |
| **worldwide model (`g_flat`, main)** | 65% better | 55% better | 20% better | 10% better | 154 | 83% | 90% |
| worldwide + neighbour and policy signals | 65% better | 55% better | 21% better | 12% better | 154 | 82% | 90% |
| region models | 73% better | 48% better | 20% better | 19% better | 154 | 84% | 90% |
| region models + signals | 73% better | 48% better | 20% better | 20% better | 154 | 84% | 90% |
| worldwide + region level | 69% better | 52% better | 20% better | 15% better | 154 | 84% | 90% |
| worldwide + region level + signals | 69% better | 52% better | 21% better | 16% better | 154 | 84% | 90% |

#### EU: Western Balkans

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 154 | 71% | 83% |
| own-route model (`single`) | 74% better | 18% better | 26% worse | 51% worse | 154 | 73% | 83% |
| **worldwide model (`g_flat`, main)** | 77% better | 27% better | 37% better | 20% better | 154 | 74% | 79% |
| worldwide + neighbour and policy signals | 77% better | 28% better | 38% better | 22% better | 154 | 73% | 79% |
| region models | 72% better | 52% better | 9% better | 28% better | 154 | 82% | 87% |
| region models + signals | 72% better | 52% better | 9% better | 28% better | 154 | 83% | 88% |
| worldwide + region level | 76% better | 40% better | 25% better | 24% better | 154 | 77% | 84% |
| worldwide + region level + signals | 76% better | 40% better | 25% better | 25% better | 154 | 77% | 84% |

#### EU: Western Mediterranean

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 153 | 76% | 93% |
| own-route model (`single`) | 37% better | 27% better | 10% better | 31% worse | 153 | 82% | 96% |
| **worldwide model (`g_flat`, main)** | 11% better | 2% worse | 9% better | 22% worse | 153 | 90% | 94% |
| worldwide + neighbour and policy signals | 12% better | 1% worse | 11% better | 19% worse | 153 | 88% | 94% |
| region models | 39% worse | 25% better | 9% worse | 34% worse | 153 | 92% | 98% |
| region models + signals | 38% worse | 25% better | 9% worse | 33% worse | 153 | 92% | 98% |
| worldwide + region level | 5% worse | 17% better | 2% better | 23% worse | 153 | 92% | 95% |
| worldwide + region level + signals | 5% worse | 17% better | 3% better | 21% worse | 153 | 91% | 95% |

#### EU: eastern land border

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 154 | 65% | 86% |
| own-route model (`single`) | 50% better | 35% better | 17% better | 14% better | 154 | 75% | 92% |
| **worldwide model (`g_flat`, main)** | 51% better | 27% better | 21% better | 4% worse | 154 | 81% | 88% |
| worldwide + neighbour and policy signals | 51% better | 28% better | 22% better | 6% worse | 154 | 81% | 88% |
| region models | 31% better | 36% better | 3% worse | 2% better | 154 | 92% | 97% |
| region models + signals | 30% better | 36% better | 2% worse | 2% better | 154 | 92% | 97% |
| worldwide + region level | 42% better | 33% better | 12% better | 1% worse | 154 | 84% | 90% |
| worldwide + region level + signals | 42% better | 33% better | 14% better | 2% worse | 154 | 84% | 90% |

#### Mexico

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 154 | 49% | 70% |
| own-route model (`single`) | 69% better | 50% better | 31% better | 16% worse | 154 | 62% | 80% |
| **worldwide model (`g_flat`, main)** | 72% better | 54% better | 41% better | 21% better | 154 | 74% | 90% |
| worldwide + neighbour and policy signals | 72% better | 53% better | 40% better | 20% better | 154 | 75% | 90% |
| region models | 72% better | 52% better | 38% better | 14% better | 154 | 70% | 91% |
| region models + signals | 72% better | 52% better | 38% better | 11% better | 154 | 70% | 91% |
| worldwide + region level | 72% better | 54% better | 41% better | 18% better | 154 | 78% | 90% |
| worldwide + region level + signals | 72% better | 53% better | 40% better | 17% better | 154 | 77% | 90% |

#### Panama: Darien

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 70 | 54% | 64% |
| own-route model (`single`) | same | 2% worse | same | same | 70 | 51% | 61% |
| **worldwide model (`g_flat`, main)** | 81% better | 72% better | 55% better | 52% better | 70 | 67% | 80% |
| worldwide + neighbour and policy signals | 81% better | 71% better | 56% better | 54% better | 70 | 66% | 79% |
| region models | 79% better | 68% better | 55% better | 52% better | 70 | 44% | 67% |
| region models + signals | 79% better | 68% better | 55% better | 51% better | 70 | 44% | 67% |
| worldwide + region level | 81% better | 70% better | 57% better | 54% better | 70 | 51% | 73% |
| worldwide + region level + signals | 81% better | 70% better | 57% better | 54% better | 70 | 53% | 74% |

#### UK: English Channel

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 95 | 62% | 83% |
| own-route model (`single`) | 33% better | 27% better | 22% better | 12% better | 95 | 67% | 82% |
| **worldwide model (`g_flat`, main)** | 73% better | 67% better | 57% better | 41% better | 95 | 83% | 96% |
| worldwide + neighbour and policy signals | 73% better | 67% better | 57% better | 41% better | 95 | 87% | 95% |
| region models | 74% better | 68% better | 56% better | 34% better | 95 | 84% | 98% |
| region models + signals | 74% better | 67% better | 56% better | 34% better | 95 | 85% | 99% |
| worldwide + region level | 74% better | 67% better | 57% better | 40% better | 95 | 84% | 98% |
| worldwide + region level + signals | 74% better | 67% better | 57% better | 40% better | 95 | 81% | 98% |

#### US: southwest land border

| Model | 1 mo | 3 mo | 6 mo | 12 mo | n (3 mo) | Inside 80% range (3 mo) | Inside 95% range (3 mo) |
|---|---|---|---|---|---|---|---|
| same month last year (the benchmark) | benchmark | benchmark | benchmark | benchmark | 155 | 43% | 61% |
| own-route model (`single`) | 69% better | 51% better | 41% better | 15% better | 155 | 66% | 88% |
| **worldwide model (`g_flat`, main)** | 67% better | 49% better | 41% better | 28% better | 155 | 78% | 88% |
| worldwide + neighbour and policy signals | 67% better | 49% better | 41% better | 28% better | 155 | 77% | 88% |
| region models | 68% better | 49% better | 39% better | 14% better | 155 | 63% | 88% |
| region models + signals | 68% better | 48% better | 38% better | 12% better | 155 | 63% | 88% |
| worldwide + region level | 69% better | 50% better | 42% better | 23% better | 155 | 74% | 89% |
| worldwide + region level + signals | 68% better | 50% better | 41% better | 22% better | 155 | 74% | 88% |

Registered-question results on this practice data: [global/results/dev_all_years_20261215/README.md](global/results/dev_all_years_20261215/README.md).
