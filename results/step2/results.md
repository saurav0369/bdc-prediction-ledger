# Step 2 results: LLMs on the 2026 holdout (scored by llm2/score.py, following llm2/PREREGISTRATION.md)

Cases: 400 (96 events, 304 non-events; non-events weighted 36.50 in Brier). Score used: p1 (next-quarter probability). Bootstrap: 2000 borrower-clustered draws, 95% percentile intervals.

## Completeness

| Model | Setup | Answered / expected | Failure rate |
|---|---|---|---|
| 120B | single_br | 400 / 400 | 0.0% |
| 120B | single | 400 / 400 | 0.0% |
| 120B | committee_br | 120 / 120 | 0.0% |
| 20B | single_br | 400 / 400 | 0.0% |
| 20B | single | 399 / 400 | 0.2% |
| 20B | committee_br | 119 / 120 | 0.8% |

## H1 (ranking) and H2 (calibration)

H1 = AUC(boosting) minus AUC(LLM) on the same answered cases (positive favours the data model). H2 = weighted Brier(LLM) minus weighted Brier(base rate) (positive = LLM worse than base rate).

| Model | Setup | n | AUC LLM | AUC boosting | H1 diff [95% CI] | H1 verdict | Brier LLM | Brier base rate | H2 diff [95% CI] | H2 verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 120B | single_br | 400 | 0.699 | 0.913 | +0.213 [+0.144, +0.284] | Data model better | 0.0089 | 0.0085 | +0.0004 [-0.0010, +0.0030] | No difference shown |
| 120B | single | 400 | 0.813 | 0.913 | +0.099 [+0.065, +0.137] | Data model better | 0.0141 | 0.0085 | +0.0056 [+0.0015, +0.0105] | Worse than base rate |
| 120B | committee_br | 120 | 0.846 | 0.901 | +0.055 [-0.004, +0.120] | No difference shown | 0.0207 | 0.0263 | -0.0055 [-0.0102, -0.0018] | Better than base rate |
| 20B | single_br | 400 | 0.638 | 0.913 | +0.275 [+0.203, +0.350] | Data model better | 0.0089 | 0.0085 | +0.0004 [-0.0006, +0.0017] | No difference shown |
| 20B | single | 399 | 0.806 | 0.912 | +0.106 [+0.063, +0.149] | Data model better | 0.0173 | 0.0084 | +0.0089 [+0.0034, +0.0155] | Worse than base rate |
| 20B | committee_br | 119 | 0.823 | 0.900 | +0.077 [+0.022, +0.133] | Data model better | 0.0228 | 0.0258 | -0.0030 [-0.0062, -0.0001] | Better than base rate |

## Reference rankers on all 400 cases

AUC boosting 0.913; AUC current mark (lower mark = riskier) 0.849; AUC base-rate model 0.522 (constant, so 0.5).

Secondary: AUC using p4 (four-quarter probability) instead of p1, for reference only.

| Model | Setup | AUC p1 | AUC p4 |
|---|---|---|---|
| 120B | single_br | 0.699 | 0.680 |
| 120B | single | 0.813 | 0.822 |
| 20B | single_br | 0.638 | 0.645 |
| 20B | single | 0.806 | 0.816 |

## H3 (scale): AUC(120B) minus AUC(20B) on cases answered by both

| Setup | n | AUC 120B | AUC 20B | diff [95% CI] | Boosting-minus-LLM gap 20B -> 120B |
|---|---|---|---|---|---|
| single_br | 400 | 0.699 | 0.638 | +0.061 [-0.025, +0.157] | 0.275 -> 0.213 |
| single | 399 | 0.816 | 0.806 | +0.009 [-0.035, +0.055] | 0.106 -> 0.096 |

## H4 (LLM as an input): 5-fold cross-fitted logistic, seed 0, stratified

- **120B (single, no base-rate line):** out-of-fold AUC boosting only 0.909; boosting + LLM 0.915; gain +0.006 [-0.001, +0.013]. Verdict: LLM does not add information by the bar.
- **20B (single, no base-rate line):** out-of-fold AUC boosting only 0.906; boosting + LLM 0.906; gain -0.000 [-0.004, +0.004]. Verdict: LLM does not add information by the bar.

(The pre-registration names the 120B model for H4; the 20B row is extra, for reference.)

## H5 (regimes, descriptive): AUC on healthy (current mark >= 0.90, 28 events) vs the rest

| Ranker | Healthy AUC | Rest AUC |
|---|---|---|
| Boosting | 0.779 | 0.709 |
| Current mark | 0.560 | 0.635 |
| 120B single_br | 0.454 | 0.574 |
| 120B single | 0.484 | 0.595 |
| 20B single_br | 0.592 | 0.458 |
| 20B single | 0.564 | 0.590 |

## Committee vs single analyst (both with base-rate line), committee subset (60 events, 60 non-events)

| Model | n | AUC committee | AUC single | AUC diff [95% CI] | Brier diff (committee - single) [95% CI] |
|---|---|---|---|---|---|
| 120B | 120 | 0.846 | 0.709 | +0.137 [+0.046, +0.234] | -0.0035 [-0.0070, -0.0003] |
| 20B | 119 | 0.823 | 0.647 | +0.176 [+0.062, +0.291] | -0.0028 [-0.0059, -0.0001] |

