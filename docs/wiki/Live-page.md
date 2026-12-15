<p align="center"><a href="https://keyur140.github.io/MEWS/"><img alt="LIVE PAGE: forecasts and track record" src="https://img.shields.io/badge/LIVE%20PAGE-forecasts%20and%20track%20record-257DE0?style=for-the-badge" height="44"></a></p>

# Live page and ledger

**Link:** https://keyur140.github.io/MEWS/ (also at the top right of the repository, under "About").  
**Worldwide routes (study 2):** https://keyur140.github.io/MEWS/global/ (also the last tab of the main page).

> **In easy words:** once a month MEWS makes its forecasts, locks them with a fingerprint and publishes them **before** the real numbers exist. When the official number comes out, the page shows the forecast next to it: inside the range, higher, or lower. Misses stay on the page for ever.

## What you see on the page

- **Easy view:** one card per route with a traffic-light style sentence, the middle forecast and the range.
- **Expert view:** every horizon (1, 3, 6, 12 months, and a 24-month outlook), scores against the simple benchmark, and coverage of the ranges.
- **Ledger:** one row per sealed monthly issue: month, time sealed, the seal fingerprint (SHA-256), number of routes, and a check that the seal is still intact. Anyone can download an issue and recompute the fingerprint.

## The rules (fixed in advance)

| Rule | What it means |
|---|---|
| Sealed before the month | A month's forecasts are fingerprinted and committed to the public repository before the forecast months happen. |
| Never re-made | A sealed issue is never made again or changed; the tool refuses. |
| Waiting rule | A forecast for month T is checked only with data downloaded on or after the first day of T + 3 months, and that first check is kept for ever (official numbers are often corrected for a few weeks). |
| Everything shown | Every route, every month, every miss. |
| Practice issues | Marked PRACTICE and never counted. |

## Which routes

- **Study 1 (registered):** UK Channel, Central, Eastern and Western Mediterranean, Western Balkans, US southwest border. Rules: [docs/LIVE_PROTOCOL.md](https://github.com/keyur140/MEWS/blob/main/docs/LIVE_PROTOCOL.md).
- **Study 2 (worldwide, registered 15 December 2026, [osf.io/4th9d](https://osf.io/4th9d)):** 10 scored routes: the six of study 1 plus the Atlantic route to the Canary Islands, the EU eastern land border, Mexico and the Darién Gap. Its own page, https://keyur140.github.io/MEWS/global/, has the same parts: Now, Track record, Ledger, The test (the 12 issues of 2027 and the five registered questions) and Proof. Its sealed issues are in `live/global/` (a practice issue for December 2026, counted issues from January 2027). Routes without monthly crossing numbers are shown as "watch only". The monthly forecasts keep running without a break when study 2 joins.

## Tools

- Study 1: `python tools/live_issue.py issue|score|verify|ready`
- Study 2: `python global/live_global.py issue|score|verify|ledger|fingerprint|ready|test`
- Page: `python tools/build_site.py --out site RUN_DIR ...` (published by GitHub Actions)
