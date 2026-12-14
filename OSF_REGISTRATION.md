# OSF registration

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X  
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

> **In easy words:** the study plan is finished and ready to be locked in public on OSF. It is **not
> registered yet**. Until it is, nothing from 2019 onward is analysed and no live forecast is made. This
> page will hold the registration link and date once they exist; nothing here is filled in by guess.

| What | Value |
|---|---|
| Registration | NOT REGISTERED YET |
| DOI | not yet |
| Template to use | OSF Preregistration |
| Plan | `prereg/preregistration.md` (version 0.2.5) |
| Code and configuration fingerprint | see `MANIFEST.sha256`, line `# code_fingerprint` (`python -m mews hash-code`) |
| Frozen data snapshot | `20261125T120000Z`, fingerprint `e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1` (2019 onward downloaded only; never analysed) |
| Local AI model files | Qwen2.5 7B `sha256:845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`; Llama 3.1 8B `sha256:46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` |
| Lock file | `config/prereg_lock.yaml` is empty on purpose until OSF gives the link |
| Licence | code AGPL-3.0-only or commercial; documents and data outputs CC BY 4.0 |

## What happens next

1. **Register** the plan on OSF (steps: `prereg/OSF_SUBMISSION_GUIDE.md`). Upload the release zip, the plan and the
   snapshot `SHA256SUMS`.
2. Write the registration link, both fingerprints and the AI model digests into `config/prereg_lock.yaml`.
3. **Registered test:** one run on the locked years, `python -m mews run --stage confirmatory`. Write its run
   id into `config/prereg_lock.yaml` as `confirmatory_run`.
4. **Live stage:** sealed monthly forecasts and the public track record (`docs/LIVE_PROTOCOL.md`); the monthly
   workflow starts by itself once steps 1 to 3 are done.

Any change after registration is recorded in `docs/deviations.md`.

## Use of AI tools

The research idea, questions, hypotheses and design choices are the author's. The code and the plan were
written with help from an AI assistant (Claude, by Anthropic) under the author's direction and reviewed by the
author, who takes full responsibility.
