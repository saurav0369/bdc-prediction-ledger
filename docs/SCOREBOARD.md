# Scoreboard: every test with a bar set in advance

Each row is a test whose pass bar was written down before the run: in the notebook (early holdout runs) or as a pre-registration committed to this repository. Failures and corrections stay on the board. Intervals are 95%, from bootstraps that resample borrower names unless noted. One company can appear under several names; resampling companies instead changes no conclusion for debt in either 2026 quarter or for the LLM tests on all cases ([re-analysis](../ledger/round3/reanalysis.md)).

**So far:** 38 verdicts, failures included. Two were corrected by an erratum, and three come from a re-analysis that was not blind. Six more tests are sealed, and one added check is registered. The same table as data: [`scoreboard.csv`](scoreboard.csv).

| Claim | Verdicts |
|:--|:--|
| The data model works on new quarters | 12 passed |
| The data model ranks better than LLMs | 7 passed, 1 no difference |
| LLM odds are worse than the base rate | 2 passed, 6 no difference |
| The LLM adds to the data model | 1 failed |
| Loan forecasts predict dollars | 2 failed |
| Lenders have a marking style | 2 passed, 5 failed |

## Data model on the 2026 holdout

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| 2026-11-28 | Boosting, all holdings | AUC ≥ 0.75 and Brier ≤ base rate | 0.918 [0.899, 0.938] | Pass |
| 2026-11-28 | Boosting, debt only (primary) | same | 0.905 [0.872, 0.938] | Pass |
| 2026-11-28 | Boosting, debt with coupon or spread | same | 0.932 [0.892, 0.962] | Pass |
| 2026-11-28 | Boosting, equity only | same | 0.865 [0.821, 0.903] | Pass |
| 2026-11-29 | Boosting beats ranking by current mark | gain ≥ 0.02, interval above 0 | +0.062 [+0.025, +0.106] | Pass |
| 2026-11-29 | Boosting beats ranking by lowest lender's mark | interval above 0 | +0.060 [+0.023, +0.102] | Pass |

## Second-quarter holdout ([`ledger/prereg_round2.md`](../ledger/prereg_round2.md), Part A)

The same trained model on the next quarter: 2026Q2 borrowers, 2026Q3 outcomes (10,595 borrower-quarters, 93 events). Many of these borrowers were also in the first holdout; their outcomes here had not been scored before.

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| 2026-12-25 | T1: boosting, debt only | AUC ≥ 0.75 and Brier ≤ base rate | 0.902 [0.866, 0.935] | Pass |
| 2026-12-25 | T2: boosting beats ranking by current mark | gain ≥ 0.02, interval above 0 | +0.051 [+0.012, +0.092] | Pass |
| 2026-12-25 | T3: boosting on loans still marked ≥ 90% (30 events) | interval above 0.50 | 0.783 [0.687, 0.870] | Pass |

## Corrected label, both quarters ([`ledger/prereg_round3.md`](../ledger/prereg_round3.md), Part B)

**Not a blind test.** An [audit](../results/audit/both_quarters/summary.md) found that 44 of the 187 original events in the two 2026 quarters were partly or wholly produced by averaging. The label was corrected after seeing the audit of the first holdout, then applied to both quarters (21,160 borrower-quarters, 150 events). Intervals resample companies. The blind test is the sealed round 3.

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| 2026-12-25 | T1: boosting, corrected label | AUC ≥ 0.75 and Brier ≤ base rate | 0.930 [0.907, 0.950] | Pass (not blind) |
| 2026-12-25 | T2: boosting beats ranking by current mark | gain ≥ 0.02, interval above 0 | +0.049 [+0.022, +0.079] | Pass (not blind) |
| 2026-12-25 | T3: boosting on loans still marked ≥ 90% (44 events) | interval above 0.50 | 0.843 [0.786, 0.893] | Pass (not blind) |

## Lender and manager marking

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| before 2026-11-29 | Lender position persists, first lien, all co-holders | Spearman ≥ 0.30, interval above 0 | 0.41 [0.07, 0.65] | Pass |
| 2026-11-29 | Same, excluding same-manager peers | same | 0.35 [−0.00, 0.64] | Fail |
| 2026-11-29 | Same, corrected manager map (run after seeing the previous row) | same | 0.35 [−0.00, 0.64] | Fail |
| 2026-11-29 | Manager position persists, first lien | same, with permutation and planted-bias controls | 0.52 [0.01, 0.86] | Pass (narrow) |
| 2026-11-29 | Manager position persists, all debt (secondary) | same | 0.39 [−0.03, 0.73] | Fail |
| 2026-11-29 | Manager slowness to mark down persists | same | 0.23 [−0.37, 0.78] | Fail (underpowered) |
| 2026-11-29 | R1: manager position on borrowers not co-held earlier | same | −0.17 [−0.68, 0.49] | Fail |

## From loans to dollars ([`shadow/`](../shadow/))

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| 2026-11-30 | S1: top 5% by boosting hold more markdown dollars than top 5% by current mark | interval above 0 | +0.013 [−0.006, +0.026] | Fail |
| 2026-11-30 | S2: fund-level predicted vs realised markdown | Spearman ≥ 0.30, interval above 0 | 0.135 [−0.070, +0.335] | Fail |

## LLM analysts vs the data model ([`llm2/PREREGISTRATION.md`](../llm2/PREREGISTRATION.md), scored 2026-12-05)

H1: boosting AUC minus LLM AUC (positive favours boosting). H2: LLM Brier minus base-rate Brier.

| Test | 120B | 20B |
|---|---|---|
| H1, single analyst told the base rate | +0.213 [+0.144, +0.284] — data model better | +0.275 [+0.203, +0.350] — data model better |
| H1, single analyst | +0.099 [+0.065, +0.137] — data model better | +0.106 [+0.063, +0.149] — data model better |
| H1, committee (120 cases) | +0.055 [−0.004, +0.120] — **no difference shown** | +0.077 [+0.022, +0.133] — data model better |
| H2, single analyst told the base rate | no difference shown | no difference shown |
| H2, single analyst | worse than base rate | worse than base rate |
| H2, committee | **corrected:** no difference shown ([erratum](../results/step2/ERRATUM.md)) | **corrected:** no difference shown |
| H4, LLM as an extra input to boosting (gain ≥ 0.01, interval above 0) | +0.006 [−0.001, +0.013] — adds nothing | — |

## Committees on all cases ([`llm2/PREREGISTRATION_2b.md`](../llm2/PREREGISTRATION_2b.md), scored 2026-12-25)

This extension was decided after the 120-case committee result above and pre-registered as such. It was scored on the answers returned by the cut-off, 2026-12-24 23:59 UTC. Full results: [`results/step2b/`](../results/step2b/results.md).

| Test | 120B (371 of 400 cases) | 20B (370 of 400 cases) |
|---|---|---|
| H1b, committee, all scored cases (primary) | +0.053 [+0.010, +0.101] — data model better | +0.091 [+0.045, +0.140] — data model better |
| H2b, committee vs base rate (Brier) | no difference shown | no difference shown |
| H1b on the new cases only (no bar) | +0.040 [−0.029, +0.113] | +0.100 [+0.008, +0.201] |

## Sealed

| Sealed (UTC) | Test | Resolves |
|---|---|---|
| 2026-11-27 | Ledger round 1: 2026Q4 deep markdowns, all models, 1,082 borrowers | 2026Q4 filings (early 2027) |
| 2026-11-29 | F1, F2: manager position and slowness on new episodes | 2026Q4 filings onward |
| 2026-12-07 | Round 1c: mark-change forecasts, tests C1–C3 (encrypted) | 2026Q4 filings |
| 2026-12-11 | Round 1c-full: same, 24,326 holdings at 146 BDCs (encrypted) | 2026Q4 filings |
| 2026-12-25 | Round 2: 2026Q4 deep markdowns, headline model, 15,689 borrower names, tests T1–T3 (encrypted) | 2026Q4 filings |
| 2026-12-25 | Round 3, the main test: same under the corrected label, 15,213 borrower names (encrypted) | 2026Q4 filings |
| registered 2026-12-26 | Round 3 again without equity stakes ([rule](../ledger/prereg_round3_instruments.md)) | 2026Q4 filings |

Run `python verify.py` to check every hash and timestamp behind this table.
