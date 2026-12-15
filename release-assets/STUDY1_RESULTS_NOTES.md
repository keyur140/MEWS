## MEWS study 1: registered results (15 December 2026)

**In easy words:** MEWS forecasts how many people will cross six irregular border routes in the coming months. The plan was
registered on OSF first, the years from 2019 were kept locked, and then the test was run once. **Two of the five
registered questions were supported:** three months ahead the forecasts beat the simple "same month last year" guess on
all six routes (29% to 66% smaller errors; strong evidence on five of them, H1), and months with more crossings had more
recorded dead and missing (H4). One shared model for all routes (H2), sea weather (H3) and two local AI models (H5) did not help.

| | Link |
|---|---|
| Results registration (this release is a copy of it) | https://osf.io/qrdeg · DOI [10.17605/OSF.IO/QRDEG](https://doi.org/10.17605/OSF.IO/QRDEG) |
| Preregistration (the plan, registered first) | https://osf.io/24w5n · DOI [10.17605/OSF.IO/24W5N](https://doi.org/10.17605/OSF.IO/24W5N) |
| Easy-language colour report | `MEWS_registered_results_report.pdf` (attached) |
| Live page: forecasts and track record | https://keyur140.github.io/MEWS/ |

- Registered run `20261215T004757Z_confirmatory`, output fingerprint `31203694078f61b0cd1eb58fc4f78e4f57d8f735e65b126866e21ade3a28b1d7`;
  14 integrity checks: 13 passed, 0 failed, 1 not applicable.
- Code fingerprint `e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659` (the registered code, release v0.2.5);
  frozen data snapshot `20261125T120000Z`, fingerprint `e792ee5d9d012f7fc4d6854cff8e34d205436bafb9a310d46b710d2b02a96cf1`.
- Disclosures: the run was started three times because the cloud machine paused twice (both stopped starts attached;
  the forecast tables are identical); and a check made after the run (the UK file of the frozen data stops on
  30 October 2026; with the full month every test decision and every answer is the same). See `deviations.md`.

The results were published in this repository at commit `b138851` (pull request 5: results and the check made after the
run); this release's tag points at the main branch when the copy was made, which holds the same results.

**Every attached file was downloaded from the public OSF registration by this repository's workflow
(`.github/workflows/release-study1-results.yml`) and matched its SHA-256 there.** Check it yourself:
`sha256sum -c SHA256SUMS` in a folder with all the files. The raw data files keep their publishers' terms
(`DATA_SNAPSHOT_LICENCES.md`; FAO data are non-commercial only).

Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · MSc Artificial Intelligence student,
Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK. Conducted independently;
not an official Brunel University London project.

Written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author.
