# Results in detail

Every test with a bar set in advance is also listed, with dates, in [SCOREBOARD.md](SCOREBOARD.md).


**2026 fresh holdout.** Trained on data to 2025Q3, tested on 2026Q1–Q2 debt holdings it never saw (11,193 borrower-quarters, 96 events). Gradient boosting ranks next-quarter deep markdowns at **AUC 0.905 [0.872, 0.938]**, beats ranking by the current mark by **+0.062 [+0.025, +0.106]** and by the lowest lender's mark by **+0.060 [+0.023, +0.102]**. Bars were written before each run. [`results/holdout_2026/`](../results/holdout_2026/), [`results/robustness/`](../results/robustness/).

**A second quarter (pre-registered).** The same trained model, scored on 2026Q2 borrowers and 2026Q3 outcomes that had not been scored before (10,595 borrower-quarters, 93 events): **AUC 0.902 [0.866, 0.935]**, beating the current mark by **+0.051 [+0.012, +0.092]**. On loans still marked at 90% or more it scores 0.783 [0.687, 0.870], against 0.617 [0.488, 0.738] for the current mark. A plain logistic regression on the same features reaches 0.878 here, but 0.835 on 2026Q1, no better than the current mark there. [`ledger/round2/holdout_2026Q2.md`](../ledger/round2/holdout_2026Q2.md).

**We audited our own label.** The original label averages holding rows with equal weight, so it can move when a lender leaves or a tiny tranche is marked down. Checked against the raw holdings, 71 of the 96 events in the first holdout are real falls of the same holdings; across both 2026 quarters it is 143 of 187. A corrected label compares the same lenders in both quarters and weights by size. It was chosen after the first audit, so this is **not a blind test**:
- Boosting scores **AUC 0.930 [0.907, 0.950]** on both quarters (150 events) and beats the current mark by **+0.049 [+0.022, +0.079]**; on loans still marked at 90% or more, 0.843 [0.786, 0.893] against 0.668.
- On the 359 LLM cases where both labels agree, boosting beats every single analyst and both committees (+0.067 [+0.025, +0.123] for the 120B committee).
- One company can appear under several names. Resampling companies instead of names barely moves the intervals and changes no conclusion.
- The blind test under this label is sealed as round 3. Rules [`ledger/prereg_round3.md`](../ledger/prereg_round3.md); results [`ledger/round3/reanalysis.md`](../ledger/round3/reanalysis.md); audit [`audit/NOTES.md`](../audit/NOTES.md).

**LLM analysts vs the data model (pre-registered, 400 cases).** gpt-oss-120b and gpt-oss-20b, as single analysts with and without the base rate, and as three-persona committees. Pre-registration [`llm2/PREREGISTRATION.md`](../llm2/PREREGISTRATION.md); results [`results/step2/results.md`](../results/step2/results.md).
- Boosting ranks significantly better than every single-analyst setup (LLM AUC 0.64–0.81 vs 0.91). Single analysts are no better than the current mark (0.85).
- Committees (120 cases): boosting significantly better for 20B; **no difference shown for 120B** (+0.055 [−0.004, +0.120]). As pre-registered, the paper's title now names single analysts.
- The LLM adds no information as an extra input to boosting (+0.006 [−0.001, +0.013]).
- On loans still marked ≥ 90%, single analysts are near chance (0.45–0.59); boosting 0.78.
- **Erratum:** an early report said committees were better calibrated than the base rate; that used wrong weights on the committee subset and is withdrawn. [`results/step2/ERRATUM.md`](../results/step2/ERRATUM.md).
- **Committees on all cases** (extension decided after the 120-case result and [pre-registered as such](../llm2/PREREGISTRATION_2b.md); 371 and 370 of 400 cases scored by the cut-off): boosting ranks significantly better than both, by +0.053 [+0.010, +0.101] (120B) and +0.091 [+0.045, +0.140] (20B). On the new cases alone the 120B gap is not significant (+0.040 [−0.029, +0.113]). Committees are not better calibrated than the base rate, and rank no better than the current mark. On loans still marked ≥ 90% they are above chance (0.65 and 0.64). [`results/step2b/`](../results/step2b/results.md).

**Why the LLMs fail (exploratory, post hoc).** Told the base rate, the analysts mostly repeat it; without it, one answer (5%) covers 57–75% of loans; committee gains come from averaging personas, not debate; on healthy-looking loans they give one answer and ignore the coupon and lender disagreement. [`results/exploratory/`](../results/exploratory/).

**What did not work.**
- **Shadow NAV** (pre-registered): loan-level forecasts did not become fund-level markdown forecasts (top-5% dollar capture +0.013 [−0.006, +0.026]; fund-level Spearman 0.135 [−0.07, +0.34]). [`shadow/results.md`](../shadow/results.md).
- **Mark-change model (round 1c):** its first backtest, mostly on 2026Q1, showed a fund-level correlation of 0.35 [0.12, 0.54]. With both 2026 quarters complete it falls to 0.12 [−0.10, 0.31], below a naive measure (0.20). Both backtests are descriptive; the sealed 2026Q4 forecasts decide. [`ledger/round1c/backtest.md`](../ledger/round1c/backtest.md), [`ledger/round1c_full/backtest.md`](../ledger/round1c_full/backtest.md).
- **Lender and manager marking style:** fund-level persistence fails once same-manager peers are excluded (0.35 [−0.00, 0.64]); manager level passes narrowly (0.52 [0.01, 0.86]) but fails on disjoint borrowers (R1: −0.17 [−0.68, 0.49]). Not established.
- The state-space "borrower world model" ranked significantly worse than boosting in every test.
- An earlier 60-case pilot with a 7B model showed the same LLM pattern: [`results/pilot_llm/`](../results/pilot_llm/).

All results are reported as they came out.

## Limitations
- Labels are built from public filings. The non-accrual flag is recovered from footnotes, whose tagging changed in 2026. The deep-markdown label is built from marks, and so are the features. About a quarter of the original label's events are averaging artifacts; see the audit above.
- Borrower names are not fully cleaned: about half carry portfolio headings or tranche text, so lender counts are understated and one company can appear more than once.
- The LLM tests use two open models (gpt-oss-120b, gpt-oss-20b) and one 7B pilot model, zero-shot. They make no claim about frontier models or about LLMs given labelled examples.
- The 2026 holdout was analysed in several successive runs, so it is not a single untouched test.
- The manager map is built from fund names and may still miss affiliations. Lender deviations are relative statistics from public filings, not evidence about any lender's valuation practices or intent.
- Nothing here is investment advice.

