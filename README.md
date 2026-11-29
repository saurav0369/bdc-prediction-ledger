# BDC Prediction Ledger

**Public, sealed forecasts of private-credit loan distress, built only from SEC filings and scored after the outcomes are known.**

U.S. business development companies (BDCs) report a fair value for every private loan they hold. These marks are Level 3 estimates set by the lenders themselves, and about a quarter of borrower-quarters are held by two or more BDCs at once. This repository turns those public filings into next-quarter risk forecasts. It commits to each forecast in advance with a SHA-256 hash, so the track record cannot be edited afterwards.

## Sealed rounds

**Addendum (2026-11-29):** pre-registered lender tests R1, F1 and F2, with frozen manager scores: [`ledger/prereg_round1_addendum.md`](ledger/prereg_round1_addendum.md), SHA-256 `2f91f26403ef58eb3feeb6e4d13055b7eb9558a084a85ef76066ec684ec1ff65`. Hashes of the frozen inputs are in [`ledger/prereg_round1_addendum_manifest.json`](ledger/prereg_round1_addendum_manifest.json).

| Round | Sealed (UTC) | As of | Predicts | Rows | Predictions SHA-256 | Scoring rules SHA-256 | Status |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-27 23:56 | 2026Q3 | 2026Q4 events | 1,082 | `083f97a3d4f50da4d18ad9a0be958fac7d2177af039dadeb7e41aa06ed65c737` | `d4b4242c0e709416f823e1e5b1e9393bc9328b36775643d56c3b318120d7e43d` | Sealed; reveal after the 2026Q4 filings |

The predictions file is withheld until its outcomes can be observed. Its scoring rules are published in full in [`ledger/`](ledger/), and were fixed before any outcome existed. Round 1 covers only the BDCs whose 2026Q3 filings were in the SEC data at sealing, so it is expected to be underpowered. It tests the sealing process.

## Results so far

**2026 fresh holdout.** The model was trained on data to 2025 and tested on 2026Q1–Q2 outcomes it never saw: debt holdings only, 11,193 borrower-quarters, 96 events. Gradient boosting ranks next-quarter deep markdowns at **AUC 0.905 [0.872, 0.938]**, with a Brier score below the base rate's. The pass bar was written before the run. Full tables: [`results/holdout_2026/`](results/holdout_2026/).

**LLM roleplay committees (pilot, 60 cases).** A 7B open-weights model is used both as a single analyst and as a three-persona committee with a chair. It overstated non-accrual risk by 31–64×. Stating the base rate in the prompt either collapsed the single analyst onto that rate (AUC 0.50) or left the committee ranking significantly worse than boosting. The chair also ranked worse than a plain average of its own members. Details: [`results/pilot_llm/`](results/pilot_llm/).

**Robustness of the holdout result.** Boosting beats ranking loans by their current mark by **+0.062 [+0.025, +0.106]** AUC and by the lowest lender's mark by **+0.060 [+0.023, +0.102]**. Feature importance shows the gain comes mostly from a nonlinear reading of the mark history (marks alone: 0.886), then the coupon; loan terms alone give 0.660. Details: [`results/robustness/`](results/robustness/).

**What did not work.**
- The state-space "borrower world model" ranked significantly worse than gradient boosting in every test.
- Lender disagreement did not significantly predict markdowns on still-healthy loans.
- Lender marking persistence: a lender's position relative to peers on shared first-lien loans correlates across periods (Spearman 0.41 [0.07, 0.65]), but most of that overlap is between funds of the same manager. Excluding same-manager peers gives 0.35 [−0.00, 0.64] across 38 lenders, which fails the pre-registered bar. A rerun with a corrected manager map gave the same result. Lender-level persistence is not established.

- Manager level (step 8): first-lien marking position persists narrowly, 0.52 [0.01, 0.86] across 20 managers; all debt fails; staleness persistence is underpowered (14 managers). This was the fourth look at persistence, so it is suggestive only. Test R1 checks whether it survives on disjoint borrowers.

All of these are reported as they came out.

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

`01` embeds an earlier `baselines.py` (md5 `f19e6a01…`). The newer one adds only the deep-markdown label, which `01` does not use.

## Layout
```
src/        data pipeline (bdc_audit.py), labels and models (baselines.py, bwm.py), LLM harness (prompts.py, committee.py, llm_run.py)
notebooks/  the Kaggle runs above
ledger/     scoring rules and manifests for sealed rounds (predictions withheld until reveal)
results/    per-case LLM pilot predictions, analysis script, holdout tables, robustness checks and the manager map
```

## Limitations
- Labels are built from public filings. The non-accrual flag is recovered from footnotes, whose tagging changed in 2026. The deep-markdown label is built from marks, and so are the features.
- The LLM comparison is a 60-case pilot with one 7B model. It makes no claim about frontier models.
- The 2026 holdout was analysed in several successive runs, so it is not a single untouched test.
- The manager map is built from fund names and may still miss affiliations. Lender deviations are relative statistics from public filings, not evidence about any lender's valuation practices or intent.
- Nothing here is investment advice.

## Disclosure
Code, analysis and documentation were written with the help of Claude (Anthropic) models, under the author's direction. No part of this work has been externally peer reviewed.

**Author:** Saurav Sharma · sauravsharma0369@gmail.com · ORCID [0009-0009-7002-9865](https://orcid.org/0009-0009-7002-9865)
