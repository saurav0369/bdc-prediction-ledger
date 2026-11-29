# Step 8: manager-level persistence and staleness

## M1: manager marking persistence (first lien primary)
- first_lien: 15,539 manager rows. Spearman 0.52 [0.01, 0.86] across 20 managers. **PASS**
- all_debt: 42,343 manager rows. Spearman 0.39 [-0.03, 0.73] across 32 managers. **FAIL**
- Negative control (labels permuted, 50x): mean null -0.05, 95th pct +0.43, pass rate 6%. **OK**
- Positive control (+3 pts for half the managers): Spearman 0.90. **OK**

## M2: staleness persistence (all debt)
- 183 episodes ({'early': 87, 'late': 96}), 462 manager-episodes. Spearman 0.23 [-0.37, 0.78] across 14 managers. **FAIL** (underpowered)
- Negative control: mean null -0.01, pass rate 0%. **OK**

Full tables: ../../ledger/frozen/manager_optimism_first_lien.csv and manager_staleness.csv. These are relative statistics from public filings, not claims about any manager's practices or intent.
