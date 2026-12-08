# BDC Prediction Ledger

**Public, sealed forecasts of private-credit loan distress, built only from SEC filings and scored after the outcomes are known.**

U.S. business development companies (BDCs) report a fair value for every private loan they hold. These marks are Level 3 estimates set by the lenders themselves, and about a quarter of borrower-quarters are held by two or more BDCs at once. This repository turns those public filings into next-quarter risk forecasts. It commits to each forecast in advance with a SHA-256 hash, so the track record cannot be edited afterwards.

## Sealed rounds

| Round | Sealed (UTC) | As of | Predicts | Rows | Commitment | Status |
|---|---|---|---|---|---|---|
| 1 | 2026-11-27 23:56 | 2026Q3 | 2026Q4 deep markdowns, all models | 1,082 | predictions SHA-256 `083f97a3d4f50da4d18ad9a0be958fac7d2177af039dadeb7e41aa06ed65c737`; scoring rules `d4b4242c0e709416f823e1e5b1e9393bc9328b36775643d56c3b318120d7e43d`; OpenTimestamps proof in [`ledger/timestamps/`](ledger/timestamps/) | Sealed; reveal after the 2026Q4 filings |
| 1c | 2026-12-07 10:43 | 2026Q3 | 2026Q4 mark change per holding | 911 (3 BDCs) | encrypted file, plaintext hash and manifest in [`ledger/round1c/`](ledger/round1c/); rules [`ledger/prereg_round1c.md`](ledger/prereg_round1c.md) | Sealed (encrypted commit-reveal); key published at scoring |
| 1c-full | automatic | 2026Q3 | same, all BDCs | — | [`ledger/prereg_round1c_amendment.md`](ledger/prereg_round1c_amendment.md); runs daily until 150+ BDCs have 2026Q3 data | Waiting for SEC data |

Forward lender tests R1, F1 and F2 are pre-registered in [`ledger/prereg_round1_addendum.md`](ledger/prereg_round1_addendum.md) (SHA-256 `2f91f264…ff65`). Since 2026-12-08 every version of every pre-registration file gets an OpenTimestamps (Bitcoin) proof automatically: [`ledger/timestamps/prereg/`](ledger/timestamps/prereg/).

## Results so far

**2026 fresh holdout.** Trained on data to 2025Q3, tested on 2026Q1–Q2 debt holdings it never saw (11,193 borrower-quarters, 96 events). Gradient boosting ranks next-quarter deep markdowns at **AUC 0.905 [0.872, 0.938]**, beats ranking by the current mark by **+0.062 [+0.025, +0.106]** and by the lowest lender's mark by **+0.060 [+0.023, +0.102]**. Bars were written before each run. [`results/holdout_2026/`](results/holdout_2026/), [`results/robustness/`](results/robustness/).

**LLM analysts vs the data model (pre-registered, 400 cases).** gpt-oss-120b and gpt-oss-20b, as single analysts with and without the base rate, and as three-persona committees. Pre-registration [`llm2/PREREGISTRATION.md`](llm2/PREREGISTRATION.md); results [`results/step2/results.md`](results/step2/results.md).
- Boosting ranks significantly better than every single-analyst setup (LLM AUC 0.64–0.81 vs 0.91). Single analysts are no better than the current mark (0.85).
- Committees (120 cases): boosting significantly better for 20B; **no difference shown for 120B** (+0.055 [−0.004, +0.120]). As pre-registered, the paper's title now names single analysts.
- The LLM adds no information as an extra input to boosting (+0.006 [−0.001, +0.013]).
- On loans still marked ≥ 90%, the LLMs are near chance (0.45–0.59); boosting 0.78.
- **Erratum:** an early report said committees were better calibrated than the base rate; that used wrong weights on the committee subset and is withdrawn. [`results/step2/ERRATUM.md`](results/step2/ERRATUM.md).
- **Running:** committees on all 400 cases (step 2b), pre-registered with a disclosed reason: [`llm2/PREREGISTRATION_2b.md`](llm2/PREREGISTRATION_2b.md).

**Why the LLMs fail (exploratory, post hoc).** Told the base rate, the analysts mostly repeat it; without it, one answer (5%) covers 57–75% of loans; committee gains come from averaging personas, not debate; on healthy-looking loans they give one answer and ignore the coupon and lender disagreement. [`results/exploratory/`](results/exploratory/).

**What did not work.**
- **Shadow NAV** (pre-registered): loan-level forecasts did not become fund-level markdown forecasts (top-5% dollar capture +0.013 [−0.006, +0.026]; fund-level Spearman 0.135 [−0.07, +0.34]). [`shadow/results.md`](shadow/results.md).
- **Lender and manager marking style:** fund-level persistence fails once same-manager peers are excluded (0.35 [−0.00, 0.64]); manager level passes narrowly (0.52 [0.01, 0.86]) but fails on disjoint borrowers (R1: −0.17 [−0.68, 0.49]). Not established.
- The state-space "borrower world model" ranked significantly worse than boosting in every test.
- An earlier 60-case pilot with a 7B model showed the same LLM pattern: [`results/pilot_llm/`](results/pilot_llm/).

All results are reported as they came out.

## Reproduce

Each notebook in [`notebooks/`](notebooks/) is self-contained: it embeds the code from `src/` and checks the files against md5 hashes before running. To run one, open it on Kaggle with **Internet on** and choose **Save & Run All**. The SEC requires a contact line for downloads, so set `USER_AGENT` to your own name and email in the first cell.

| Notebook | What it does | Runtime |
|---|---|---|
| `01_llm_pilot.ipynb` | Data models vs Qwen2.5-7B single analyst and committee; base-rate intervention | About 70 min on a T4 |
| `02_holdout_2026_and_ledger.ipynb` | 2026 holdout on all holdings; seals ledger round 1 | About 1.5 h on CPU |
| `03_debt_only_check.ipynb` | The same holdout on debt only, debt with coupon, and equity | About 1.5 h on CPU |
| `04_lender_marking.ipynb` | Lender deviation on shared loans, persistence, disagreement as a signal | About 30 min on CPU |
| `05_trivial_baselines.ipynb` | Boosting vs no-model rankings (current mark, lowest mark, change, disagreement) | About 30 min on CPU |
| `06_importance_and_checks.ipynb` | Feature importance; boosting vs lowest-lender ranking; persistence excluding same-manager peers | About 30 min on CPU |
| `07_affiliate_rerun.ipynb` | Rerun of the same-manager check with a corrected manager map (run after seeing 06) | About 15 min on CPU |
| `08_manager_and_staleness.ipynb` | Manager-level persistence and staleness, with permutation and planted-bias controls | About 25 min on CPU |
| `09_disjoint_check_R1.ipynb` | Pre-registered test R1: manager persistence on borrowers not co-held in the earlier period | About 20 min on CPU |

Later steps run on GitHub Actions with no local machine: [`.github/workflows/`](.github/workflows/) (`llm2.yml` LLM runs via the Groq API, `shadow.yml`, `round1c.yml`, `round1c_full.yml`, `stamp_prereg.yml`). Each result folder holds its scoring script.

`01` embeds an earlier `baselines.py` (md5 `f19e6a01…`). The newer one adds only the deep-markdown label, which `01` does not use.

## Layout
```
src/        data pipeline (bdc_audit.py), labels and models (baselines.py, bwm.py), LLM harness (prompts.py, committee.py, llm_run.py)
notebooks/  the Kaggle runs above
ledger/     scoring rules and manifests for sealed rounds (predictions withheld until reveal)
llm2/       pre-registered LLM test: cases, labels, prompts, runner, scoring, per-case outputs
shadow/     pre-registered shadow NAV test
results/    holdout tables, robustness checks, LLM results and erratum, exploratory analyses, pilot
```

## Limitations
- Labels are built from public filings. The non-accrual flag is recovered from footnotes, whose tagging changed in 2026. The deep-markdown label is built from marks, and so are the features.
- The LLM tests use two open models (gpt-oss-120b, gpt-oss-20b) and one 7B pilot model, zero-shot. They make no claim about frontier models or about LLMs given labelled examples.
- The 2026 holdout was analysed in several successive runs, so it is not a single untouched test.
- The manager map is built from fund names and may still miss affiliations. Lender deviations are relative statistics from public filings, not evidence about any lender's valuation practices or intent.
- Nothing here is investment advice.

## Disclosure
Code, analysis and documentation were written with the help of Claude (Anthropic) models, under the author's direction. A separate Claude session reviewed the results adversarially (an in-project AI reading, not peer review). No part of this work has been externally peer reviewed.

**Author:** Saurav Sharma · sauravsharma0369@gmail.com · ORCID [0009-0009-7002-9865](https://orcid.org/0009-0009-7002-9865)
