# Sensitivity check: UK October 2026 with all 31 days (issue 29)

Registered run `20261215T004757Z_confirmatory`. The frozen UK file ends on 30 October 2026, so the registered data had October 2026 with 30 of 31 days (2,673 people). The later Home Office file `11_December_2026_Small_boats_-_time_series.ods` (SHA-256 `a18c3d587ea557b0...`, last day 2026-12-10) gives the whole month: 2,932. Only the scores of the 45 UK forecasts for October 2026 change; no forecast does. This check is secondary: the registered results stay as registered.

- Re-scoring with the registered code reproduces all 12 registered tests exactly: yes.
- Verdicts the same with the complete month: **yes**; every test's accept/reject the same: **yes**.
- UK 3-month skill against the simple benchmark: 66.1% registered, 66.0% with the complete month.

| Test | p (Holm) registered | p (Holm) complete month | Change in loss (registered) | (complete month) | Significant (reg. / complete) |
|---|---|---|---|---|---|
| H1_UK_CHANNEL | 4.91e-04 | 4.97e-04 | -0.661 | -0.660 | yes / yes |
| H1_CENTRAL_MED | 5.14e-04 | 5.14e-04 | -0.460 | -0.460 | yes / yes |
| H1_EASTERN_MED | 0.0070 | 0.0070 | -0.565 | -0.565 | yes / yes |
| H1_WESTERN_MED | 0.8020 | 0.8020 | -0.287 | -0.287 | no / no |
| H1_WESTERN_BALKANS | 0.0212 | 0.0212 | -0.581 | -0.581 | yes / yes |
| H1_US_SOUTHWEST | 0.0188 | 0.0188 | -0.575 | -0.575 | yes / yes |
| H2_POOLED | 1.0000 | 1.0000 | 0.057 | 0.057 | no / no |
| H3_SEA | 1.0000 | 1.0000 | -0.003 | -0.003 | no / no |
| H3_LAND | 5.14e-04 | 5.14e-04 | 0.003 | 0.003 | yes / yes |
| H4_ELASTICITY | 0.0045 | 0.0045 | n/a | n/a | yes / yes |
| H5_QWEN | 1.0000 | 1.0000 | 0.030 | 0.030 | no / no |
| H5_LLAMA | 1.0000 | 1.0000 | 0.014 | 0.014 | no / no |
