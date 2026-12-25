# Ledger round 3 pre-registration: a corrected deep-markdown label (written 2026-12-25, before any number below was computed)

## Why this exists
An audit of the 96 deep markdowns in the first 2026 holdout (`audit/`, results in `results/audit/`) found that 71 are real falls of the same holdings. The other 25 are partly or wholly produced by how the label averages:

- The label takes the **equal-weighted mean over holding rows**. A $1.1 million tranche at 41% next to a $292 million loan at 98.5% counts as a deep markdown.
- When a lender drops out or a row appears, the average moves without any loan being marked down.
- Many names in the filings mix the company with headings and tranche text, so **one company can appear under several names**. The 96 events come from about 80 companies, so intervals that resample names are too narrow.

This file fixes a corrected label, seals new 2026Q4 forecasts under it, and says how earlier results are re-examined. Rounds 1, 1c and 2 are not changed and will be scored under their own rules.

## Known when this was written
- The audit, and an exploratory rescoring on it: on the real events boosting's AUC is 0.95 and the current mark's 0.86–0.87.
- The label rule below was checked on the 96 audited events. It keeps 69 of the 71 real ones and none of the other 25. That is how it was chosen, so the re-analysis of 2026Q1 and 2026Q2 is **not a blind test**. The sealed forecasts are.
- Round 2, Part A results under the original label.

- The code was tested on synthetic holdings, but that test read the real LLM answers. So the LLM comparisons in part C (original label, 400 cases) were seen once with company-level intervals, from 200 draws, before this file was committed. They were close to the published ones, and every single-analyst and committee gap on all cases stayed above 0. Nothing was changed after seeing them.

Not computed before this file was committed: any result under the corrected label on the whole holdout, events the original label missed, and company-level intervals for the full holdout.

## Corrected label
- **Rows:** the debt filter of the earlier rounds. Rows need a cost of at least $25,000 and a fair value of at least 0 (smaller or negative rows are unfunded commitments). CLO and structured-finance tranches, totals and cash lines are dropped.
- **Lender mark:** a lender's total fair value over its total cost in one borrower name and quarter, capped at 1.5.
- **Current mark:** the same ratio over all lenders, so larger positions count more. A name is eligible at 0.70 or more.
- **Event:** computed only over lenders that report the name in both quarters. Their combined mark is at least 0.70, then below 0.70 the next quarter, after a fall of at least 0.10. With no such lender, or if their combined mark is already below 0.70, the name is not scored; the number is reported.

## Model
`boosting` in `src/baselines.py`, same settings and the same ten features, computed from the corrected rows and marks: current, lowest and highest lender mark, their gap, number of lenders, last change and the change before it, coupon, spread, years to maturity. `base_rate` and `logistic` are reported for comparison. Nothing is tuned.

## Intervals
95%, from 2,000 draws, seed 0, resampling **companies** instead of names. `ledger/round3/companies.py` groups names by the first two distinctive words. It sometimes merges unrelated companies, which makes clusters larger.

## Tests
As in round 2, under the corrected label:
- **T1:** AUC at least 0.75, and Brier score no worse than the base rate's.
- **T2:** AUC minus that of the current mark at least 0.02, with an interval above 0.
- **T3:** on names marked at 0.90 or more, the interval of the AUC is above 0.50.
- **Power:** fewer than 50 events makes T1 and T2 underpowered, fewer than 20 events at 0.90 or more makes T3 underpowered. No verdict then.

### A. Sealed forecasts for 2026Q4 (blind)
- Trained on every pair with an outcome by 2026Q3. One forecast for every eligible name at 2026Q3 that has no later mark yet.
- The file also stores each lender's cost and fair value at 2026Q3, so later changes to the data cannot move the starting mark.
- Same sealing as round 2: at least 150 BDCs with 2026Q3 data and at most 20 with later data. The file is encrypted with the round 2 public key, and the hash of the plaintext is public and stamped with OpenTimestamps. Code and data are public, so others could rebuild the forecasts. The hash and the timestamp are the commitment, not the encryption.
- Scored by `ledger/round3/score.py` under the round 2 timing rule: the first SEC release with 2026Q4 data for at least 80% of the BDCs in the seal, no later than 2027-04-30. Round 2's sealed forecasts are also scored against the corrected label then, without a bar.
- Rounds 2 and 3 cover the same quarter and are not independent. **Round 3 is the main test of the headline claim**, because its label is sounder. Both are reported.

### B. Re-analysis of 2026Q1 and 2026Q2 (not blind)
Trained on outcomes up to 2025Q4. T1–T3 are applied to both quarters pooled; each quarter is also shown. If T1 or T2 fails, the paper's abstract says that the headline does not hold under the corrected label.

### C. Earlier results with company-level intervals
Recomputed under the original label:
- boosting and its gain over the current mark, for both 2026 quarters;
- on the 400 LLM cases, boosting minus each LLM setup, all cases and all committees as scored.

Where an earlier interval above 0 now includes 0, the scoreboard and the paper are corrected.

### D. LLM cases under the corrected label (not blind)
The same comparisons on the cases where the original and corrected labels agree, using the existing answers and the existing boosting scores. The number of cases dropped is reported.

## Reporting
Everything is reported whatever it shows. The sealed file is written before B, C and D are computed, and nothing changes after they are seen.
