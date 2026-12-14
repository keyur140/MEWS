# Impact: what this project can change

- **Fewer deaths at sea:** rescue services can see months with high expected crossings and calm-weather windows, and get ready in time.
- **Planning instead of panic:** governments can prepare reception places, asylum staff and budgets before a surge.
- **Better policy choices:** what-if scenarios show how legal routes, faster asylum decisions or aid in origin countries could change crossings and deaths.
- **Help at the source:** briefs show which pressures are rising in each origin country (conflict, prices, jobs, governance) and which options have the strongest evidence.
- **Open science:** anyone can rerun every number and check the hashes. To our knowledge, no open, preregistered system yet forecasts crossings and deaths together across several routes.
- **A fair test of AI:** it tests, under preregistration, whether two free local AI models can improve an early-warning list when every country name, year and month is hidden from them, so they cannot "remember" history. Most AI forecasting claims skip this check.
- **Checks itself:** every run stops if any input could see the future, and checks its own numbers three different ways before writing a report.

Known problems and what was done about each are listed in [ISSUES.md](https://github.com/keyur140/MEWS/blob/main/ISSUES.md).

Honest limits: MEWS supports decisions, it does not make them. Long forecasts are uncertain, and the system
shows how far ahead it still beats a simple guess. Official counts are detections, not every crossing.

The full plain-language explainer, including what recognition this work can bring, is in
[docs/MEWS_Impact_and_Recognition.pdf](https://github.com/keyur140/MEWS/blob/main/docs/MEWS_Impact_and_Recognition.pdf).

## Responsible use

MEWS works only with monthly totals by route and country. It never collects, stores or infers anything about individual people, and it is not a border-control or surveillance tool. Forecasts are for preparedness (rescue, reception, protection). See [RESPONSIBLE_USE.md](https://github.com/keyur140/MEWS/blob/main/RESPONSIBLE_USE.md).
