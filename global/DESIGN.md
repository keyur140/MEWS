# MEWS Global: design (study 2)

KP26 Research Lab · Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; KP26 Research Lab, London, UK
*Conducted independently; not an official Brunel University London project.* · Licence: AGPL-3.0-only (code), CC BY 4.0 (text)

Status: design note of 2026-12-14, kept as the record of the wider idea. **The registered plan is
[prereg/preregistration_study2.md](prereg/preregistration_study2.md) (registered 2026-12-15, https://osf.io/6g9h8); where the two differ, the plan
wins.** The main differences: 10 routes are scored (the others are watch only); the models are the study-1 ensemble
trained worldwide, by region and by route (no new hierarchical model); no range widening is applied (section 5,
"Honest ranges", was not adopted); all 17 policy-shock dates were checked on 2026-12-14 and are frozen.
Nothing here changes the preregistered 6-route study (study 1): this folder is outside the study-1 code fingerprint.

## 1. Purpose
A humanitarian early-warning system for dangerous irregular journeys worldwide: where crossings and
deaths are likely to rise, so that rescue, reception and protection can be ready in time. Aggregate
monthly numbers per route only. It is not a surveillance tool and has no code to find, track or
identify people.

## 2. Order of work (keeps both studies clean)
1. Register study 1 (6 routes) on OSF. Its locked period (2019 onward for those routes) stays unseen.
2. Run study 1's confirmatory test once and publish it.
3. Only then develop study 2 on all data up to that date.
4. Register study 2 with a **prospective** test: forecasts are written and fingerprinted every month
   from the registration date, then scored when the official numbers come out (for example 12 months).
   No one can have seen those months, which is the strongest test possible.

## 3. Routes (global/config/routes.yaml)
18 routes: the 6 of study 1 plus the Atlantic (Canary Islands), EU eastern land border, Mexico southern
border, Darién Gap, Caribbean, central Sahel (Agadez), Eastern route (Horn of Africa to Yemen), Southern
route (to South Africa), Andaman Sea, Afghanistan to Iran/Pakistan, Central Asia to Russia, and routes to
Australia. Each has an approximate study area (polygon, used only to assign area data such as weather,
fires and conflict events), origin countries, a data tier and its neighbour routes.

Data tiers, honestly:
- **A** (7 routes): official monthly crossings since 2014 or earlier: full forecasts.
- **B** (5, including the Darién Gap, whose monthly numbers start in 2020): monthly series that start later (2016 to 2018) or come from monitoring points: forecasts
  with wider ranges, borrowing strength from tier A.
- **C** (6): no reliable monthly crossing series in free data (Caribbean, Southern route, Andaman Sea,
  Central Asia, Australia): deaths, displacement and push-factor watch list only, no crossing forecast.
  A route moves up a tier when a monthly official series is found.

## 4. No single point of failure (global/config/sources.yaml)
Every data strand has a chain: main source, backups, and a manual file as the last link, so a run never
depends on one website. The chain runner (`mews_global/chain.py`) tries each source, checks the answer
(not empty, right columns, no negative counts), records every attempt, and uses the first good one.
Using a backup starts a new series segment (`series_break`), because two agencies rarely count the same
way; where both overlap, the difference is measured and reported. A health check
(`python -m mews_global probe`) shows which sources answer before a run needs them.

| Strand | Chain |
|---|---|
| Deaths | IOM Missing Migrants (HDX) → IOM site → manual |
| Conflict | UCDP GED → UCDP on HDX → GDELT counts → ACLED aggregates (non-commercial only) → manual |
| Displacement | IDMC (HDX) → IOM DTM (HDX) → manual |
| Food prices | WFP (HDX) → FAOSTAT (HDX) → FAO index → manual |
| Economy | World Bank → IMF → manual |
| Weather | Open-Meteo → NASA POWER → manual |
| Fires | NASA FIRMS (free key), counted per route area per month → manual |

ACLED's terms do not allow commercial use, so ACLED is used only in the open research outputs and
never in commercially licensed deliveries. UCDP (CC BY 4.0) is the main conflict source.
Satellite data are used only as counts per route area (fires). Camp sizes or locations are not
estimated, because that could help someone find and target people.

## 5. Model upgrades
- **Hierarchical model:** one global baseline with regional and route adjustments (partial pooling).
  Study 1 already has a hierarchical negative binomial model and showed pooling beats one model per
  route (H2); study 2 extends it to 18 routes with a region level.
- **Transfer to data-poor routes:** tier B routes start from the global and regional effects learned on
  tier A routes and move away from them only as their own data allow (that is what partial pooling
  does, with honest, wider intervals). Checked by leaving each tier A route out and forecasting it as if
  it were new.
- **Spillover** (`mews_global/spillover.py`): for each route, the recent change on neighbour routes,
  its share among its neighbours, and a flag when neighbours fall by more than half in 3 months; plus
  "close" policy shocks on neighbours (`mews_global/shocks.py`). Every feature uses data up to the
  forecast month only; a test changes all later values and checks nothing earlier moves.
- **Policy shocks** (`global/config/policy_shocks.yaml`): 17 dated shocks (deals, closures, wars), each
  with a source. All dates are marked "to check" until checked against the source
  (`python -m mews_global check-shocks`). A shock is used only after it started.

- **Honest ranges** (`mews_global/guard.py`, `global/apply_guard.py`): if the 80% ranges published so
  far for a route were too narrow, later ranges are stretched by the factor that would have covered
  80% of past outcomes. It uses only outcomes already known at each forecast date (tested), only
  widens, and its settings are fixed in advance. On the 2014-2018 global run it moved Western Balkans
  3-month coverage from 47% to 82% and Eastern Mediterranean from 68% to 83%, with 3-month accuracy
  unchanged on average; beyond 6 months it costs some accuracy.
- **Tried and not adopted:** a "skill gate" that publishes the seasonal benchmark whenever the model's
  past error was worse. With at most 60 past forecasts it switched too noisily and made more cells
  worse than the benchmark (14 of 40, against 9 without it). Kept in the code, off by default.
- **Known limits to state in the study-2 registration:** forecasts beyond 12 months are an outlook,
  not a forecast (3 of 8 routes were worse than the benchmark at 24 months); very small routes (EU
  eastern land border, about 60 detections a month in 2014-2018) are reported with the benchmark
  beside the model; pooling all routes worldwide gained less than pooling the six (24% against 36%),
  which is the reason for the planned region level.

Candidate preregistered questions for study 2 (to be fixed before registration):
G1 the global hierarchical model beats per-route models on tier A; G2 spillover features improve
forecasts after neighbour closures; G3 tier B forecasts borrowing from tier A beat tier B on its own.

## 6. Safety rules
- Aggregate monthly numbers per route only; no individual data, no point locations in outputs.
- AGPL-3.0 does not allow extra restrictions, so a "no military use" clause cannot be added to it.
  The restriction is enforced where it legally works: every commercial licence from KP26 Research Lab
  forbids use for push-backs, border militarisation or targeting people, and the Responsible Use
  Statement says so for everyone.
- Forecasts are for preparedness (rescue, reception, protection), never automated decisions.

## 7. Help needed from the author
- Manual files for tier B and C routes where no stable download exists (IOM DTM monthly reports for
  Niger and Yemen, UNHCR/IOM Afghanistan border monitoring, Australia OSB updates).
- A free NASA FIRMS map key (stored as an environment variable, never in a file).
- Checking the 17 shock dates against their sources (a list is printed by the tool).
