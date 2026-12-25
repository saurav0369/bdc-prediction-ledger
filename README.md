# BDC Prediction Ledger

**Can LLM analysts forecast private-credit losses? We tested it on outcomes the models could not have seen, and sealed our own forecasts before the answers existed.**

U.S. business development companies (BDCs) publish a fair value for every private loan they hold, every quarter. This repository turns those SEC filings into a loan-level panel (204 BDCs, about 1.07 million holdings), forecasts which loans will be deeply marked down next quarter, and tests LLM analysts against a plain data model on 2026 outcomes.

![AUC of gradient boosting, the current mark and LLM analysts on 400 held-out 2026 cases, and on loans still marked at 90% or more](assets/llm_vs_model_auc.png)

## Findings

- **A data model beats LLM analysts.** Gradient boosting ranks next-quarter deep markdowns at AUC 0.91 on the first held-out quarters, and at 0.90 in a pre-registered repeat on the next one. Single LLM analysts (gpt-oss-120b and gpt-oss-20b) reach 0.64–0.81, no better than simply ranking loans by their current mark. Three-persona committees do better (0.82–0.86) but still rank significantly below boosting.
- **The LLMs are weakest where it matters.** On loans still marked at 90% or more, single analysts are near chance and committees reach about 0.65; boosting scores 0.78.
- **Why, in short:** told the base rate, the LLMs mostly repeat it; three-persona committees help only by averaging, not by debate; and the LLMs ignore the coupon and lender disagreement. These analyses are exploratory.
- **It survives an audit of our own label.** About a quarter of the original "deep markdowns" turned out to be averaging artifacts. Under a corrected label boosting scores 0.93 on both 2026 quarters and still beats the current mark. That re-analysis was not blind, so new forecasts under the corrected label are sealed.
- **Not everything worked.** Turning loan forecasts into fund-level markdown forecasts failed, and lender marking styles are not established. Both are reported.

Every test had its pass bar written down before it ran. All 38 verdicts so far, failures and one erratum included, are on the [scoreboard](docs/SCOREBOARD.md).

## Check the sealed forecasts yourself

Forecasts for 2026Q4 were sealed in November and December 2026, before those outcomes existed: hashed or encrypted, with scoring rules fixed and every commitment stamped into Bitcoin with OpenTimestamps.

```bash
git clone https://github.com/saurav0369/bdc-prediction-ledger && cd bdc-prediction-ledger
python verify.py
```

The forecasts will be revealed and scored once the 2026Q4 filings are out. Details: [docs/LEDGER.md](docs/LEDGER.md).

## Paper and docs

- **Paper:** *LLM Analysts Versus a Data Model on Real Private-Credit Outcomes* (preprint, December 2026; link to follow).
- [Scoreboard](docs/SCOREBOARD.md) · [Results in detail](docs/RESULTS.md) · [Ledger](docs/LEDGER.md) · [Reproduce](docs/REPRODUCE.md)

## Citation

See [CITATION.cff](CITATION.cff), or use GitHub's "Cite this repository" button.

## About

Saurav Sharma · sauravsharma0369@gmail.com · ORCID [0009-0009-7002-9865](https://orcid.org/0009-0009-7002-9865)

Built with Claude (Anthropic) as a coding and analysis assistant, on free compute. Data comes from public SEC filings; lender statistics are relative figures from those filings, not claims about any lender's practices. Nothing here is investment advice. MIT licence.
