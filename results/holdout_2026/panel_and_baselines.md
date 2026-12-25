# Panel counts and no-model baselines

Transcribed from the output of the Kaggle runs of 27–29 November 2026. Rerun `notebooks/01_*`, `04_*` and `05_*` to reproduce them; the SEC adds filings over time, so a rerun gives slightly larger panel counts.

## Panel (data audit, 27 November 2026)

| Quantity | Value |
|---|---|
| BDCs | 204 |
| Filings | 2,298 |
| Holding rows | 1,065,763 |
| Borrowers after name normalisation | 64,350 |
| Borrower-quarters held by two or more BDCs | 56,867 (25.4%) |
| BDCs using the XBRL non-accrual tag | 2 |

## Boosting against rankings with no fitted model (first 2026 holdout)

Bar, written before the run: boosting beats ranking loans by their current mark by at least 0.02 AUC, with the interval above 0.

| Variant | Events | Current mark | Two-feature logistic | Boosting | Boosting minus current mark | Verdict |
|---|---|---|---|---|---|---|
| **Debt only (primary)** | 96 | 0.843 [0.785, 0.894] | 0.839 | 0.905 [0.871, 0.938] | **+0.062 [+0.025, +0.106]** | Pass |
| All holdings | 166 | 0.825 | 0.823 | 0.918 | +0.093 [+0.058, +0.132] | Pass |

The lowest lender's mark alone scores 0.846 on debt. The state-space world model scores 0.829 there (boosting minus 0.076).
On debt still marked at 90% or more (28 events): current mark 0.550, two-feature logistic 0.535, boosting 0.771. No intervals were computed for this subset.

## Lender persistence, all co-holders (first lien)

Spearman 0.41 [0.07, 0.65] across 49 lenders, 69,163 rows. Bar: at least 0.30 with the interval above 0. Pass, but it does not survive excluding same-manager peers: see `results/robustness/robustness_steps6_7.json`.
