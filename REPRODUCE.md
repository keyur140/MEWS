# Reproduce MEWS exactly

MEWS 0.2.5 · KP26 Research Lab · Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
Conducted independently; not an official Brunel University London project.

Everything needed to check or rebuild the published results is in this repository. No one needs to
contact the author.

## 1. Fixed settings

| What | Value |
|---|---|
| Python | 3.13 (Dockerfile: `python:3.13-slim`) |
| Packages | exact versions pinned in `requirements.txt` |
| Random seed | `20261029` (config `seed` and `llm.seed`; every model, bootstrap and AI call uses it) |
| AI settings | temperature 0, top_k 1, top_p 1, num_ctx 8192, fixed seed (answers are deterministic) |
| Locked period | targets from 2019-01 onward are hidden in exploratory runs (`holdout.start`) |
| Safety cap | 3x the highest month seen so far on each route (`models.forecast_cap_multiple`) |

## 2. Open-weight AI models (hypothesis H5)

Run with [Ollama](https://ollama.com), CPU is enough (about 1 to 2 minutes per question on 4 cores).

| Label | Model | Ollama digest (SHA-256) |
|---|---|---|
| QWEN | `qwen2.5:7b` | `sha256:845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` |
| LLAMA | `llama3.1:8b` | `sha256:46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` |

`python -m mews llm-check` prints the digests on your machine; they must match. Keep one model in
memory at a time on machines with 16 GB RAM or less (`OLLAMA_MAX_LOADED_MODELS=1`).

## 3. Exact commands

```bash
# 0. check this copy of the repository is complete and unchanged
python tools/make_manifest.py --check        # compares every file with MANIFEST.sha256

# 1. install
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e . --no-deps
python -m pytest -q tests                    # 40 tests must pass

# 2. code fingerprint (must equal the value in FINGERPRINTS below)
python -m mews hash-code

# 3. data: either download fresh (new snapshot, new fingerprint) ...
python -m mews fetch
# ... or unpack the published snapshot and check it
unzip MEWS_data_snapshot_20261125T120000Z.zip -d data/raw/
python -m mews verify                        # checks data/raw/<snapshot>/SHA256SUMS

# 4. local AI models
ollama pull qwen2.5:7b && ollama pull llama3.1:8b
python -m mews llm-check

# 5. the exploratory run (2014-2018 only)
python -m mews run --stage exploratory --snapshot "$PWD/data/raw/20261125T120000Z"
# robustness runs
python -m mews run --stage exploratory --no-llm --cap-multiple 10 --snapshot "$PWD/data/raw/20261125T120000Z"
python -m mews run --stage exploratory --no-llm --no-cap --snapshot "$PWD/data/raw/20261125T120000Z"

# 6. check a finished run (three verification layers + SHA-256 of every file)
python -m mews verify-run runs/<run id>

# 7. easy-language report
python tools/exploratory_report.py runs/<main run> --robust runs/<no-cap run> --loose runs/<10x run>
```

The `--snapshot` path must be absolute.

## 4. Published fingerprints (SHA-256)

| What | Value |
|---|---|
| Data snapshot 20261125T120000Z | `e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1` |
| **Registered (confirmatory) run 20261215T004757Z_confirmatory** (release 0.2.5 code, both AI models, Ollama 0.40.22; output fingerprint) | `31203694078f61b0cd1eb58fc4f78e4f57d8f735e65b126866e21ade3a28b1d7` |
| **Final exploratory run 20261214T144439Z_exploratory** (release 0.2.5 code, both AI models; output fingerprint) | `78e011ecf50832b56ac761e9786f6495cbe60ab5249b38820a995e3e7a94f91d` |
| Code and configuration fingerprint, release 0.2.5 | `e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659` |
| Earlier exploratory run 20261125T145720Z_exploratory (output fingerprint) | `0dd9a2f8bd37c38c887259245d137c6e8ae1edf63e12a90e90be95a401ae1ca7` |
| 10x-cap run 20261125T154132Z_exploratory_robust_cap10x | `0649a20a48e6e6cb1b982a6e569d4a442a79dc7a9416e158fc7e9743da7aafef` |
| No-cap run 20261125T160148Z_exploratory_robust_nocap | `47229b86cf30e29347b1c33db60cf55e6dbacb50b8a90aa11da360269507cefa` |

The final run was made with the release 0.2.5 code and reproduces the forecasts and scores of the 25 November
run exactly (largest difference in any WIS value: 0). The local AI step differed in one month for one model
(Llama kept step B's order 2 times instead of 3), which can happen between Ollama program versions even with the same model files (this run: Ollama 0.40.22; no H5 decision changed); small files
of the final run are in `results/exploratory_20261214/`.

The three 25 November runs were made with code fingerprint `d08b1bce07b1e3e285026d7be0cac170637425bc0277c780bdbe23e912ecd145`
(version 0.2.2). Later versions change only file headers, licence text and version numbers; check with
`python tools/compare_code_ignoring_headers.py <old folder> <new folder>`. The code fingerprint of this
version is printed by `python -m mews hash-code` and recorded in `MANIFEST.sha256` (line `# code_fingerprint`).

Re-running gives the same numbers on the same data, code, model digests and seed. Run timestamps and
run ids differ, so compare the tables and `verification.json`, not the run folder names.

## 5. What is not reproducible by design

- A fresh `python -m mews fetch` downloads today's files, which publishers may have revised; use the
  published snapshot to reproduce the published numbers.
- Everything from 2019 onward stayed locked until the preregistration was on OSF (14 December 2026); the
  registered run then used it once (15 December 2026).

## 6. Reproduce the registered results

```bash
python -m mews run --stage confirmatory --snapshot "$PWD/data/raw/20261125T120000Z"   # needs both AI models (section 2)
python -m mews verify-run runs/<run id>
python tools/collect_results.py runs/<run id> results/<name>
python tools/confirmatory_report.py runs/<run id> --out results/<name>/report --ollama-version 0.40.22
python tools/readme_results.py --confirmatory results/<name>
```

Start 3 of the registered run took 78 minutes on 4 CPUs, reusing the AI answers cached by the two stopped starts;
with no cache, the AI step alone takes several hours on a CPU. Its forecast and score tables must match `results/confirmatory_20261215/` byte for byte (check with
`sha256sum` against `results/confirmatory_20261215/COPIED_FROM_RUN.txt`).

## 7. Track-record page and live routine

```bash
python tools/build_site.py --out site results/confirmatory_20261215 --results-run results/confirmatory_20261215 \
  --now-issue live/practice/2026-12 --osf-url https://osf.io/24w5n --doi 10.17605/OSF.IO/24W5N \
  --results-osf https://osf.io/qrdeg --results-doi 10.17605/OSF.IO/QRDEG   # the public page
python tools/live_issue.py plan --month 2027-01   # what the monthly routine does that month (practice, live or none)
python tools/live_issue.py verify                 # re-check every sealed monthly issue
python tools/issue_report.py live/issues/2027-01 --pdf            # plain-language report of one issue
python tools/osf_register_issue.py live/issues/2027-01 --draft-only  # its OSF registration (needs OSF_TOKEN)
```
Rules: `docs/LIVE_PROTOCOL.md`.

## 8. Study 2 (worldwide routes, registered at https://osf.io/4th9d)

```bash
pip install -r requirements.txt -r global/requirements-study2.txt
python -m pytest tests global/tests                    # includes a test that the frozen study-2 code is unchanged
python global/live_global.py fingerprint               # must print 7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a
python global/live_global.py ready                     # registered, and the code matches the lock file
python global/run_study2.py fetch                      # fresh official data, sealed (data/raw/<time>_study2)
python global/run_study2.py prepare data/raw/SNAPSHOT work/global
# practice back-test on all years, one horizon at a time (the tables in global/results/dev_all_years_20261215)
python global/run_study2.py backtest data/raw/SNAPSHOT OUT --all-years --study1-run 20261215T004757Z_confirmatory --horizons 3
python tools/study2_dev_report.py BACKTEST_OUT REPORT_OUT  # the colour development report
python global/live_global.py verify                    # re-compute the seal of every study-2 issue
python tools/build_site_global.py                      # the public page of the worldwide routes (site/global)
python global/live_global.py test --interim            # labelled preview; the registered test runs once in June 2028
```

Fixed values: seed 20261029; settings `global/config/study2.yaml`; the 17 frozen policy dates
`global/config/policy_shocks.yaml`; development snapshot `20261215T023722Z_study2`
(`ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8`). Official sources change their files over time, so a
later download gives the same history only up to official revisions; the hash list of the development snapshot is in
the OSF registration. Rules: `docs/LIVE_PROTOCOL.md`, last section.
