# BDC Prediction Ledger

Pre-registered tests of LLM analysts on private-credit outcomes, and forecasts sealed before the quarter ended.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/figure1-dark.svg">
  <img src="figures/figure1-light.svg" width="100%" alt="Panel a: marks of 400 private loans over six quarters. 28 loans stood at 90% of cost or more and fell below 70% in the next quarter. Panel b: ranking accuracy on the 316 loans at 90% or more. Data model 0.78, LLM committees 0.65 and 0.64, LLM analysts 0.56 and 0.48, simple rule and current mark 0.56.">
</picture>

**Figure 1.** (a) Average lender mark of the 400 loans tested, followed one quarter further for those that fell. (b) How well each forecaster ranked the 316 loans still marked at 90 or more. The data model's lead over the 120B committee is not significant here. Of the 28 loans in blue, 12 remain once averaging errors and equity stakes are removed. In (a), 55 loans without two consecutive quarters are not drawn, and 11 run off the top.

## The question

U.S. business development companies (BDCs) publish a fair value for every private loan they hold, every quarter. Can an LLM analyst read that record and see trouble coming? We tested two open models, gpt-oss-120b and gpt-oss-20b, on outcomes later than their training data. We compared them with a model trained on past outcomes, with the lender's own mark, and with a simple rule that has no training.

## Results

| AUC | All 400 loans | Marked at 90 or more |
|:--|:-:|:-:|
| Data model (gradient boosting) | 0.91 | 0.78 |
| LLM committees of three | 0.82–0.86 | 0.64–0.65 |
| Lender's current mark | 0.85 | 0.56 |
| Simple rule, no training | 0.84 | 0.56 |
| LLM analysts | 0.81 | 0.48–0.56 |
| LLM analysts, told the base rate | 0.64–0.70 | 0.45–0.59 |

- Single LLM analysts ranked loans no better than the lender's current mark.
- Telling them the true base rate made their ranking worse.
- The data model's lead over the current mark held in a second, pre-registered quarter: +0.051 [+0.012, +0.092].
- The LLMs saw no past cases, while the data model learned from thousands. The test shows what an LLM does without examples, not what it could learn from them.

## Every test, including the failures

Each test had its bar written down before it ran.

| Claim | Verdicts |
|:--|:--|
| The data model works on new quarters | 12 passed |
| The data model ranks better than LLMs | 7 passed, 1 no difference |
| LLM odds are worse than the base rate | 2 passed, 6 no difference |
| The LLM adds to the data model | 1 failed |
| Loan forecasts predict dollars | 2 failed |
| Lenders have a marking style | 2 passed, 5 failed |

Three of the first twelve are a re-analysis that was not blind. An audit found that 25 of the first 96 markdowns came from averaging errors in our own label, so we corrected it and sealed new forecasts. All 38 verdicts, with dates and intervals, are on the [scoreboard](docs/SCOREBOARD.md).

## Sealed forecasts

| Sealed | Round | Covers |
|:--|:--|:--|
| 27 Nov 2026 | 1 | 1,082 borrower names |
| 7 and 11 Dec 2026 | 1c | mark changes on 24,326 holdings |
| 25 Dec 2026 | 2 | 15,689 borrower names |
| 25 Dec 2026 | 3 (main test) | 15,213 borrower names, corrected label |

All of them predict the quarter that ends on 31 December 2026. They will be opened and scored by 30 April 2027, whatever they show. To check the seals:

```bash
git clone https://github.com/saurav0369/bdc-prediction-ledger
cd bdc-prediction-ledger
python verify.py
```

This needs no packages. It compares every sealed file with its published hash and its Bitcoin timestamp.

## Documentation

- [Results in detail](docs/RESULTS.md), with intervals, source files and limitations
- [Scoreboard](docs/SCOREBOARD.md) of all tests
- [Ledger](docs/LEDGER.md) of sealed rounds and their rules
- [How to reproduce](docs/REPRODUCE.md)

A paper is in preparation. To cite the repository, see [CITATION.cff](CITATION.cff).

## Author

Saurav Sharma, sauravsharma0369@gmail.com, ORCID [0009-0009-7002-9865](https://orcid.org/0009-0009-7002-9865)

Built with Claude (Anthropic) as a coding and analysis assistant. Data comes from public SEC filings. Lender statistics are relative figures, not claims about any lender's practices. Not investment advice. MIT licence.
