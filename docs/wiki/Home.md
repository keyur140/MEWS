<p align="center"><a href="https://keyur140.github.io/MEWS/"><img alt="LIVE PAGE: forecasts and track record" src="https://img.shields.io/badge/LIVE%20PAGE-forecasts%20and%20track%20record-257DE0?style=for-the-badge" height="44"></a></p>

# MEWS: open, preregistered early warning for irregular migration routes

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)  
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) KP26 Research Lab, London, UK  
*Conducted independently; not an official Brunel University London project.*

**Use of AI assistance:** The research idea, questions, hypotheses and every design choice are the author's. An AI assistant (Claude, by Anthropic) was used under the author's direction to help write and test code and draft documents; the author reviewed all outputs and takes full responsibility. Separately, MEWS tests two free local AI models (Qwen2.5 7B and Llama 3.1 8B) as one of its parts (hypothesis H5).

![Version](https://img.shields.io/badge/version-0.2.5-2a78d6) ![Code licence](https://img.shields.io/badge/code-AGPL--3.0%20%2B%20commercial-0ca30c) ![Docs licence](https://img.shields.io/badge/docs-CC%20BY%204.0-0ca30c) [![Study 1 preregistration](https://img.shields.io/badge/study%201%20OSF-10.17605%2FOSF.IO%2F24W5N-2a9d8f)](https://doi.org/10.17605/OSF.IO/24W5N) [![Study 2 preregistration](https://img.shields.io/badge/study%202%20OSF-10.17605%2FOSF.IO%2F4TH9D-2a9d8f)](https://osf.io/4th9d) ![ORCID](https://img.shields.io/badge/ORCID-0009--0008--5261--043X-a6ce39)


```mermaid
flowchart LR
    A["Free public data<br/>crossings, deaths, weather,<br/>conflict, prices, asylum"] --> B["Safety checks<br/>locked years,<br/>future-data guard"]
    B --> C["Model ladder<br/>from same month last year<br/>to pooled ensemble"]
    C --> D["Forecast<br/>middle number + range<br/>1 to 24 months"]
    D --> E["Sealed<br/>SHA-256,<br/>public before the month"]
    E --> F["Checked in public<br/>inside range,<br/>higher, lower"]
    F --> G["Track-record page<br/>Easy and Expert views"]
```

```mermaid
timeline
    title Study timeline
    Oct to Nov 2026 : Software built : Practice runs on 2014 to 2018 (2019 onward locked)
    Dec 2026 : Final practice run on the final code : Global development run (9 routes) : OSF registration of study 1 (14 Dec)
    15 Dec 2026 : Registered test on the locked years 2019 onward, run once : H1 and H4 supported, H2, H3 and H5 not : Results registered on OSF (osf.io/qrdeg)
    15 Dec 2026 : Study 2 (10 routes worldwide) registered on OSF (osf.io/4th9d)
    From Jan 2027, every month : Sealed monthly forecasts : Public track record : Study 2 test on the 12 issues of 2027
    June 2028 : Study 2 registered test, run once
```


## In easy words

- **The problem:** crossings and deaths on irregular routes rise and fall sharply, and help is usually organised after a surge is already visible.
- **What MEWS does:** every month it reads free official numbers and says, for each route, how many crossings to expect in the coming months, as a middle number and a range.
- **How it stays honest:** the years from 2019 were locked away while it was built. The plan is registered before the locked years are opened. After that, each month's forecasts are sealed before the real numbers exist, and every one is checked in public, misses included.
- **What it is not:** a border-control tool or a promise. It uses monthly totals only, never anything about a person, and a forecast means "get ready", not "it will happen".

## Where to go next

| I want to… | Page |
|---|---|
| See this month's forecasts and every past check | **[LIVE PAGE](https://keyur140.github.io/MEWS/)** · [[Live page and ledger|Live-page]] |
| See what the practice runs showed | [[Results so far|Results-so-far]] |
| Understand the registered study | [[Study 1: six routes, registered|Study-1]] |
| Follow the worldwide version | **[Worldwide live page](https://keyur140.github.io/MEWS/global/)** · [[Study 2: one worldwide model, 10 routes|Study-2-global]] |
| Know why it matters | [[Impact|Impact]] |
| Run it myself | [[Quick start|Quick-start]] |
| Cite it | [[How to cite|How-to-cite]] |

![The track-record page (Easy view). Practice years 2014 to 2018; not findings.](https://raw.githubusercontent.com/keyur140/MEWS/main/docs/img/track_record_easy.png)
