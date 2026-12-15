# MEWS readiness check (2026-12-14, release 0.2.5)

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X) · KP26 Research Lab  
Prepared with an AI assistant (see `AUTHORS.yaml`, `ai_use`); every number below was read from the files.

## Study 1 (six routes): READY to register on OSF

| Check | Result |
|---|---|
| Tests | 57 of 57 pass (44 study 1 and tools, 13 global) |
| Code fingerprint (release 0.2.5) | `e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659` |
| Data snapshot `20261125T120000Z` | verified, `e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1` |
| Final exploratory run `20261214T144439Z_exploratory` | made on the 0.2.5 code with both AI models; 14 checks run, 0 failed, 1 skipped; output fingerprint `78e011ecf50832b56ac761e9786f6495cbe60ab5249b38820a995e3e7a94f91d` |
| Same numbers as the 25 November run | yes: forecasts and scores identical; one AI answer differed (issue 25) |
| Clean install from the zip | passed in a fresh environment |
| Policy dates | all five checked against sources, links added, no date changed (issue 23) |
| File manifest | every file matches `MANIFEST.sha256` |
| Preregistration | section 3.2 holds the real fingerprints; section 5.10 (live stage) added; no placeholder left |
| `config/prereg_lock.yaml` | empty on purpose (NOT FROZEN) until OSF gives the link |
| Issues log | 25 issues, 0 open |
| 2019 and later data | never analysed |

What the registration says plainly: on the practice years H2 and H4 were supported and H1, H3 and H5 were not;
the Central Mediterranean result depends on the safety cap (significant at 3x, not at 10x); the UK route is
confirmatory-only.

## Steps

1. **OSF:** register the plan (`prereg/OSF_SUBMISSION_GUIDE.md`, start at step 6) with the release zip, the plan,
   the reports and the snapshot `SHA256SUMS`.
2. Put the registration link and fingerprints into `config/prereg_lock.yaml` and `OSF_REGISTRATION.md`.
3. Run the registered test once: `python -m mews run --stage confirmatory` (needs both local AI models).
4. The monthly live routine then starts by itself (`docs/LIVE_PROTOCOL.md`).

## GitHub

Repository: https://github.com/keyur140/MEWS. One-time setup by the author: Settings, Pages, Source
"GitHub Actions", so the track-record page is published. Data snapshots and full run folders go to OSF or a
GitHub Release, not into the repository.

## Study 2 (worldwide, 10 routes): REGISTERED 2026-12-15, https://osf.io/4th9d

| Check | Result |
|---|---|
| Tests | 76 of 76 pass (study 1, tools and study 2), including a test that the frozen study-2 code is unchanged |
| Study-2 code fingerprint | `7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a` (`global/prereg/FINGERPRINT_study2.txt`) |
| Study-1 code fingerprint | unchanged, `e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659` |
| Development snapshot `20261215T023722Z_study2` | sealed, `ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8` |
| Plan | `global/prereg/preregistration_study2.md` version 1.0; every statement checked against the frozen code and settings |
| Author's choices | main model, test families, G4 on all 10 routes, G5 rule, frozen policy dates, complete months only: all made by the author on 15 December 2026 and written in the plan |
| Practice issue, dry run | all 10 routes sealed (400 forecast rows), no route missing, every seal verified, months left out listed |
| Policy dates | all 17 checked against sources (14 confirmed, 3 approximate), frozen for the 12 scored issues |
| Practice results | `global/results/dev_all_years_20261215/` (all four horizons, corrected data) |
| `global/config/study2_lock.yaml` | filled after registration: OSF link, fingerprint, scored issues 2027-01 to 2027-12 and the 10 scored routes |
| Study-1 hold-out | not touched before study 1's registered test |

What the registration says plainly: on practice data G1, G3 and G5 were supported and G2 and G4 were not; at 12
months the model was worse than the simple benchmark; 12 monthly issues are a small sample (issues 31 to 35).

## Before any paid licence

Check the UK student-visa rules on self-employment and business income with the university's international
student advice team before selling a commercial licence.
