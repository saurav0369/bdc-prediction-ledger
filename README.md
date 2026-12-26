# BDC Prediction Ledger

**Can LLM analysts see trouble coming in private loans? A pre-registered test on outcomes the models could not have seen, and forecasts for the next quarter sealed in public.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/one-loan-dark.svg">
  <img src="figures/one-loan-light.svg" width="100%" alt="One senior secured loan stays at 100% of cost for six quarters. An LLM analyst puts the risk of a deep cut at 5%. The next quarter it is carried at 26%.">
</picture>

That is one of the 400 loans we tested. U.S. business development companies (BDCs) publish a fair value for every private loan they hold, every quarter. This repository turns those SEC filings into a loan-level panel, forecasts which loans will be deeply marked down next quarter, and compares LLM analysts with a model trained on past outcomes.

## What we found

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/pairs-dark.svg">
  <img src="figures/pairs-light.svg" width="100%" alt="Out of 100 pairs of healthy-looking loans, the data model picks the one about to fall 78 times. The LLM committees do so 62 and 60 times, a simple rule 56, the current mark 55, and single LLM analysts 23 and 19 times, mostly because they give both loans the same answer.">
</picture>

<sub>Loans still marked at 90% of cost or more: 28 fell the next quarter, 288 did not. The data model's lead over the 120B committee is not significant here.</sub>

| Ranking accuracy (AUC) | All 400 | Marked 90%+ |
|:--|:-:|:-:|
| **Data model** | **0.91** | **0.78** |
| LLM committees | 0.82–0.86 | 0.64–0.65 |
| Current mark | 0.85 | 0.56 |
| Simple rule, no training | 0.84 | 0.56 |
| LLM analysts | 0.81 | 0.48–0.56 |
| Same, told the base rate | 0.64–0.70 | 0.45–0.59 |

<sub>0.5 is guessing, 1 is perfect. The data model is gradient boosting trained on past outcomes.</sub>

- **LLM analysts did no better than the lender's own mark.** The two models are gpt-oss-120b and gpt-oss-20b.
- **One true fact made them worse.** Telling them how rare a deep markdown is cut their ranking accuracy.
- **The data model's lead over the current mark held** in a second, pre-registered quarter: +0.051 [+0.012, +0.092].

The LLMs saw no past cases, while the data model learned from thousands. This says what an LLM does out of the box, not what it could learn.

## Every test, including the failures

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/scoreboard-dark.svg">
  <img src="figures/scoreboard-light.svg" width="100%" alt="38 tests with a bar set in advance: 20 passed, 3 passed but were not blind, 7 showed no difference and 8 failed.">
</picture>

Loan forecasts did not add up to dollar forecasts, and lenders' marking styles are not established. An audit of our own label found that 25 of the first 96 markdowns were averaging errors. We corrected the label and sealed new forecasts under it. Every test and correction is on the [scoreboard](docs/SCOREBOARD.md).

## Check it yourself

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/timeline-dark.svg">
  <img src="figures/timeline-light.svg" width="100%" alt="Round 1 sealed 27 November, round 1c 11 December, rounds 2 and 3 on 25 December 2026, before the quarter ended on 31 December. Scored in public by 30 April 2027.">
</picture>

```bash
git clone https://github.com/saurav0369/bdc-prediction-ledger
cd bdc-prediction-ledger
python verify.py
```

No packages needed. It checks each sealed file against its published hash and its Bitcoin timestamp. The forecasts will be opened and scored whatever they show.

## Read more

- [Results](docs/RESULTS.md): every number with its interval, its source file and the limitations
- [Scoreboard](docs/SCOREBOARD.md): all tests with a bar set in advance
- [Ledger](docs/LEDGER.md): what is sealed, and under which rules
- [Reproduce](docs/REPRODUCE.md): what runs in a minute, and the full pipeline from SEC filings

A paper on these results is in preparation. To cite the repository, use [CITATION.cff](CITATION.cff).

---

<sub>Saurav Sharma · sauravsharma0369@gmail.com · ORCID [0009-0009-7002-9865](https://orcid.org/0009-0009-7002-9865) · MIT licence<br>
Built with Claude (Anthropic) as a coding and analysis assistant. Data comes from public SEC filings; lender statistics are relative figures, not claims about any lender's practices. Not investment advice.</sub>
