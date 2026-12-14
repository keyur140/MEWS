# Preregistration edit for v0.2.2 (approved by the author on 2026-11-25 and applied)

Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X

Only section 6.5 changes. The current text stays. The paragraph below is added after it.
No hypothesis, test, threshold or the 3x cap changes.

> **Added in version 0.2.2 (exploratory, 2014-2018 only).**
> (a) *Cap sensitivity.* With a looser 10x cap, the H2, H3 and H4 decisions are unchanged. The H1 Central
> Mediterranean result (significant at 3x) is not significant at 10x. The 3x cap stays as registered. In the
> confirmatory report, the 10x result will be shown next to it as a sensitivity check, without changing any
> decision.
> (b) *Local AI (H5).* On 2014-2018 neither local model improved the ranking. Qwen2.5 7B often returned invalid
> lists. The registered rule applies unchanged: one retry, then keep step B's order, and report the count.
> The prompt is not changed.
> (c) *US overstays.* All yearly DHS Entry/Exit Overstay Reports are downloaded and read automatically, and
> each table is checked against its printed total. Exploratory runs use fiscal years before 2019 only. This strand
> stays descriptive and is not one of the 12 tests.
> (d) *Robustness.* An AI call that fails with a server error is retried up to 3 times and logged. The answer
> cannot change, because temperature is 0 and the seed is fixed.
