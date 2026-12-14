# Scoreboard: every test with a bar set in advance

Each row is a test whose pass bar was written down before the run: in the notebook (early holdout runs) or as a pre-registration committed to this repository. Failures and corrections stay on the board. Intervals are 95%, from bootstraps that resample borrowers unless noted.

**So far:** 27 verdicts, failures included, one of them corrected by an erratum. Five more are sealed or running.

## Data model on the 2026 holdout

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| 2026-11-28 | Boosting, all holdings | AUC ≥ 0.75 and Brier ≤ base rate | 0.918 [0.899, 0.938] | Pass |
| 2026-11-28 | Boosting, debt only (primary) | same | 0.905 [0.872, 0.938] | Pass |
| 2026-11-28 | Boosting, debt with coupon or spread | same | 0.932 [0.892, 0.962] | Pass |
| 2026-11-28 | Boosting, equity only | same | 0.865 [0.821, 0.903] | Pass |
| 2026-11-29 | Boosting beats ranking by current mark | gain ≥ 0.02, interval above 0 | +0.062 [+0.025, +0.106] | Pass |
| 2026-11-29 | Boosting beats ranking by lowest lender's mark | interval above 0 | +0.060 [+0.023, +0.102] | Pass |

## Lender and manager marking

| Date (UTC) | Test | Bar | Result | Verdict |
|---|---|---|---|---|
| before 2026-11-29 | Lender position persists, first lien, all co-holders | Spearman ≥ 0.30, interval above 0 | 0.41 [0.07, 0.65] | Pass |
| 2026-11-29 | Same, excluding same-manager peers | same | 0.35 [−0.00, 0.64] | Fail |
| 2026-11-29 | Same, corrected manager map (run after seeing the previous row) | same | 0.35 [−0.00, 0.64] | Fail |
| 2026-11-29 | Manager position persists, first lien | same, with permutation and planted-bias controls | 0.52 [0.01, 0.86] | Pass (narrow) |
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

## Sealed or running

| Sealed (UTC) | Test | Resolves |
|---|---|---|
| 2026-11-27 | Ledger round 1: 2026Q4 deep markdowns, all models, 1,082 borrowers | 2026Q4 filings (early 2027) |
| 2026-11-29 | F1, F2: manager position and slowness on new episodes | 2026Q4 filings onward |
| 2026-12-07 | Round 1c: mark-change forecasts, tests C1–C3 (encrypted) | 2026Q4 filings |
| 2026-12-11 | Round 1c-full: same, 24,326 holdings at 146 BDCs (encrypted) | 2026Q4 filings |
| 2026-12-07 | Step 2b: committees on all 400 cases | running |

Run `python verify.py` to check every hash and timestamp behind this table.
