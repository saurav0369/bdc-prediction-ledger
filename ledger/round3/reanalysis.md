# Round 3: re-analysis under the corrected label

Rules: `ledger/prereg_round3.md`. Intervals resample companies, not names. **Not a blind test**: the corrected label was chosen after an audit of the first holdout. The blind test is the sealed 2026Q4 file.

# B. Corrected label

28,228 eligible name-quarters; 7,068 not scored (no lender in both quarters, or already below 70%).

## 2026Q1 and 2026Q2 pooled (bars apply, not blind)

21,160 borrower-quarters, 150 events (0.71%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.930 [0.907, 0.950]; Brier x1e3 6.43 vs 7.04 | PASS |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.049 [+0.022, +0.079] | PASS |
| T3: boosting above chance on loans still marked at 90% or more (44 events) | AUC 0.843 [0.786, 0.893] | PASS |

Reported without a bar:

- AUC: logistic 0.895 [0.859, 0.927]; current mark 0.881 [0.842, 0.916]; lowest lender mark 0.883 [0.844, 0.917].
- Boosting minus lowest lender mark: +0.047 [+0.020, +0.076].
- Average prediction: boosting 0.76%, base rate 0.79%; realised 0.71%.
- Loans still marked at 90% or more (19,942 rows): current mark 0.668 [0.565, 0.764]; boosting minus current mark +0.175 [+0.087, +0.270].

## 2026Q1 (no bar)

10,106 borrower-quarters, 68 events (0.67%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.947 [0.915, 0.970]; Brier x1e3 5.95 vs 6.69 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.058 [+0.019, +0.109] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (17 events) | AUC 0.866 [0.780, 0.939] | no bar |

Reported without a bar:

- AUC: logistic 0.887 [0.815, 0.940]; current mark 0.889 [0.820, 0.942]; lowest lender mark 0.902 [0.839, 0.949].
- Boosting minus lowest lender mark: +0.045 [+0.006, +0.094].
- Average prediction: boosting 0.82%, base rate 0.79%; realised 0.67%.
- Loans still marked at 90% or more (9,517 rows): current mark 0.636 [0.435, 0.813]; boosting minus current mark +0.230 [+0.077, +0.415].

## 2026Q2 (no bar)

11,054 borrower-quarters, 82 events (0.74%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.917 [0.880, 0.948]; Brier x1e3 6.86 vs 7.36 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.043 [+0.005, +0.084] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (27 events) | AUC 0.831 [0.749, 0.896] | no bar |

Reported without a bar:

- AUC: logistic 0.901 [0.851, 0.944]; current mark 0.874 [0.818, 0.927]; lowest lender mark 0.868 [0.810, 0.922].
- Boosting minus lowest lender mark: +0.049 [+0.011, +0.091].
- Average prediction: boosting 0.70%, base rate 0.79%; realised 0.74%.
- Loans still marked at 90% or more (10,425 rows): current mark 0.690 [0.567, 0.800]; boosting minus current mark +0.142 [+0.030, +0.254].

## Where the two labels differ

Of 21,084 name-quarters with both labels: 130 events under both, 30 only under the original label, 13 only under the corrected one. 27 original events have no corrected label.

# C. Original label with company-level intervals

## 2026Q1 and 2026Q2 pooled

21,791 borrower-quarters, 187 events (0.86%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.903 [0.874, 0.928]; Brier x1e3 7.89 vs 8.50 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.057 [+0.028, +0.089] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (57 events) | AUC 0.772 [0.696, 0.837] | no bar |

Reported without a bar:

- AUC: logistic 0.859 [0.817, 0.894]; current mark 0.846 [0.804, 0.884]; lowest lender mark 0.849 [0.806, 0.884].
- Boosting minus lowest lender mark: +0.054 [+0.028, +0.082].
- Average prediction: boosting 0.93%, base rate 0.91%; realised 0.86%.
- Loans still marked at 90% or more (20,353 rows): current mark 0.577 [0.481, 0.670]; boosting minus current mark +0.195 [+0.094, +0.297].

## 2026Q1

10,404 borrower-quarters, 91 events (0.87%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.902 [0.856, 0.936]; Brier x1e3 7.94 vs 8.66 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.065 [+0.024, +0.115] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (27 events) | AUC 0.759 [0.657, 0.849] | no bar |

Reported without a bar:

- AUC: logistic 0.835 [0.764, 0.893]; current mark 0.837 [0.764, 0.893]; lowest lender mark 0.841 [0.774, 0.892].
- Boosting minus lowest lender mark: +0.061 [+0.022, +0.109].
- Average prediction: boosting 0.99%, base rate 0.91%; realised 0.87%.
- Loans still marked at 90% or more (9,701 rows): current mark 0.531 [0.389, 0.667]; boosting minus current mark +0.228 [+0.100, +0.373].

## 2026Q2, all rows

11,387 borrower-quarters, 96 events (0.84%).

| Test | Result | Verdict |
|---|---|---|
| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC 0.904 [0.857, 0.940]; Brier x1e3 7.85 vs 8.36 | no bar |
| T2: boosting beats the current mark by at least 0.02, interval above 0 | +0.049 [+0.009, +0.093] | no bar |
| T3: boosting above chance on loans still marked at 90% or more (30 events) | AUC 0.784 [0.684, 0.872] | no bar |

Reported without a bar:

- AUC: logistic 0.882 [0.833, 0.926]; current mark 0.855 [0.797, 0.909]; lowest lender mark 0.856 [0.800, 0.906].
- Boosting minus lowest lender mark: +0.048 [+0.015, +0.084].
- Average prediction: boosting 0.87%, base rate 0.91%; realised 0.84%.
- Loans still marked at 90% or more (10,652 rows): current mark 0.620 [0.494, 0.735]; boosting minus current mark +0.165 [+0.031, +0.302].

## LLM cases, original label (400 cases from 371 companies; the 96 events come from 78)

| Ranker | n (events) | Its AUC | Boosting | Boosting minus it [95% CI] | On marks of 90% or more: gap (events) |
|---|---|---|---|---|---|
| 120B single, base rate stated | 400 (96) | 0.699 | 0.913 | +0.213 [+0.144, +0.285] | +0.325 [+0.155, +0.491] (28) |
| 120B single, no base rate | 400 (96) | 0.813 | 0.913 | +0.099 [+0.063, +0.142] | +0.294 [+0.202, +0.384] (28) |
| 120B committee, base rate stated | 371 (94) | 0.858 | 0.911 | +0.053 [+0.010, +0.101] | +0.131 [-0.016, +0.284] (28) |
| 20B single, base rate stated | 400 (96) | 0.638 | 0.913 | +0.275 [+0.199, +0.346] | +0.187 [+0.017, +0.353] (28) |
| 20B single, no base rate | 399 (95) | 0.806 | 0.912 | +0.106 [+0.067, +0.148] | +0.206 [+0.103, +0.310] (27) |
| 20B committee, base rate stated | 370 (94) | 0.821 | 0.911 | +0.091 [+0.044, +0.141] | +0.144 [+0.015, +0.272] (28) |
| current mark | 400 (96) | 0.849 | 0.913 | +0.063 [+0.020, +0.110] |  |

# D. LLM cases where both labels agree (359 cases, 63 events)

| Ranker | n (events) | Its AUC | Boosting | Boosting minus it [95% CI] | On marks of 90% or more: gap (events) |
|---|---|---|---|---|---|
| 120B single, base rate stated | 359 (63) | 0.711 | 0.957 | +0.246 [+0.164, +0.340] | +0.401 [+0.187, +0.585] (15) |
| 120B single, no base rate | 359 (63) | 0.864 | 0.957 | +0.093 [+0.054, +0.146] | +0.324 [+0.244, +0.403] (15) |
| 120B committee, base rate stated | 332 (62) | 0.890 | 0.957 | +0.067 [+0.025, +0.123] | +0.220 [+0.063, +0.390] (15) |
| 20B single, base rate stated | 359 (63) | 0.636 | 0.957 | +0.321 [+0.234, +0.410] | +0.358 [+0.160, +0.551] (15) |
| 20B single, no base rate | 358 (62) | 0.867 | 0.957 | +0.090 [+0.045, +0.136] | +0.225 [+0.089, +0.353] (14) |
| 20B committee, base rate stated | 331 (62) | 0.868 | 0.956 | +0.088 [+0.038, +0.144] | +0.175 [+0.006, +0.343] (15) |
| current mark | 359 (63) | 0.887 | 0.957 | +0.070 [+0.028, +0.129] |  |

Cases dropped in D: 21 events the corrected label does not confirm, 0 it adds, 20 without a corrected label. Per case: `llm_cases.csv`.
