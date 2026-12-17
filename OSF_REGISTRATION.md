# OSF registration

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X  
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

> **In easy words:** the study plan was locked in public on OSF on 14 December 2026 at 15:48 UTC, before
> anything from 2019 onward was analysed. The registered test was then run once, with the exact code, data and
> AI models named in the plan. Every value on this page is copied from OSF or from the run files.

| What | Value |
|---|---|
| Registration | https://osf.io/24w5n |
| Registered | 2026-12-14 15:48:53 UTC (submitted by the author; approved and public the same day) |
| DOI | https://doi.org/10.17605/OSF.IO/24W5N |
| Template | OSF Secondary Data Preregistration (version 3), all answers copied from the plan |
| Files archived with it | release zip `MEWS-0.2.5.zip` (`fbeda8fd...9bf5`), `preregistration.md` (`284e1b93...3684`), final exploratory report and run zip, snapshot `SHA256SUMS`, `MANIFEST.sha256`, `SHA256SUMS_v0.2.5`, `REPRODUCE.md`, `CHANGELOG.md`, `LIVE_PROTOCOL.md`, `READINESS.md`: 11 files, each SHA-256 on OSF checked equal to the local file |
| Plan | `prereg/preregistration.md` (version 0.2.5) |
| Code and configuration fingerprint | see `MANIFEST.sha256`, line `# code_fingerprint` (`python -m mews hash-code`) |
| Frozen data snapshot | `20261125T120000Z`, fingerprint `e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1` (2019 onward downloaded only; never analysed) |
| Local AI model files | Qwen2.5 7B `sha256:845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`; Llama 3.1 8B `sha256:46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` |
| Lock file | `config/prereg_lock.yaml`: OSF link, both fingerprints and both AI model digests (filled after registration; outside the code fingerprint, which is unchanged) |
| Confirmatory run | `20261215T004757Z_confirmatory`, run once on 15 Dec 2026 (00:47 to 02:05 UTC) with the registered code, snapshot and both AI models; output fingerprint `31203694078f61b0cd1eb58fc4f78e4f57d8f735e65b126866e21ade3a28b1d7`; 14 integrity checks: 13 passed, 0 failed, 1 not applicable. The cloud machine was paused twice, so it was started three times; the forecast and score tables were identical in all three starts (`docs/deviations.md`). Results: [results/confirmatory_20261215](results/confirmatory_20261215) |
| Raw data snapshot | not in this registration (OSF registrations cannot take files after submission). The author chose to publish it with the results: `MEWS_data_snapshot_20261125T120000Z.zip` (SHA-256 `2b050e71bda308ed0550ecc7406a1ac4cb40bcc7c24e755abad9b5847dad8172`) is in the results registration [osf.io/qrdeg](https://osf.io/qrdeg) with `DATA_SNAPSHOT_LICENCES.md`, and is copied from there to the GitHub release v0.2.5 (`.github/workflows/release-study1-results.yml` downloads it from OSF and checks its SHA-256) |
| Licence | code AGPL-3.0-only or commercial; documents and data outputs CC BY 4.0 |

## What happens next

1. Done: **registered** the plan on OSF (draft built and files uploaded by `tools/osf_prereg.py`).
2. Done: wrote the registration link, both fingerprints and the AI model digests into `config/prereg_lock.yaml`.
3. Done: **registered test**, one run on the locked years, `python -m mews run --stage confirmatory`; its run id is
   `confirmatory_run` in `config/prereg_lock.yaml`.
4. **Live stage:** sealed monthly forecasts and the public track record (`docs/LIVE_PROTOCOL.md`). Counted issues
   start in January 2027, the month after the registered test; the monthly workflow checks this by itself
   (`python tools/live_issue.py ready --month YYYY-MM`). December 2026 gets a practice issue only, which is never counted.
   Done: the December 2026 practice issue was sealed by the routine on 15 December 2026 and registered on OSF as
   its own public registration, **https://osf.io/hzkad** (DOI 10.17605/OSF.IO/HZKAD; 9 files, each checked by SHA-256; record in
   `live/practice/2026-12_osf_registration.json`). From January 2027 the routine registers each issue by itself
   with the repository secret `OSF_TOKEN` (set, and checked by a dry run on 15 December 2026).
   **Live page:** https://keyur140.github.io/MEWS/ shows the newest sealed forecasts, every earlier issue with its
   seal and OSF link (Ledger) and the track record month by month. The link is written into every issue's report,
   GitHub release and OSF registration, so anyone who finds one issue finds all of them.

## Registered results (15 December 2026)

> **In easy words:** two of the five registered questions were supported. Three months ahead, the main model beat
> the simple "same month last year" guess on every route, with strong evidence on five of the six (H1, supported).
> Months with more crossings had more recorded dead and missing (H4, supported). One shared model for all routes
> (H2), sea weather (H3) and the two local AI models (H5) did not help. Full numbers: the README and
> [the colour report](results/confirmatory_20261215/report/MEWS_registered_results_report.pdf).

| Question | Registered result |
|---|---|
| H1 beats the benchmark 3 months ahead on at least 4 of 6 routes | **supported**: 5 of 6 routes significant (not the Western Mediterranean) |
| H2 one pooled model spots surge months better | not supported |
| H3 sea weather helps sea routes, not land routes | not supported (no gain on sea routes) |
| H4 more crossings, more recorded deaths | **supported**: elasticity 0.34 (95% CI 0.20 to 0.47) |
| H5 local AI with names hidden improves the early-warning list | not supported (neither Qwen nor Llama) |

The 12 tests were corrected together (Holm, 5%). Every number is in `results/confirmatory_20261215/tables/hypothesis_tests.json`.
Check made after the run (issue 29): the frozen UK file stops on 30 October 2026, so the last UK month had 30 of 31 days; with the full month all 12 test decisions and all five answers are the same ([sensitivity check](results/confirmatory_20261215/sensitivity_uk_oct2026.md)).
**Results registration:** [osf.io/qrdeg](https://osf.io/qrdeg), DOI [10.17605/OSF.IO/QRDEG](https://doi.org/10.17605/OSF.IO/QRDEG) (Open-Ended registration; submitted 15 December 2026 at 08:28 UTC, public the same morning). Its 15 files: the full registered run, the two stopped starts, the easy-language and the technical report, the 12 tests, the second check of the run, the check made after the run (issue 29), `deviations.md`, the raw data snapshot with its licence note, the repository at commit `4a1f53d`, a read-me and `SHA256SUMS`. Each SHA-256 on OSF was checked equal to the local file, before and after OSF archived them. A copy is the GitHub release `study1-results`, made by `.github/workflows/release-study1-results.yml`, which downloads every file from OSF and checks its SHA-256.

Any change after registration is recorded in `docs/deviations.md`.

## Study 2: one worldwide model, tested on the future

> **In easy words:** study 2 is a separate registration. Its plan and code were frozen on 15 December 2026, before
> any of its test data exist: the test uses the 12 monthly forecast issues of 2027, each sealed before the real
> numbers are published.

| What | Value |
|---|---|
| Registration | https://osf.io/4th9d <!-- STUDY2:OSF --> |
| Registered | 2026-12-15 11:21:59 UTC (submitted by the author's decision; public once the author approves OSF's email, or by itself after 48 hours) |
| DOI | https://doi.org/10.17605/OSF.IO/4TH9D (active once the registration is public) |
| Template | OSF Secondary Data Preregistration (version 3), all answers copied from the plan (`tools/osf_prereg_study2.py`) |
| Plan | `global/prereg/preregistration_study2.md` (version 1.0), SHA-256 `45ad9118c4f536e7b5c23880dbb3180b8b4d8401cd3337e2cd8a30683e6de21e` |
| Study-2 code fingerprint | `7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a` (`python global/live_global.py fingerprint`; `global/prereg/FINGERPRINT_study2.txt`) |
| Development snapshot | `20261215T023722Z_study2`, fingerprint `ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8`; raw files are not redistributed (some sources forbid it), the hash list is |
| Files archived with it | the plan, `FINGERPRINT_study2.txt`, the snapshot hash list, the colour development report (PDF), the practice tables and figures (zip) and the repository at commit `615e06f` (zip): 6 files, each SHA-256 on OSF checked equal to the local file |
| Scored issues | 2027-01 to 2027-12, 3 months ahead, 10 routes; registered test run once on or after 1 June 2028 |
| Lock file | `global/config/study2_lock.yaml` (outside the code fingerprint); a real issue is refused without it |
| Practice issue, December 2026 | sealed by the GitHub routine on 2026-12-15 at 17:05 UTC (all 10 routes, 400 forecast rows, seal `b8a38d7afe7f8501f4136b21f677714bc3c14f6ac5d490853c6f442b262d4e3e`); its own OSF registration: https://osf.io/728kb (registered 2026-12-15 19:56 UTC; the 4 sealed files archived, each SHA-256 checked). Never counted |
| Monthly issues | each sealed issue is registered on OSF as its own public registration by the monthly routine (`tools/osf_register_issue.py --study2`; record in `live/global/<kind>/YYYY-MM_osf_registration.json`) |
| Licence | code AGPL-3.0-only or commercial; documents and data outputs CC BY 4.0 |

## Use of AI tools

The research idea, questions, hypotheses and design choices are the author's. The code and the plan were
written with help from an AI assistant (Claude, by Anthropic) under the author's direction and reviewed by the
author, who takes full responsibility.
