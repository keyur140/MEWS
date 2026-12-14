---
title: "Forecasting irregular crossings and migrant deaths together: an open, preregistered early-warning and scenario system across six routes"
author: "KEYUR SHAILESHKUMAR PATEL (ORCID https://orcid.org/0009-0008-5261-043X); (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK. Contact: kp26.research.lab@gmail.com. Conducted independently; not an official Brunel University London project."
date: 2026-10-29 (draft 0.2)
licence: CC BY 4.0
target: arXiv (stat.AP / cs.LG), then a peer-reviewed journal such as the International Journal of Forecasting, Data & Policy, or Population Studies
---

# Abstract

Irregular migration is usually managed after the fact: arrivals spike, then capacity follows. Early-warning
models exist but are mostly closed, cover one region, and rarely forecast deaths or policy effects. We build
MEWS, an open and fully computational system that forecasts monthly irregular crossings on six routes (UK
Channel; Central, Eastern and Western Mediterranean; Western Balkans; US southwest border) 1 to 24 months
ahead, links crossings to recorded deaths, produces origin-to-destination outlooks, and runs transparent policy
scenarios. Five hypotheses (12 tests in one Holm family) were preregistered on OSF ([OSF_LINK]) before any
analysis of the locked period (2019 onward), including a test of whether two local language models, shown only
computed facts with every name, code, year and month hidden, can improve a gradient-boosting early-warning
ranking of origin-to-destination pairs. Every run audits itself for future-data leakage and verifies its own
results three ways (number provenance, independent recomputation, re-execution). [RESULTS: one sentence per
hypothesis from `tables/hypothesis_tests.json` of the confirmatory run.] All code (AGPL-3.0), derived data (CC BY 4.0),
frozen data hashes, AI prompts and answers, and run records are public.

# 1. Introduction

- The policy problem: reactive management, deaths at sea, pressure on reception systems, and political cost.
- What exists: EUAA early warning on asylum applications (Carammia, Iacus & Wilkin 2022); JRC forecasts of illegal
  border crossings mixing machine learning and expert input (Bosco et al. 2025); Bayesian distributional forecasts of
  EU asylum applications (Zens & Bijak 2026); causal work on rescue operations and boat safety (Deiana, Maheshri &
  Mastrobuoni 2024).
- Gap: no open, multi-route, preregistered benchmark that forecasts crossings and deaths together, scores surges,
  and links forecasts to policy scenarios and root causes.
- Language models are now proposed for forecasting and early warning (Schoenegger & Park 2023; Halawi et al.
  2024), but a model that has read about past events can "remember" outcomes instead of reasoning, so naive
  backtests overstate skill (look-ahead bias; Glasserman & Lin 2023 mask firm names for this reason).
- Contributions: (1) open benchmark across six routes; (2) joint crossings and deaths; (3) surge scoring;
  (4) scenario engine; (5) open overstay nowcast; (6) full reproducibility (SHA-256 snapshots, run manifests);
  (7) to our knowledge the first preregistered, name-blinded test of whether local language models add value to a
  migration early-warning ranking, against a full ladder from a random floor to self-tuned gradient boosting;
  (8) a self-verifying pipeline: a runtime future-data audit that stops the run, and triple verification of every
  number it reports; (9) a "forecastable horizon" per route, the longest horizon with a 95% bootstrap lower bound on
  skill above zero, so outlooks beyond it are labelled as such. [Check the "first" claim against the literature
  again just before submission.]

# 2. Data

Sources, coverage and limits (Table 1 from `docs/data_cards/README.md`). Data freeze date [DATE], snapshot
fingerprint [SHA-256].

# 3. Methods

3.1 Forecasting design (direct multi-horizon, rolling origins, expanding window, publication lags).
3.2 Models (Table 2 from `docs/model_cards/README.md`).
3.3 Scores (WIS, scaled WIS, coverage, surge Brier).
3.4 Hypothesis tests and multiplicity (Section 5 of the preregistration).
3.5 Secondary analyses (Model Confidence Set, PIT calibration, robustness, seeds, Bayesian driver effects,
forecastable horizon).
3.6 Scenario engine and its assumptions.
3.7 Early-warning ranking ladder and H5: units, relevance (months above the surge threshold in the next 6),
features known at the decision month, rungs R, A, B1, B2, B (nested per-year tuning on past data only) and C
(local AI re-rank of B's top 25 at temperature 0, pinned model digests, random codes, relative facts only, JSON
validation, one retry, fallback to B), NDCG@25, average precision, precision@10, and the H5 test.
3.8 Guardrails and the verification protocol: runtime future-data audit by perturbation, name-blinding scan,
determinism, audit trail, and the three verification layers (Section 5.9 of the preregistration).

# 4. Results

[Fill with `python tools/paper_results.py runs/<confirmatory run>`, which writes `paper/results_<run>.md`.]

4.1 Forecast accuracy by route and horizon, and the forecastable horizon. 4.2 Hypotheses H1 to H5. 4.3 Drivers.
4.4 Scenarios. 4.5 Origin-to-destination outlooks and early warnings. 4.6 The ranking ladder (R to C) and what the
AI changed. 4.7 Overstay nowcasts. 4.8 Robustness. 4.9 Verification results and audit counts.

# 5. Discussion

What the system can and cannot do; how far ahead forecasts carry real skill; implications for rescue
planning, reception capacity and legal pathways; limits (detections vs true flows, undercounted deaths,
scenario assumptions); ethics (aggregate only, no individual targeting).

# 6. Conclusion

# Data and code availability

Code: AGPL-3.0 (commercial licence available from KP26 Research Lab). Derived data and reports: CC BY 4.0. Preregistration and materials: [OSF_LINK]. Run fingerprints:
`runs/index.csv`.

# AI assistance statement

The research questions, hypotheses and design choices are the author's. The code and draft documents were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author. Separately, the system tests two local open AI models (Qwen2.5 7B and Llama 3.1 8B) as one of its components (hypothesis H5).

[Check this against the target venue's policy before submission and keep it true to what you did.]

# Statement on independence

Conducted independently; not an official Brunel University London project.

# References

- Bracher, J., Ray, E. L., Gneiting, T., & Reich, N. G. (2021). Evaluating epidemic forecasts in an interval format. PLoS Computational Biology, 17(2), e1008618.
- Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. Journal of Business & Economic Statistics, 13(3), 253-263.
- Glasserman, P., & Lin, C. (2023). Assessing look-ahead bias in stock return predictions generated by GPT sentiment analysis. arXiv:2309.17322. [verify]
- Halawi, D., Zhang, F., Yueh-Han, C., & Steinhardt, J. (2024). Approaching human-level forecasting with language models. arXiv:2402.18563. [verify]
- Harvey, D., Leybourne, S., & Newbold, P. (1997). Testing the equality of prediction mean squared errors. International Journal of Forecasting, 13(2), 281-291.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, 6(2), 65-70.
- Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. ACM Transactions on Information Systems, 20(4), 422-446.
- Meinshausen, N. (2006). Quantile regression forests. Journal of Machine Learning Research, 7, 983-999.
- Schoenegger, P., & Park, P. S. (2023). Large language model prediction capabilities: evidence from a real-world forecasting tournament. arXiv:2310.13014. [verify]
- Bosco, C., Minora, U., de Rigo, D., Pingsdorf, J., & Cortinovis, R. (2025). Supporting migration policies with forecasts: illegal border crossings in Europe through a mixed approach. arXiv:2512.10633.
- Carammia, M., Iacus, S. M., & Wilkin, T. (2022). Forecasting asylum-related migration flows with machine learning and data at scale. Scientific Reports, 12, 1457.
- Deiana, C., Maheshri, V., & Mastrobuoni, G. (2024). Migrants at sea: unintended consequences of search and rescue operations. American Economic Journal: Economic Policy, 16(2), 335-365.
- Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. Journal of Business & Economic Statistics, 13(3), 253-263.
- Hansen, P. R., Lunde, A., & Nason, J. M. (2011). The model confidence set. Econometrica, 79(2), 453-497.
- Harvey, D., Leybourne, S., & Newbold, P. (1997). Testing the equality of prediction mean squared errors. International Journal of Forecasting, 13(2), 281-291.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, 6(2), 65-70.
- Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. International Journal of Forecasting, 22(4), 679-688.
- Romano, Y., Patterson, E., & Candès, E. (2019). Conformalized quantile regression. Advances in Neural Information Processing Systems 32.
- Zens, G., & Bijak, J. (2026). Distributional forecasting of EU asylum applications with dynamic multivariate count models. arXiv:2606.16677.

(Check every reference against the original before submission.)
