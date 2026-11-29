# Ledger round 1, addendum: pre-registered lender tests (written 2026-11-29)

Written before running any of the tests below. This file is hashed and published along with the round 1 hashes. It adds tests; it changes nothing in `ledger_round1_scoring_rules.md`.

## Why these tests
Lender marking persistence has been looked at four times on 2022Q3–2026Q3 data:
1. fund level, all co-holders: pass, 0.41;
2. fund level, same-manager peers excluded: fail, 0.35;
3. the same with a corrected manager map: fail, 0.35;
4. manager level: first lien pass, 0.52 [0.01, 0.86]; all debt fail.

The manager-level pass has a known confound. Periods A (2022Q3–2024Q2) and B (2024Q3–2026Q3) share many borrowers, and marks on the same loan are sticky, so part of the persistence could be the same loan carried across periods rather than a manager's marking style. No further test on the 2022Q3–2026Q3 data will be run beyond R1 below.

## Frozen inputs
- Manager map: `manager_map_v2.csv` (step 7; identical mapping used in step 8). SHA-256 recorded in the manifest.
- Manager first-lien optimism, full period 2022Q3–2026Q3: `manager_optimism_first_lien.csv` (step 8). SHA-256 recorded in the manifest.
- Manager staleness, episodes q0 ≤ 2026Q1: `manager_staleness.csv` (step 8). SHA-256 recorded in the manifest.
- Code: the step 8 notebook definitions (manager marks, deviations, episodes, capped lag of 2 quarters, threshold 0.80).

## R1: manager persistence on disjoint borrowers (runs now, once)
- Same as step 8 M1 (first lien, manager level, min 30 rows per period), except that in period B each manager is scored only on borrowers it did **not** co-hold in period A.
- **Pass:** Spearman ≥ 0.30, with a 95% manager-bootstrap interval excluding 0, across at least 15 managers. Fewer than 15 managers is reported as underpowered.
- The same two controls as step 8 must behave: label permutation (mean null in [−0.10, 0.10], pass rate < 10%) and the +3-point planted bias (must pass).
- **Reading, fixed now:**
  - Pass: the step 8 manager result is not explained by loan stickiness.
  - Fail or underpowered: the paper states that the manager-level pass may reflect loan-level stickiness, and that manager marking style is not established.

## F1: out-of-sample manager marking position (resolves with the first SEC release containing 2026Q4)
- Score A: frozen full-period manager optimism from `manager_optimism_first_lien.csv`.
- Score B: the same deviation statistic computed on 2026Q4 first-lien rows only, using borrowers each manager did not co-hold before 2026Q4, with a minimum of 15 rows per manager.
- **Pass:** the same bar as R1. Fewer than 15 managers is reported as underpowered, and the test is then repeated with each later quarter added (2027Q1, 2027Q2, …) until it reaches 15 managers or 2027Q4, whichever comes first. Every repeat is reported.

## F2: staleness persistence and the optimism–staleness link (forward episodes)
- Episodes with q0 ≥ 2026Q3, defined exactly as in step 8 (any manager first marks the borrower below 0.80; borrower in the panel the quarter before; at least 2 managers holding at q0; lag capped at 2 quarters; managers that exit before marking down are dropped).
- **F2a, staleness persistence:** Spearman between frozen staleness (`manager_staleness.csv`) and staleness on forward episodes, among managers with at least 5 forward episodes.
- **F2b, link:** Spearman between frozen first-lien optimism and staleness on forward episodes, among managers with at least 30 first-lien rows and at least 5 forward episodes.
- **Pass (each):** the same bar as R1.
- Evaluated when at least 15 managers qualify, or at the first release containing 2027Q4, whichever comes first. Below 15 managers it is reported as underpowered.
- For the record: the step 8 descriptive link was weak (Spearman 0.20 across 18 managers, no interval); it is not a finding.

## Reporting
All results are reported whatever they show: in the paper's next version, in the repository and alongside the round 1 reveal. Manager names appear only as relative statistics from public filings, never as claims about any manager's practices or intent.
