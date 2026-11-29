# Step 9 (R1): manager persistence on disjoint borrowers (first lien)

Pre-registered in `ledger/prereg_round1_addendum.md` (committed in d0791f4). Run on GitHub Actions, run 46246409685: https://github.com/saurav0369/bdc-prediction-ledger/actions/runs/46246409685

- Period A rows 6,103; period B rows on borrowers not co-held in A 3,558
- Spearman -0.17 [-0.68, 0.49] across 13 managers. **FAIL** (underpowered)
- Negative control: mean null -0.00, 95th pct +0.50, pass rate 0%. **OK**
- Positive control: Spearman 0.88 across 13 managers. Reported as NOT OK only because 13 < 15 managers, so no result could pass the bar; the planted bias itself was recovered.

Reading, as fixed in the pre-registration: underpowered, so manager marking style is not established. The point estimate on new borrowers is negative, so the step 8 manager-level pass may reflect the same sticky loan marks carried across periods.
