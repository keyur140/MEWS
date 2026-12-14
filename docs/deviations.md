# Deviations from the preregistration

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

List here, with date and reason, any change made after the OSF preregistration was submitted
(code, configuration, data sources, analysis). Each confirmatory report must link this file.

| Date | What changed | Why | Effect on results |
| --- | --- | --- | --- |
| 2026-12-14 | None to the method. Disclosure: the first start of the confirmatory run (`20261214T155205Z_confirmatory`, 15:52 UTC) was stopped at 17:06 UTC when the cloud machine running it was paused, during the AI ranking step (decision month 2020-01). By then it had written the forecast backtest tables (forecasts and scores) to disk, but no hypothesis tests and no report; those tables were not opened or read by anyone. The run was started again unchanged at 19:41 UTC (`20261214T194135Z_confirmatory`); that run is the registered one. The partial folder and its log are kept with the run files. | Machine paused, not a choice | None: no test was computed and no partial table was looked at. With fixed seeds and pinned code, data and model digests the restart repeats the same calculation; the SHA-256 of the two forecast tables is compared and reported below |
