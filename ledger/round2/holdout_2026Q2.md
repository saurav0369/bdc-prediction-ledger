# Round 2, Part A: second-quarter holdout

Training is identical to the first 2026 holdout. Tests and bars: `ledger/prereg_round2.md`. Only the primary sample carries verdicts; the others are descriptive.

## Primary: 2026Q2 to 2026Q3, borrowers not seen before

10,595 borrower-quarters, 93 events (0.88%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.902 [0.866, 0.935]; Brier x1e3 8.11 vs 8.70 | PASS |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.051 [+0.012, +0.092] | PASS |
| T3: boosting above chance on loans still marked at 90% or more (30 events) | AUC 0.783 [0.687, 0.870] | PASS |

Reported without a bar:

- AUC: logistic 0.878 [0.832, 0.920]; current mark 0.852 [0.796, 0.901]; lowest lender mark 0.855 [0.805, 0.902].
- Boosting minus lowest lender mark: +0.047 [+0.014, +0.081].
- Average prediction: boosting 0.85%, base rate 0.91%; realised 0.88%.
- Loans still marked at 90% or more (9,929 rows): current mark 0.617 [0.488, 0.738]; boosting minus current mark +0.166 [+0.045, +0.297].

## All 2026Q2 rows (no bar applies)

11,387 borrower-quarters, 96 events (0.84%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.904 [0.867, 0.936]; Brier x1e3 7.85 vs 8.36 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.049 [+0.011, +0.087] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (30 events) | AUC 0.784 [0.691, 0.869] | no bar |

Reported without a bar:

- AUC: logistic 0.882 [0.840, 0.924]; current mark 0.855 [0.805, 0.906]; lowest lender mark 0.856 [0.805, 0.903].
- Boosting minus lowest lender mark: +0.048 [+0.018, +0.083].
- Average prediction: boosting 0.87%, base rate 0.91%; realised 0.84%.
- Loans still marked at 90% or more (10,652 rows): current mark 0.620 [0.500, 0.741]; boosting minus current mark +0.165 [+0.041, +0.285].

## For reference: 2026Q1 rows, already reported in the first holdout (no bar applies)

10,404 borrower-quarters, 91 events (0.87%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.902 [0.865, 0.935]; Brier x1e3 7.94 vs 8.66 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.065 [+0.025, +0.113] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (27 events) | AUC 0.759 [0.664, 0.852] | no bar |

Reported without a bar:

- AUC: logistic 0.835 [0.773, 0.892]; current mark 0.837 [0.776, 0.896]; lowest lender mark 0.841 [0.783, 0.893].
- Boosting minus lowest lender mark: +0.061 [+0.021, +0.106].
- Average prediction: boosting 0.99%, base rate 0.91%; realised 0.87%.
- Loans still marked at 90% or more (9,701 rows): current mark 0.531 [0.401, 0.666]; boosting minus current mark +0.228 [+0.089, +0.370].

## Both quarters pooled (no bar applies)

21,791 borrower-quarters, 187 events (0.86%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.903 [0.877, 0.926]; Brier x1e3 7.89 vs 8.50 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.057 [+0.029, +0.088] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (57 events) | AUC 0.772 [0.707, 0.834] | no bar |

Reported without a bar:

- AUC: logistic 0.859 [0.821, 0.893]; current mark 0.846 [0.806, 0.883]; lowest lender mark 0.849 [0.809, 0.884].
- Boosting minus lowest lender mark: +0.054 [+0.028, +0.083].
- Average prediction: boosting 0.93%, base rate 0.91%; realised 0.86%.
- Loans still marked at 90% or more (20,353 rows): current mark 0.577 [0.487, 0.667]; boosting minus current mark +0.195 [+0.103, +0.291].
