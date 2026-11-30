# Shadow NAV pre-registration (written 2026-12-01, before the code below is run on real data)

## Question
The loan-level model forecasts deep markdowns one quarter ahead (AUC 0.905 on the 2026 holdout). Is that worth anything in dollars?
1. Does it concentrate the markdown dollars in the loans it flags?
2. Summed over a BDC's portfolio, does it forecast which BDCs' debt portfolios lose the most value next quarter?

## Frozen inputs
- The same Debt A panel, deep-markdown model and split as `llm2/build_cases.py` and notebooks 03 and 05. Train to 2025Q3; the forecast quarters t are 2026Q1 and 2026Q2; outcomes are at t+1.
- Boosting probability p(borrower, t). As a baseline, the current-mark ranking (lower mark means riskier).
- **Holding:** one BDC's debt position in one borrower at t, with tranches summed: cost C_t, fair value F_t and mark m_t = F_t / C_t. Holdings with cost ≤ 0 are dropped, and marks are clipped to [0, 1.5].
- **Continuing holding:** the same BDC holds the borrower at t+1, with mark m_{t+1}.
- **Realized markdown dollars** of a continuing holding: C_t × max(0, m_t − m_{t+1}). That is the fall in value at constant cost; repayments and new money are ignored.

## S1: dollar capture (primary)
- Rank borrower-quarters in the test set by p.
- **Capture@k** = the share of all realized markdown dollars, summed over continuing holdings, that falls in the top k% of borrower-quarters, for k = 1, 5 and 10.
- Compare with the same quantity under the current-mark ranking.
- **Pass:** capture@5% of boosting minus capture@5% of the current mark is greater than 0, with a 95% borrower-bootstrap interval (2,000 draws) excluding 0. Capture@1% and @10% are reported without a bar.

## S2: BDC-level shadow NAV (primary)
- E[drop | event] = the mean fall in average mark among training-period events (training data only).
- **Predicted markdown** of BDC b at t = Σ_holdings C_t × p × E[drop | event] / Σ_holdings F_t, over continuing holdings.
- **Realized markdown** = Σ C_t × (m_t − m_{t+1}) / Σ F_t over the same holdings. This is a signed, net change: positive means value fell.
- BDC-quarters with at least 20 continuing debt holdings are included.
- **Pass:** Spearman correlation between predicted and realized markdown ≥ 0.30, with a 95% interval from a bootstrap clustered by BDC excluding 0.
- **Secondary, no bar:** the same correlation for a naive predictor, the cost share of continuing holdings marked below 0.90 at t, and the difference between the two with an interval.

## Not tested here
- Whether traded BDC share prices already reflect the forecast, and the traded vs non-traded comparison. These need market price data and will be pre-registered separately before they are run.

## Reading
- A pass on S1 supports a statement of the form "the top 5% of flagged loans held X% of next quarter's markdown dollars, against Y% for the current-mark ranking".
- A pass on S2 supports "summed to the fund level, the forecast ranks BDCs by next-quarter debt-portfolio markdown".
- A failure is reported as a failure.
- Neither result says anything about any manager's practices or intent.
