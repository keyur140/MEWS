# Study 2: one worldwide model, tested on the future (10 routes)

> **In easy words:** study 1 looked back at years that had been locked away. Study 2 looks **forward**. From January 2027
> one model forecasts 10 routes on three continents every month. Each forecast is sealed with SHA-256 and published
> before the real numbers exist, then checked in public when they come out. Nobody, the author included, can have
> seen the answers.

**Status:** registered on OSF on 15 December 2026 at 11:21 UTC, as its own registration, separate from study 1: **[osf.io/4th9d](https://osf.io/4th9d)**, DOI [10.17605/OSF.IO/4TH9D](https://doi.org/10.17605/OSF.IO/4TH9D). The plan and the code were frozen before submission; the link and the fingerprint are in `global/config/study2_lock.yaml`. <!-- STUDY2:STATUS -->

| What | Value |
|---|---|
| Plan | [preregistration_study2.md](https://github.com/keyur140/MEWS/blob/main/global/prereg/preregistration_study2.md), version 1.0, methods only |
| Scored routes (10) | UK English Channel · Central, Eastern and Western Mediterranean · Western Balkans · Atlantic route to the Canary Islands · EU eastern land border · US southwest land border · Mexico · Panama, Darién |
| Watch only | routes without a free official monthly series (for example Sahel, Gulf of Aden, Afghanistan to Iran and Pakistan): shown, never forecast or scored |
| The test | the 12 sealed monthly issues **2027-01 to 2027-12**, 3 months ahead; run once, on or after 1 June 2028 |
| Main model | `g_flat`: one worldwide model trained on every route (the author's choice) |
| Code fingerprint | `7e84967304d7aa74677fbef2bd8dbf2d483e3933aec5b9cb34bc4eb5753fab4a` (`python global/live_global.py fingerprint`; per-file list in [FINGERPRINT_study2.txt](https://github.com/keyur140/MEWS/blob/main/global/prereg/FINGERPRINT_study2.txt)) |
| Live page | **[keyur140.github.io/MEWS/global/](https://keyur140.github.io/MEWS/global/)**: this month's sealed forecasts for the 10 routes, the track record, the ledger of every issue and the 12 months of the test |
| Monthly routine | [live-global-monthly.yml](https://github.com/keyur140/MEWS/blob/main/.github/workflows/live-global-monthly.yml): runs on the 11th, 16th, 21st and 26th; refuses to seal a real issue unless the code matches the registered fingerprint |
| Practice issue | December 2026, sealed 15 December 2026 with all 10 routes; its OSF record: [osf.io/728kb](https://osf.io/728kb). Never counted |
| After 2027 | the monthly sealed forecasts continue without a break (descriptive, never part of the test) |

### The five registered questions (3 months ahead)

G1 is the main question and is tested alone at 5%. G2 to G5 are one family, corrected together (Holm, 5%).

| | Question | On practice data (2014 to 2026, seen by the author) |
|---|---|---|
| **G1 (main)** | Does the worldwide model beat the simple "same month last year" guess? | 36% closer (18% in 2014 to 2018, 46% from 2019) |
| G2 | Does adding a region level (Europe, the Americas, Africa-Asia) help? | no: 1% further |
| G3 | Do signals from neighbouring routes and 17 dated policy shocks help? | a tiny gain: 0.8% closer |
| G4 | Does one worldwide model beat a separate model for each route, on all 10 routes? | no: 4% closer when the months without a real own-route model are counted, 8% **further** against real own-route models |
| G5 | Do the 80% ranges hold more than 70% of the real numbers? (aim: 80% or more) | 79.5% inside; the 80% aim just missed |

The practice numbers are **not findings**. The author has seen those years; only the sealed 2027 forecasts count.

### Practice results at every horizon

![Practice results by horizon](https://raw.githubusercontent.com/keyur140/MEWS/main/global/results/dev_all_years_20261215/figures/horizons.png)

| Months ahead | Worldwide model against the simple guess | Each route's own model | Real numbers inside the 80% range |
|---|---|---|---|
| 1 | 61% closer | 54% closer | 80% |
| **3 (registered)** | **38% closer** | 34% closer | 80% |
| 6 | 20% closer | 15% closer | 84% |
| 12 | 10% further | 18% further | 80% |

(Typical error over all route-months. The G1 test first averages the routes inside each month, which gives 36% at 3 months.)

![Practice results by route, 3 months ahead](https://raw.githubusercontent.com/keyur140/MEWS/main/global/results/dev_all_years_20261215/figures/routes_3m.png)

![Worldwide model against each route's own model](https://raw.githubusercontent.com/keyur140/MEWS/main/global/results/dev_all_years_20261215/figures/worldwide_vs_own_model.png)

Full tables, the colour report (PDF) and every figure: [global/results/dev_all_years_20261215](https://github.com/keyur140/MEWS/tree/main/global/results/dev_all_years_20261215).

### Honest limits, said before the test

- At 12 months the model was **worse** than the simple guess on practice data. The test uses 3 months.
- G2 and G4 were not supported on practice data and are registered anyway, as honest tests.
- 12 monthly issues are a small sample. On practice data a 12-month window gave G1 a clear result in about 60% of
  windows (91% of windows from 2019). A "not supported" result for G2 to G5 will be weak evidence of no effect.
- Complete months only: a route's newest month is left out while it is unfinished or not yet reported, and every
  month left out is listed in the issue.
- The 17 policy-shock dates are frozen for the 12 scored issues. The main model does not use them.

## How one monthly issue works

```mermaid
flowchart LR
    A["Fresh official data<br/>sealed with SHA-256"] --> B["Complete months only"]
    B --> C["8 models, 10 routes<br/>1, 3, 6, 12 months<br/>(24 as an outlook)"]
    C --> D["Sealed issue<br/>published at once"]
    D --> E["3 months later:<br/>scored with the first<br/>official numbers"]
    E --> F["Public ledger<br/>and track record"]
```

- An issue can be sealed only inside its own month, and only once. A missed month stays missed.
- Before the 21st an issue needs all 10 routes; from the 21st it goes out with the routes available and lists the missing ones.
- A forecast counts only if its target month had not ended when the issue was sealed.
- Each forecast is scored once, with data downloaded 3 months after its target month; later revisions do not change the score.

## The frozen policy dates

![The 17 frozen policy shocks](https://raw.githubusercontent.com/keyur140/MEWS/main/global/results/dev_all_years_20261215/figures/policy_shocks.png)

All 17 dates were checked against official or reliable sources on 14 December 2026 (14 confirmed; 3 have no single
official date and are marked approximate): [policy_shocks.yaml](https://github.com/keyur140/MEWS/blob/main/global/config/policy_shocks.yaml).

## More

- Earlier practice runs (2014 to 2018 only): [[Results so far|Results-so-far]].
- Wider design (18 routes, data tiers, backup sources): [DESIGN.md](https://github.com/keyur140/MEWS/blob/main/global/DESIGN.md).
- The live page shows the worldwide routes once study 2 is registered: [[Live page and ledger|Live-page]].
