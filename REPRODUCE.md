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
- Everything from 2019 onward stays locked until the preregistration is on OSF.

## 6. Track-record page and live routine

```bash
python tools/build_site.py --out site runs/<main run> [runs/<global run>]   # the public page, one self-contained file
python tools/readme_results.py runs/<main run> --global-run runs/<global run> --guard global/results/guard_summary.csv
python tools/live_issue.py ready     # may the live stage start? (no, until registered and the registered test is run)
python tools/live_issue.py verify    # re-check every sealed monthly issue
```
Rules: `docs/LIVE_PROTOCOL.md`.
