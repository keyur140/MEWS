# Study 2 development results, 2014-2018 only (exploratory)

Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · KP26 Research Lab
Prepared with an AI assistant (Claude, by Anthropic) under the author's direction. Not a registered result.

Snapshot `20261214T060000Z_global`; every target from 2019-01 onward was hidden. 8 routes with data in
2014-2018 (the UK series starts in 2018 and has no scored forecast here). 60 forecast months per horizon.

What the two files show (skill = 1 - WIS / WIS of the seasonal benchmark; above 0 is better):

1. Worldwide model against the benchmark, 3 months ahead: better on all 8 routes; a typical forecast
   is about 30% closer (geometric mean of WIS ratios), p = 0.001. At 6 months the gain is small and at
   12 months the model is worse than the benchmark.
2. Region level: almost no change at 3 months, a small gain at 6 and 12 months.
3. Spillover and shock signals: no gain. Given to all three member models they made forecasts worse
   (first file); given to LightGBM only they change almost nothing (second file). This version is kept.
4. Borrowing from other routes: on the three smaller added routes (Atlantic, eastern land border,
   Mexico) the pooled model has a lower average error but a model trained on the route alone is
   typically closer. One month ahead the pooled model is clearly worse on the two smallest routes.
5. 80% ranges, 3 months ahead: 77 to 80% of outcomes inside.
6. With only 12 forecast months, the main test (1) would have been significant in about half of all
   12-month windows of 2014-2018: the live test has moderate power.
