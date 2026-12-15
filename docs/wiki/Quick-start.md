# Quick start

Full step-by-step reproduction (seed, model digests, fingerprints): [REPRODUCE.md](https://github.com/keyur140/MEWS/blob/main/REPRODUCE.md).
Check your copy: `python tools/make_manifest.py --check`. Licences and credits: [NOTICE.md](https://github.com/keyur140/MEWS/blob/main/NOTICE.md).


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

## Study 2 (worldwide routes)

```bash
pip install -r requirements.txt -r global/requirements-study2.txt
python global/live_global.py fingerprint      # the registered study-2 code fingerprint
python global/run_study2.py fetch             # fresh official data for the 10 routes, sealed
python global/run_study2.py prepare data/raw/SNAPSHOT work/global
python global/live_global.py verify           # re-check every sealed study-2 issue
python tools/build_site_global.py             # the page https://keyur140.github.io/MEWS/global/
```

More: [[Study 2|Study-2-global]] and the last section of [docs/LIVE_PROTOCOL.md](https://github.com/keyur140/MEWS/blob/main/docs/LIVE_PROTOCOL.md).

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
