# Erratum to `results/step2/results.md` (2026-12-08)

Found by an in-project re-analysis on 2026-12-08 (not an outside review). `results/step2/results.md` and `llm2/score.py` are left unchanged as the record of what was first reported; the corrected numbers are below and were computed by `results/step2/erratum_check.py`.

## 1. Brier scores on the 120-case committee subset used the wrong weights (must-fix)
`llm2/score.py` weighted the committee subset with the full-sample weights (events 1, non-events 36.50). The subset has 60 events and 60 non-events, so those weights give events a 2.7% share instead of the holdout's 0.86%, and handicap the base rate. Weights that make the subset represent the holdout are events 96/60 = 1.6 and non-events 11,097/60 ≈ 184.9. The pre-registration did not specify subset weights; this was an implementation error.

| Quantity | As first reported | Corrected |
|---|---|---|
| H2, 120B committee minus base rate | −0.0055 [−0.0102, −0.0018], "better than base rate" | **+0.0002 [−0.0021, +0.0027], no difference shown** |
| H2, 20B committee minus base rate | −0.0030 [−0.0062, −0.0001], "better than base rate" | **+0.0008 [−0.0012, +0.0034], no difference shown** |
| Brier, committee minus single analyst with base-rate line, 120B | −0.0035 [−0.0070, −0.0003] | +0.0004 [−0.0020, +0.0030] |
| Brier, same, 20B | −0.0028 [−0.0059, −0.0001] | −0.0008 [−0.0033, +0.0014] |

With correct weights, committees predict a mean of 3.7% (120B) and 3.3% (20B) against a realised rate of 0.86%. **The claim that committees are better calibrated than the base rate is withdrawn.** All AUC results are unaffected, since AUC does not depend on weights. The full-sample (400-case) Brier results for the single-analyst setups used correct weights and stand.

## 2. Committee versus single analyst: the comparison was with the anchored analyst (should-fix, interpretation)
The reported committee gain (+0.137 and +0.176 AUC) is against the single analyst *with* the base-rate line, whose answers collapse onto the stated rate. On the same 120 cases, against the single analyst *without* the line: committee chair minus single, +0.029 [−0.037, +0.098] (120B) and +0.025 [−0.032, +0.081] (20B), no difference shown. The paper must not say committees beat single analysts in general.

## 3. Wording (nit)
The reference line called the base-rate model "constant, so 0.5". It is an industry-level training base rate; its AUC on the 400 cases is 0.522.
