# Study 2 development back-test, all years (2014-01 to 2026-11)

Run after study 1's registered test (run 20261215T004757Z_confirmatory) had finished, so study 1's hold-out was not touched.
Snapshot `20261215T023722Z_study2` (fingerprint ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8), 10 routes, 155 forecast months,
complete months only (the Frontex zeros for October 2026 on two routes and the unfinished UK month are left out).
These are development results on data the author has seen, not findings.

| Horizon | Main model (`g_flat`, worldwide) vs "same month last year" | Own-route model (`single`) | 80% range coverage of the main model |
|---|---|---|---|
| 1 month | 61% closer | 54% closer | 80% |
| 3 months (registered horizon) | 38% closer | 34% closer | 80% |
| 6 months | 20% closer | 15% closer | 84% |
| 12 months | 10% further | 18% further | 80% |

(Typical error ratio over all route-months; the G1 test below first averages the routes inside each month, which gives 36% at 3 months. `single` is the seasonal naive forecast where a route had fewer than 60 training rows.)

## The five questions on this practice data (3 months ahead; G1 alone, G2-G5 Holm)

| | Question | Result | Supported on practice data |
|---|---|---|---|
| G1 | Main model beats the seasonal naive benchmark | 36% closer (p 8.7e-07) | yes |
| G2 | Worldwide + region beats worldwide | 1% further (Holm p 0.63) | no |
| G3 | Neighbour and policy signals help | 1% closer (Holm p 0.048) | yes, tiny |
| G4 | Worldwide model beats each route's own model (all 10 routes) | 4% closer (Holm p 0.49); against real own-route models only: 8% further (p 0.89) | no |
| G5 | 80% ranges hold more than 70% of real numbers (aim: 80% or more) | 79.5% inside (Holm p 0.002); aim just missed | yes |

Note on `meta_all_h3.json`: the 3-month back-test was started before the author chose the main model, so its copy of the
settings still names `gr_flat` as `primary_model`. That setting is not used when forecasts are made (every back-test
computes all eight models); the tests in `report_manifest.json` were computed afterwards with the registered settings
(`g_flat`, G4 on all 10 routes, G5 one-sided above 70%).

Files: `summary_all_h*.csv` (every model, route and horizon), `report_manifest.json` (every number in the report), `figures/`,
`MEWS_study2_development_report.pdf` (made by `tools/study2_dev_report.py`).
Command: `python global/run_study2.py backtest data/raw/20261215T023722Z_study2 OUT --all-years --study1-run 20261215T004757Z_confirmatory --horizons H`.
