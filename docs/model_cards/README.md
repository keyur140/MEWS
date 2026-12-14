# Model cards

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

All models forecast monthly totals for a route (or an origin-destination pair) `h` months ahead, as nine
predictive quantiles (2.5% to 97.5%). Training only uses rows whose target month is on or before the
forecast origin.

| Model id | What it is | Inputs | Strengths | Weaknesses |
| --- | --- | --- | --- | --- |
| `climatology` (rung R, floor) | Same-calendar-month quantiles of past values (route, else all routes) | target only | Floor every model must beat | Ignores the current level |
| `seasonal_naive` (rung A) | Same calendar month in the latest observed year; spread from past log-ratio errors | target only | Hard-to-beat benchmark for seasonal series | Ignores trends and shocks |
| `ets` | Damped-trend, additive-seasonal exponential smoothing on log counts, refit at every origin | target only | Robust classical method | No drivers; normal approximation for spread |
| `nb_glm` | Pooled negative binomial regression with route effects | lags, seasonality, drivers, weather, policy steps | Interpretable coefficients; count distribution | Linear on the log scale; parameter uncertainty not propagated |
| `bayes_hnb` | Bayesian hierarchical negative binomial (PyMC): driver effects partially pooled across routes | as above (subset) | Full uncertainty; shows which drivers matter everywhere vs locally; R-hat, ESS, divergences reported | Slow; used for driver inference, not in the primary ensemble |
| `qrf` (rung B2) | Quantile regression forest (Meinshausen 2006): 300 trees, leaf weights give the predictive distribution | all features | A second machine-learning family, so a result is not one model's luck | Cannot predict beyond the range seen in training |
| `lgbm_quantile` (rung B) | LightGBM quantile regression, pooled across routes, with conformalized intervals (CQR) | all features | Captures non-linear effects and interactions | Needs data; tree models extrapolate poorly |
| `lgbm_quantile_single` | Same, trained route by route | all features | Benchmark for H2 | Less data per model |
| `ensemble` (primary) | Equal-weight quantile average of `ets`, `nb_glm`, `lgbm_quantile` | — | Usually most reliable | Inherits members' blind spots |
| `ensemble_no_weather` | Ensemble without weather features | — | Benchmark for H3 | — |

## Early-warning ranking ladder (hypothesis H5)

At every decision month the ladder ranks origin-to-destination pairs by how likely they are to have at least one
month above their own surge level (90th percentile of their past values) in the next 6 months. All rungs see the
same pairs and the same information, computed only from data published by the decision month.

| Rung | Model id | What it is | Settings |
| --- | --- | --- | --- |
| R | `random` | Random order, mean of 20 seeded draws | the floor |
| A | `persistence` | Recent 3-month level against the surge threshold | no fitting |
| B1 | `logit` | Logistic regression on standardised features | C = 1, median imputation |
| B2 | `forest` | Random forest classifier | 300 trees, min leaf 5, sqrt features, fixed seed |
| B | `lgbm_rank` | LightGBM classifier, self-tuned once per test year on earlier years only (nested time split, 8 settings) | deterministic mode, fixed seed |
| C | `llm_QWEN`, `llm_LLAMA` | A local language model re-ranks B's top 25 using only computed facts | temperature 0, top_k 1, fixed seed, JSON output |

Scores: NDCG@25 (primary, linear gain), average precision and precision@10. H5 compares C with B for each model.

### The AI models (rung C)

| Label | Ollama tag | Publisher | Licence (please verify before publishing) |
| --- | --- | --- | --- |
| QWEN | `qwen2.5:7b` | Alibaba Qwen team | Apache 2.0 (verify) |
| LLAMA | `llama3.1:8b` | Meta | Llama 3.1 Community License (verify; requires "Built with Llama" attribution) |

Rules enforced in code (`src/mews/llm.py`, `src/mews/ranking.py`, `src/mews/guards.py`):

- **Name blinding.** The AI sees random codes (P01 to P25, reshuffled every month), relative facts only (percent
  changes, z-scores, shares) and no absolute counts. Every prompt is scanned for country names, country codes,
  route words, years and month names before it is sent; a prompt that fails is never sent and B's order is kept.
- **Validation.** The answer must be JSON listing all 25 codes exactly once. One retry with the reason; after a
  second failure B's order is kept (an intention-to-treat rule: the month still counts in H5).
- **Pinned files.** Each model file is identified by its SHA-256 digest; confirmatory runs refuse to start unless
  the digests match `config/prereg_lock.yaml`.
- **Everything saved.** Every prompt and answer is in `logs/llm_calls.jsonl` with SHA-256 hashes; the code-to-pair
  key for each month is in `tables/ranking_blind_keys.json`; every fallback is in `logs/audit.jsonl`.
- **Plain-language summaries.** The first available AI model also drafts the run summaries; a number checker
  compares every number, date and name with the computed facts (retry once, then a template built from the facts).
- **Where blinding applies.** Every AI step that ranks or predicts is name-blinded. The summary step only rewrites
  facts that were already computed and must name the routes to be useful; there the number checker blocks any
  name, date or number that is not in the facts, so the AI cannot bring in outside knowledge.

## Fixed settings

Seeds, hyper-parameters and the refit schedule are in `config/config.yaml` and fixed before preregistration.
No hyper-parameter search is done on the confirmatory period.

## Intended use and limits

Planning support for rescue capacity, reception, legal pathways and aid. Not for decisions about any
individual. Forecasts beyond the horizon where skill is above zero are labelled "outlook".
