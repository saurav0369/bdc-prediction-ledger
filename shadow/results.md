# Shadow NAV results (S1, S2)

Pre-registered in `shadow/PREREGISTRATION.md`.

Continuing debt holdings in the 2026 test quarters: 18,058; realized markdown dollars: $4,495,892,059.

## S1: share of next-quarter markdown dollars in the top-ranked loans

| top % of borrower-quarters | boosting | current mark |
|---|---|---|
| 1% | 4.2% | 3.9% |
| 5% | 19.4% | 18.1% |
| 10% | 31.5% | 32.8% |

- Boosting minus current mark at 5%: +0.013 [-0.006, +0.026]. **FAIL**

## S2: BDC-level predicted vs realized debt-portfolio markdown

- 102 BDC-quarters from 100 BDCs (at least 20 continuing debt holdings); E[drop | event] = 0.356
- Spearman, shadow NAV forecast vs realized: +0.135 [-0.070, +0.335]. **FAIL**
- Naive predictor (cost share marked below 0.90): +0.237 [+0.028, +0.431]; difference -0.102 [-0.269, +0.058] (no bar)