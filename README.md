<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:257DE0,50:00B894,100:F2A600&height=150&section=header&text=MEWS&fontColor=ffffff&fontSize=48&desc=Open%2C%20preregistered%20early%20warning%20for%20irregular%20migration%20routes&descSize=15&descAlignY=72" alt="MEWS" width="100%"/>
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
<img alt="Results: practice years only" src="https://img.shields.io/badge/results-practice%20years%202014--2018%20only-eb6834">
<img alt="Tests: 57 passing" src="https://img.shields.io/badge/tests-57%20passing-0ca30c">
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
    After registration : Registered test on the locked years 2019 onward, run once
    Then every month : Sealed monthly forecasts : Public track record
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
- **How it stays honest:** the years from 2019 were locked away while it was built. The plan is registered before the locked years are opened. After that, each month's forecasts are sealed before the real numbers exist, and every one is checked in public, misses included.
- **What it is not:** a border-control tool or a promise. It uses monthly totals only, never anything about a person, and a forecast means "get ready", not "it will happen".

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
Rules: [docs/LIVE_PROTOCOL.md](docs/LIVE_PROTOCOL.md).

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

## Global extension (in development, study 2)

`global/` holds the planned worldwide version: 18 routes with data tiers, a backup chain for every data
source, dated policy shocks and spillover features. It is not part of the preregistered 6-route study
and sits outside its code fingerprint. Design: [global/DESIGN.md](global/DESIGN.md). Check it with
`PYTHONPATH=global python -m mews_global validate` and `python -m pytest global/tests`.

## Licences

Code: GNU AGPL-3.0-only ([LICENSE](LICENSE)), free for research, teaching, non-profit and other open use.
Commercial, proprietary or enterprise use that cannot meet the AGPL terms needs a separate licence from
KP26 Research Lab ([COMMERCIAL.md](COMMERCIAL.md)). Versions 0.2.2 and earlier were released under MIT and
stay MIT. Derived data, reports, preregistration and paper: CC BY 4.0
([LICENSE-DATA.md](LICENSE-DATA.md)). Raw third-party data keep their own terms
([docs/data_cards/README.md](docs/data_cards/README.md)).
