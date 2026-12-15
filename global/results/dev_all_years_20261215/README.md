# Study 2 development back-test, all years (2014-01 to 2026-11)

Run after study 1's registered test (run 20261215T004757Z_confirmatory) had finished, so study 1's hold-out was not touched.
Snapshot `20261215T023722Z_study2` (fingerprint ddfbe7d888398cdcfeed2b91ac752dc3f4ae53a76899f932c6f5fe20e7624ce8), 10 routes, 155 forecast months.

| Horizon | Main model (gr_flat) vs "same month last year" | 80% range coverage |
|---|---|---|
| 1 month | 56% closer | 78% |
| 3 months (registered horizon) | 36% closer | 81% |
| 6 months | 20% closer | 82% |
| 12 months | 6% further | 79% |

Tests on this practice data (G1 alone, G2-G5 Holm): G1 yes (p < 0.001), G2 no (+1%, p = 0.62), G3 yes (-0.8%, Holm p = 0.033), G4 yes (-48%), G5 yes (81% inside).
These are development results on data the author has seen, not findings. The colour report is `MEWS_study2_development_report.pdf` (made by `global/study2_report.py`).
Command: `python global/run_study2.py backtest data/raw/20261215T023722Z_study2 OUT --all-years --study1-run 20261215T004757Z_confirmatory --horizons H`.
