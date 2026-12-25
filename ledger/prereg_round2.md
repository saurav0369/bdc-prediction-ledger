# Ledger round 2 pre-registration: the headline model on complete data (written 2026-12-25, before any number below was computed)

## Why this exists
The headline result, gradient boosting ranking next-quarter deep markdowns, rests on one holdout that is almost entirely one quarter (2026Q1 to 2026Q2: 91 of its 96 events). Ledger round 1 sealed the same kind of forecast, but only for 1,082 early borrowers, and is expected to be underpowered. Its scoring rules promised a larger round once the 2026Q3 filings were complete. They now are, which allows two tests:

- **Part A, second-quarter holdout:** forecasts from 2026Q2 scored on 2026Q3 outcomes. These outcomes are public but have not been scored with this model.
- **Part B, sealed forecasts:** forecasts from 2026Q3 for 2026Q4, sealed before the 2026Q4 filings exist.

## Frozen parts
- **Data:** SEC BDC Data Sets built by `src/bdc_audit.py`, debt only (the primary filter of the first holdout), quarters up to 2026Q3.
- **Unit:** one borrower in one quarter, average mark across lenders at least 0.70.
- **Event:** the average mark is below 0.70 the next quarter, after a fall of at least 0.10. Borrowers with no mark the next quarter are not scored; their number is reported.
- **Model:** `boosting` in `src/baselines.py`, with the features and settings of the first holdout, unchanged. `base_rate` and `logistic` are reported for comparison. The state-space model is left out: it ranked below boosting in every earlier test and is already sealed in round 1.
- **Code:** `ledger/round2/common.py`, `run.py` and `score.py`, committed with this file.

## Tests, the same for both parts
Intervals are 95%, from 2,000 draws that resample borrowers, seed 0.
- **T1:** boosting AUC is at least 0.75 and its Brier score is no worse than the base rate's (the bar of the first holdout and of round 1).
- **T2:** boosting AUC minus the AUC of ranking by the current mark is at least 0.02, with an interval above 0 (the earlier bar).
- **T3:** on loans still marked at 0.90 or more, the interval of boosting's AUC is above 0.50.
- **Power:** fewer than 50 events makes T1 and T2 *underpowered*; fewer than 20 events among loans at 0.90 or more makes T3 *underpowered*. An underpowered test gets no verdict.
- **Reported without a bar:** the lowest-lender-mark ranking, logistic regression, average predictions against realised rates, and boosting minus the current mark on loans at 0.90 or more.

## Part A: details
- **Training:** exactly the split of the first holdout (outcomes up to 2025Q4), so the model is the one already reported.
- **Primary sample:** 2026Q2 borrowers, excluding any borrower held in 2026Q3 by a BDC whose 2026Q3 filing was filed by 2026-10-31. Those early outcomes were part of the first holdout.
- **Not primary, no bar:** all 2026Q2 rows, 2026Q1 rows (already reported), and both quarters pooled.
- **What is already known:** the round 1c-full run of 2026-12-11 used 2026Q3 marks to train and backtest a different model (size of mark changes) and published aggregate results. No deep-markdown result for 2026Q2 borrowers has been computed beyond the early filers above.

## Part B: details
- **Training:** every borrower-quarter whose next-quarter outcome is known by 2026Q3.
- **Forecasts:** every eligible borrower at 2026Q3, except any that already has a 2026Q4 mark in the data at sealing (some BDCs have quarters ending in October or November). The number dropped is in the manifest.
- **Sealing:** the run needs at least 150 BDCs with 2026Q3 data and at most 20 with later data. The forecast file is encrypted with `ledger/round2/public_key.pem` before anything is committed. The ciphertext, the SHA-256 of the plaintext and a manifest are public, and the plaintext's hash is stamped with OpenTimestamps. The private key is published with the plaintext at scoring. Part B is written before Part A is computed, in the same run.
- **Scoring:** `ledger/round2/score.py`, on the first SEC release with 2026Q4 data for at least 80% of the BDCs in the seal, and no later than 2027-04-30. The size of the fall is measured from the sealed 2026Q3 mark.
- **Overlap with round 1:** round 1 covers some of the same borrowers, on all holdings instead of debt only. The two are reported separately and are not independent.

## Reporting
Both parts are reported whatever they show, on the scoreboard and in the paper. If Part A fails T1 or T2, the paper's abstract says that the headline result did not repeat in a second quarter. Nothing in the model, the tests or the sealed file changes after Part A is seen.
