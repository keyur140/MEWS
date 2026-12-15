# MEWS issue 2026-12: what the sealed forecasts say

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X · KP26 Research Lab, London, UK  
**Issue:** 2026-12, PRACTICE issue (never counted) · newest data month 2026-11 · sealed 2026-12-15 09:49 UTC  
**Preregistration:** https://doi.org/10.17605/OSF.IO/24W5N · **This issue on OSF:** https://osf.io/hzkad/

*Made by `tools/issue_report.py` from the sealed files. Every number below comes from this issue's files; nothing is typed by hand.*

> **In easy words:** once a month MEWS seals forecasts of irregular border crossings on six routes before the real numbers exist, so nobody can change them later. This report says what the sealed forecasts expect. It is **not** a result yet: each forecast is checked against the official number only once that number is settled (from the first day of the third month after the target month).

> **Practice note:** this is the rehearsal issue. It is never counted. It shows that the monthly routine works from start to end; counted issues start in January 2027, the month after the registered test.

## Highlights

- **UK Channel (small boats)**, February 2027 (3 months after its newest data month, Nov 2026): about **2,426** people, 8-in-10 range 1,039 to 4,748.
- **Central Mediterranean**, January 2027 (3 months after its newest data month, Oct 2026): about **1,723** people, 8-in-10 range 1,000 to 5,186.
- **Eastern Mediterranean**, January 2027 (3 months after its newest data month, Oct 2026): about **4,337** people, 8-in-10 range 2,140 to 9,101.
- **Western Mediterranean**, December 2026 (3 months after its newest data month, Sep 2026): about **2,183** people, 8-in-10 range 1,091 to 5,199.
- **Western Balkans**, January 2027 (3 months after its newest data month, Oct 2026): about **901** people, 8-in-10 range 446 to 2,015.
- **US southwest border**, February 2027 (3 months after its newest data month, Nov 2026): about **8,655** people, 8-in-10 range 3,611 to 15,367.
- Early-warning list: **7** of 142 origin-to-destination pairs flagged as a possible surge (above that pair's own surge line) in the next 6 to 24 months.

## Last time and now

This is the first sealed issue, so there is no earlier issue to compare with yet. From the next issue this part shows the last forecast next to the new one, and each earlier forecast next to the real number.

## Months left out because they were not complete yet

The rule of complete months (chosen by the author before the first counted issue): a route's newest month is left out while it is still in progress, or while it shows 0 after 12 months above 0 (not reported yet). That route's forecasts then start from its newest complete month.

| Route | Month | Number as published | Why it was left out |
|---|---|---|---|
| UK Channel (small boats) | December 2026 | 1,653 | not complete in the daily file, which ends on 2026-12-10 (10 of 31 days) |
| Western Mediterranean | October 2026 | 0 | shown as 0 while each of the 12 months before is above 0: not reported yet |

## Seal

| Item | Value |
|---|---|
| SHA-256 of SHA256SUMS (the seal) | `92e376aebf81fb9aa0a1aca4e9cf7932344793a02d6dfd70ef6a0d73b097d668` |
| Code fingerprint (the registered code) | `e4c76cb116bc7e956195b89e18ee788272c8e32945468facb2db21d7857a1659` |
| Data snapshot fingerprint | `f420a5261de09aec28112fe54bfec9674daff514a21aa79d46179f55e3ded4de` |
| Run | `20261215T091849Z_confirmatory_live_2026-12` |
| GitHub release | [practice-2026-12](https://github.com/keyur140/MEWS/releases/tag/practice-2026-12) |
| OSF registration | https://osf.io/hzkad/ |
| Live page (this issue, every earlier issue and the track record) | https://keyur140.github.io/MEWS/ |

Check it yourself: download the release zip, unzip it and run `sha256sum -c SHA256SUMS` inside the folder, or run `python tools/live_issue.py verify` in the repository.

## Route forecasts

Middle number and ranges of the main model (people per month). "Checked from" is the first day the forecast may be checked under the registered vintage rule.

| Route | Months ahead | Target month | Middle | 8-in-10 range | 95-in-100 range | Checked from |
|---|---|---|---|---|---|---|
| UK Channel (small boats) | 1 | Dec 2026 | 2,073 | 1,058 to 3,585 | 777 to 4,579 | 2027-03-01 |
| UK Channel (small boats) | 3 | Feb 2027 | 2,426 | 1,039 to 4,748 | 662 to 6,812 | 2027-05-01 |
| UK Channel (small boats) | 6 | May 2027 | 2,571 | 1,174 to 7,184 | 652 to 12,851 | 2027-08-01 |
| UK Channel (small boats) | 12 | Nov 2027 | 2,661 | 901 to 12,751 | 403 to 15,404 | 2028-02-01 |
| UK Channel (small boats) | 24 | Nov 2028 | 2,599 | 466 to 17,525 | 295 to 19,398 | 2029-02-01 |
| Central Mediterranean | 1 | Nov 2026 | 2,660 | 1,351 to 5,388 | 946 to 7,501 | 2027-02-01 |
| Central Mediterranean | 3 | Jan 2027 | 1,723 | 1,000 to 5,186 | 701 to 8,486 | 2027-04-01 |
| Central Mediterranean | 6 | Apr 2027 | 1,747 | 707 to 9,542 | 449 to 24,870 | 2027-07-01 |
| Central Mediterranean | 12 | Oct 2027 | 2,069 | 601 to 27,453 | 344 to 32,529 | 2028-01-01 |
| Central Mediterranean | 24 | Oct 2028 | 2,901 | 444 to 35,720 | 275 to 38,715 | 2029-01-01 |
| Eastern Mediterranean | 1 | Nov 2026 | 5,261 | 3,305 to 9,381 | 2,107 to 12,537 | 2027-02-01 |
| Eastern Mediterranean | 3 | Jan 2027 | 4,337 | 2,140 to 9,101 | 1,391 to 13,110 | 2027-04-01 |
| Eastern Mediterranean | 6 | Apr 2027 | 4,153 | 1,686 to 9,860 | 856 to 15,074 | 2027-07-01 |
| Eastern Mediterranean | 12 | Oct 2027 | 5,484 | 1,509 to 19,141 | 665 to 42,533 | 2028-01-01 |
| Eastern Mediterranean | 24 | Oct 2028 | 3,852 | 630 to 46,901 | 369 to 121,681 | 2029-01-01 |
| Western Mediterranean | 1 | Oct 2026 | 2,708 | 1,406 to 4,708 | 1,000 to 6,164 | 2027-01-01 |
| Western Mediterranean | 3 | Dec 2026 | 2,183 | 1,091 to 5,199 | 663 to 7,732 | 2027-03-01 |
| Western Mediterranean | 6 | Mar 2027 | 1,577 | 672 to 4,081 | 386 to 6,932 | 2027-06-01 |
| Western Mediterranean | 12 | Sep 2027 | 2,000 | 763 to 9,225 | 372 to 14,968 | 2027-12-01 |
| Western Mediterranean | 24 | Sep 2028 | 1,847 | 346 to 13,571 | 212 to 19,977 | 2028-12-01 |
| Western Balkans | 1 | Nov 2026 | 737 | 384 to 1,363 | 279 to 2,168 | 2027-02-01 |
| Western Balkans | 3 | Jan 2027 | 901 | 446 to 2,015 | 246 to 3,540 | 2027-04-01 |
| Western Balkans | 6 | Apr 2027 | 934 | 354 to 2,448 | 197 to 4,183 | 2027-07-01 |
| Western Balkans | 12 | Oct 2027 | 1,015 | 304 to 3,921 | 187 to 9,720 | 2028-01-01 |
| Western Balkans | 24 | Oct 2028 | 1,471 | 258 to 10,295 | 169 to 32,478 | 2029-01-01 |
| US southwest border | 1 | Dec 2026 | 7,538 | 5,126 to 12,551 | 3,710 to 16,420 | 2027-03-01 |
| US southwest border | 3 | Feb 2027 | 8,655 | 3,611 to 15,367 | 2,251 to 21,378 | 2027-05-01 |
| US southwest border | 6 | May 2027 | 9,687 | 3,837 to 23,784 | 2,405 to 30,285 | 2027-08-01 |
| US southwest border | 12 | Nov 2027 | 6,243 | 2,564 to 20,585 | 1,435 to 31,647 | 2028-02-01 |
| US southwest border | 24 | Nov 2028 | 7,539 | 1,728 to 54,403 | 876 to 84,294 | 2029-02-01 |

## Early-warning list (origin to destination, asylum applications)

Pairs whose forecast is above their own surge line (their 90th percentile so far). A flag means "get ready", not "it will happen". Pairs marked *outlook* have no proven skill in the registered test.

| Pair | Months ahead | Target month | Middle | 8-in-10 range | Surge line | Kind |
|---|---|---|---|---|---|---|
| Iran to Greece | 6 | Mar 2027 | 81 | 41 to 164 | 155 | forecast |
| Iran to Spain | 6 | Apr 2027 | 5 | 0 to 13 | 10 | forecast |
| Iran to France | 6 | Apr 2027 | 67 | 35 to 134 | 60 | forecast |
| Iran to Belgium | 12 | Oct 2027 | 22 | 7 to 55 | 45 | outlook |
| Iran to Greece | 12 | Sep 2027 | 110 | 46 to 229 | 155 | forecast |
| Iran to Spain | 12 | Oct 2027 | 6 | 0 to 16 | 10 | forecast |
| Iran to France | 12 | Oct 2027 | 64 | 31 to 154 | 60 | outlook |
| Iran to Netherlands | 12 | Oct 2027 | 42 | 21 to 109 | 105 | forecast |
| Iran to Austria | 24 | Oct 2028 | 39 | 14 to 143 | 124 | outlook |
| Iran to Belgium | 24 | Oct 2028 | 27 | 8 to 96 | 45 | outlook |
| Iran to Greece | 24 | Sep 2028 | 116 | 39 to 376 | 155 | forecast |
| Iran to Spain | 24 | Oct 2028 | 9 | 0 to 27 | 10 | outlook |
| Iran to France | 24 | Oct 2028 | 78 | 32 to 228 | 60 | outlook |
| Iran to Italy | 24 | Oct 2028 | 21 | 4 to 56 | 35 | outlook |
| Iran to Netherlands | 24 | Oct 2028 | 54 | 18 to 211 | 105 | forecast |

All 142 country pairs, 6, 12 and 24 months ahead, are in `forecasts_country_pairs.csv` of the sealed issue.

## Safety

Monthly totals per route or country pair only; never individuals and never places where people are. Humanitarian early warning only (https://github.com/keyur140/MEWS/blob/main/RESPONSIBLE_USE.md).

*Use of AI tools: the research questions, hypotheses and design choices are the author's. The code and documents were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and checked by the author.*
