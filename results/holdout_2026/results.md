# 2026 fresh holdout (Kaggle runs of 28 Nov 2026)

Label: a borrower's average mark across lenders is at least 70% of cost in quarter t, then falls below 70% in t+1 with a drop of at least 10 points of cost.
Training uses data to 2025Q3 only. The test quarters are 2026Q1–Q2.
The pass bar (boosting AUC ≥ 0.75 and Brier ≤ base-rate Brier) was written into each notebook before it ran. Intervals are 95% bootstrap intervals, resampling borrowers.

| Variant | Rows | Events | Boosting AUC [95% CI] | Brier ×1e3 (boosting / base rate) | World model − boosting AUC | Bar |
|---|---|---|---|---|---|---|
| All holdings | 13,162 | 181 | 0.918 [0.899, 0.938] | 12.20 / 13.55 | −0.097 [−0.131, −0.062] | Pass |
| **Debt only (primary)** | 11,193 | 96 | **0.905 [0.872, 0.938]** | 7.85 / 8.50 | −0.076 [−0.124, −0.033] | Pass |
| Debt with coupon or spread | 9,609 | 56 | 0.932 [0.892, 0.962] | 5.34 / 5.80 | −0.086 [−0.149, −0.029] | Pass |
| Equity only (contrast) | 2,195 | 89 | 0.865 [0.821, 0.903] | 33.90 / 38.85 | not run | Pass |

All-model tables are in `notebooks/02_*` and `notebooks/03_*`; run them on Kaggle to reproduce.

**Loans still marked at 90% of cost or more** (early-warning subset), boosting AUC:
- 0.852 on all holdings (59 events)
- 0.771 on debt only (28 events)
- 0.806 on debt with coupon or spread (13 events)

No intervals were computed for this subset, and the event counts are small.

**Caveats.** Both features and label come from marks, so part of the predictability is momentum. On Debt A, boosting slightly over-predicts: average 1.01% against a realised 0.86%.
