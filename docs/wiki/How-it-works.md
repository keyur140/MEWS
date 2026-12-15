# How it works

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
The exact method is in [prereg/preregistration.md](https://github.com/keyur140/MEWS/blob/main/prereg/preregistration.md); exact commands are in [REPRODUCE.md](https://github.com/keyur140/MEWS/blob/main/REPRODUCE.md).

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
global/     study 2: worldwide model, its plan (global/prereg), settings, tests, results
live/       sealed monthly issues (study 1) and live/global/ (study 2), scores and ledgers
site/       the public pages (study 1, and site/global for the worldwide routes)
data/       raw snapshots (frozen, hashed), manual drops, processed tables
runs/       one folder per run
```
