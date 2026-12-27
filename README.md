<div align="center">

# The Loans That Still Looked Fine

**What LLM analysts missed in private credit, tested on 400 real loans**

[Saurav Sharma](https://github.com/saurav0369)

**BDC Prediction Ledger** &nbsp;·&nbsp; 15,213 forecasts sealed until April 2027

[![Forecasts: sealed](https://img.shields.io/badge/forecasts-sealed-2f5bea?style=flat-square)](docs/LEDGER.md)
[![Scoreboard: 38 tests](https://img.shields.io/badge/scoreboard-38%20tests-f0531c?style=flat-square)](docs/SCOREBOARD.md)
[![checks](https://github.com/saurav0369/bdc-prediction-ledger/actions/workflows/checks.yml/badge.svg)](https://github.com/saurav0369/bdc-prediction-ledger/actions/workflows/checks.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab?style=flat-square)](requirements.txt)
[![License: MIT](https://img.shields.io/badge/license-MIT-59636e?style=flat-square)](LICENSE)

</div>

<p align="center">
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="figures/banner_still.webp">
  <img src="figures/banner.webp" width="100%" alt="Animation: a spiral of round pillars in blue and magenta light, all alike. Some of them sink and glow orange, more of them near the centre than at the rim.">
</picture>
</p>

Every pillar is a real private loan that its lenders still valued at 90% of cost or more. Within one quarter, some of them fell below 70%. A model trained on past loans had put **15 of those 28 falls** in its riskiest fifth. A single LLM analyst found **6, which is what guessing finds**.

This repository holds the test, every answer the LLMs gave, every result including the failures, and forecasts for the next quarter that are already sealed.

---

## The idea in one animation

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/ranking-dark.svg">
  <img src="figures/ranking-light.svg" width="760" alt="Animation: three lists of the same loans, riskiest first, checked from left to right. After the first fifth of the list the data model has found 15 of 28 falls, the LLM committee 11 and the single LLM 6. The single LLM follows the line for guessing to the end.">
</picture>
</p>

Business development companies lend to private firms and must publish what each loan is worth, every quarter. We gave every forecaster the same 316 loans that still looked healthy and asked how likely each one was to fall. That gives a list, riskiest first. Then we walk down the list and count.

A good forecaster finds the falls early. A forecaster that knows nothing finds them at an even pace, along the dotted line, and that is where the single LLM stays. Three LLM analysts arguing as a committee do better, and the trained model does best.

## Main result

<p align="center">
<img src="figures/risk.webp" width="100%" alt="Three spirals of the same loans, riskiest at the centre. For the data model, 15 of the 28 falls are inside the ring at the centre. For the LLM committee it is 11, spread wider. For the single LLM it is 6, scattered out to the rim.">
</p>

The same lists, loan by loan. The closer to the centre, the riskier the forecaster rated the loan; the ring holds its riskiest fifth. The committee did not answer for every loan, so its disc has 292.

| Ranking accuracy (AUC, 0.5 is guessing) | All 400 loans | 316 that looked healthy |
|:--|:-:|:-:|
| **Model trained on past loans** | **0.91** | **0.78** |
| Committee of LLM analysts | 0.82–0.86 | 0.64–0.65 |
| Lender's current mark | 0.85 | 0.56 |
| Simple rule, no training | 0.84 | 0.56 |
| Single LLM analyst | 0.81 | 0.48–0.56 |

## Evidence

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/accuracy-dark.svg">
  <img src="figures/accuracy-light.svg" width="760" alt="Ranking accuracy of nine forecasters on all 400 loans with 95% intervals. The data model reaches 0.91, the 120B committee 0.86, the lender's current mark 0.85. Single LLMs told the base rate fall to 0.70 and 0.64.">
</picture>
</p>

Three things follow:

- **Reading the page is not enough.** A simple rule with no training, scored on the same text, ranks the loans as well as the LLM analysts do. What the data model adds is having seen how past loans ended.
- **One true sentence made the LLMs worse.** Told how rare falls are, both models mostly repeated that number back, and accuracy dropped from 0.81 to 0.70 and 0.64.
- **It held on a new quarter.** The same model, with rules fixed in advance, scored 0.90 on the next quarter's loans and beat the lender's mark again.

[All results](docs/RESULTS.md) · [All 38 tests](docs/SCOREBOARD.md)

## Sealed until April

<p align="center">
<img src="figures/sealed.webp" width="100%" alt="A wide dark field of identical pillars, none of them lit.">
</p>

One pillar for each of the 15,213 forecasts for the quarter ending 31 December 2026. None is lit, because the outcomes are not out yet. The forecasts are encrypted and their fingerprint is stamped into Bitcoin. They will be opened and scored by 30 April 2027, whatever they show. [How the seals work](docs/LEDGER.md)

## Check it yourself

```bash
git clone https://github.com/saurav0369/bdc-prediction-ledger
cd bdc-prediction-ledger
make verify              # or: python verify.py, no packages needed
```

```text
Round 3 (sealed 2026-12-25, encrypted with the round 2 key)
  PASS  ciphertext matches the manifest  -  cd99a600da00…
  PASS  timestamp proof commits to the plaintext hash  -  057bb40736d0…, anchored in Bitcoin

All checks passed.
```

| Command | What it does | Time |
|:--|:--|:--|
| `make verify` | Checks every seal, hash and Bitcoin timestamp | seconds |
| `make check` | Checks that every number on this page matches its result file | seconds |
| `make control` | Reruns the rule with no training from the saved LLM answers | a minute |
| `make figures` | Redraws the charts | seconds |

Running everything again from the SEC filings is described in [Reproduce](docs/REPRODUCE.md).

## What is blind, what is exploratory, what failed

- **Rules fixed first, then scored:** the LLM test, the committees on all cases, and the second quarter. The committee run was extended after its first 120 cases, under rules written before the extension.
- **Planned, but only descriptive:** the split into healthy-looking and other loans. On the healthy-looking ones, the model's lead over the larger committee is not statistically significant.
- **Exploratory:** the simple rule, and the counts of falls in the riskiest fifth.
- **Failed:** adding loan forecasts up into a fund's losses, most tests of lenders' marking styles, and using the LLM as an extra input to the model. Of 38 tests with a bar set in advance, 20 passed, 3 passed but were not blind, 7 showed no difference and 8 failed.
- **A flaw we found in our own label:** of the 28 falls, 12 remain once averaging errors and equity stakes are removed. The main sealed forecast uses a corrected definition.
- **Falls are far more common here than in the market:** the 400 cases include every one of the 96 falls among 11,193 borrowers, so that there was something to find.
- **Out of scope:** frontier LLMs, and LLMs shown past cases. We tested gpt-oss-120b (pictured) and gpt-oss-20b, which saw none. The committees answered for 371 and 370 of the 400 loans.

## Repository layout

```text
ledger/      sealed forecasts, their rules and timestamps
llm2/        the LLM test: rules, 400 cases, every answer
results/     every result, next to the code that made it
audit/       the check that found the averaging errors
shadow/      the fund-level test, which failed
src/         data pipeline and models
notebooks/   the original runs
figures/     the pictures on this page and the code that draws them
docs/        results, scoreboard, sealed rounds, how to reproduce
verify.py    checks every seal
```

## Citation

```bibtex
@software{sharma2026bdc,
  author = {Sharma, Saurav},
  title  = {BDC Prediction Ledger},
  year   = {2026},
  url    = {https://github.com/saurav0369/bdc-prediction-ledger}
}
```

## License and contact

Code is released under the [MIT License](LICENSE). The data comes from public SEC filings; nothing here is a claim about any lender's practices, or investment advice. Built with Claude (Anthropic) as a coding and analysis assistant. Questions or ideas: open an issue or write to sauravsharma0369@gmail.com.
