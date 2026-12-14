# How to submit the preregistration on OSF (step by step)

Author: KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK  
Contact: kp26.research.lab@gmail.com  
*Conducted independently; not an official Brunel University London project.*

1. Run `python -m mews fetch`. Copy the **snapshot fingerprint** it prints.
2. Run `python -m mews run` (exploratory). Read `reports/report.pdf`, `tables/data_quality.json` and
   `tables/power_analysis.json`. Fix data problems now, not later.
3. Review the author-judgement items: origin countries per route (`config/config.yaml`), policy event dates
   and source links (`config/policy_events.yaml`), evidence ratings (`config/policy_options.yaml`).
4. If you changed anything, fetch again only if data changed, then run `python -m mews hash-code`.
5. Paste both fingerprints into section 3.2 of `prereg/preregistration.md`.
6. On https://osf.io create a project, upload the code zip, `SHA256SUMS` of the snapshot and the
   preregistration text, then create a registration (template: "Preregistration in Social Psychology" or
   "OSF Preregistration"; the secondary-data template fits best if available) and paste the sections.
7. After OSF confirms, put the OSF link and both fingerprints into `config/prereg_lock.yaml`. That file is
   excluded from the code fingerprint, so filling it in changes nothing else.
8. Run `python -m mews run --stage confirmatory` once.
9. Write that run's id into `config/prereg_lock.yaml` as `confirmatory_run: "<run id>"` and record the link and date
   in `OSF_REGISTRATION.md`. From then on the monthly live routine (`docs/LIVE_PROTOCOL.md`,
   `.github/workflows/live-monthly.yml`) seals and checks forecasts by itself.

Note for version 0.2.5: steps 1, 2, 4 and 5 are already done. Section 3.2 of the preregistration holds the real
snapshot, code and AI-model fingerprints, so you can start at step 6.
