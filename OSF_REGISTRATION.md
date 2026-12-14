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
| Confirmatory run | CONFIRMATORY_RUN_PLACEHOLDER |
| Raw data snapshot | not archived on OSF (some sources limit redistribution); attach `MEWS_data_snapshot_20261125T120000Z.zip` to the GitHub release v0.2.5 with `DATA_SNAPSHOT_LICENCES.md` |
| Licence | code AGPL-3.0-only or commercial; documents and data outputs CC BY 4.0 |

## What happens next

1. Done: **registered** the plan on OSF (draft built and files uploaded by `tools/osf_prereg.py`).
2. Done: wrote the registration link, both fingerprints and the AI model digests into `config/prereg_lock.yaml`.
3. Done: **registered test**, one run on the locked years, `python -m mews run --stage confirmatory`; its run id is
   `confirmatory_run` in `config/prereg_lock.yaml`.
4. **Live stage:** sealed monthly forecasts and the public track record (`docs/LIVE_PROTOCOL.md`); the monthly
   workflow starts by itself once steps 1 to 3 are done.

Any change after registration is recorded in `docs/deviations.md`.

## Use of AI tools

The research idea, questions, hypotheses and design choices are the author's. The code and the plan were
written with help from an AI assistant (Claude, by Anthropic) under the author's direction and reviewed by the
author, who takes full responsibility.
