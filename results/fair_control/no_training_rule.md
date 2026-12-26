# A control with no training

Made by `results/fair_control/no_training_rule.py`. Exploratory: the recipe was fixed before scoring, but after the LLM results were known.

## All 400 cases (400 cases, 96 falls)

| Ranker | AUC [95% CI] | Data model minus it | Simple rule minus it |
|---|---|---|---|
| Data model | 0.913 [0.875, 0.945] | | −0.069 [−0.109, −0.033] |
| Simple rule, no training | 0.844 [0.786, 0.897] | +0.069 [+0.033, +0.109] | |
| Current mark alone | 0.849 [0.791, 0.905] | +0.063 [+0.022, +0.107] | −0.005 [−0.032, +0.024] |
| 120B analyst | 0.813 [0.753, 0.869] | +0.099 [+0.065, +0.137] | +0.031 [−0.014, +0.074] |
| 20B analyst | 0.806 [0.752, 0.861] | +0.106 [+0.063, +0.149] | +0.037 [−0.019, +0.090] |
| 120B analyst, base rate stated | 0.699 [0.623, 0.773] | +0.213 [+0.144, +0.284] | +0.145 [+0.072, +0.215] |
| 20B analyst, base rate stated | 0.638 [0.571, 0.702] | +0.275 [+0.203, +0.350] | +0.206 [+0.121, +0.288] |
| 120B committee | 0.858 [0.801, 0.905] | +0.053 [+0.010, +0.101] | −0.013 [−0.062, +0.030] |
| 20B committee | 0.821 [0.765, 0.873] | +0.091 [+0.045, +0.140] | +0.023 [−0.031, +0.078] |

## Loans still marked at 90% or more (316 cases, 28 falls)

| Ranker | AUC [95% CI] | Data model minus it | Simple rule minus it |
|---|---|---|---|
| Data model | 0.779 [0.688, 0.866] | | −0.217 [−0.346, −0.109] |
| Simple rule, no training | 0.562 [0.418, 0.690] | +0.217 [+0.109, +0.346] | |
| Current mark alone | 0.560 [0.415, 0.693] | +0.219 [+0.083, +0.366] | +0.002 [−0.085, +0.099] |
| 120B analyst | 0.484 [0.378, 0.594] | +0.294 [+0.199, +0.385] | +0.077 [−0.071, +0.210] |
| 20B analyst | 0.564 [0.494, 0.643] | +0.206 [+0.102, +0.309] | −0.018 [−0.164, +0.126] |
| 120B analyst, base rate stated | 0.454 [0.320, 0.593] | +0.325 [+0.161, +0.489] | +0.107 [−0.070, +0.278] |
| 20B analyst, base rate stated | 0.592 [0.491, 0.690] | +0.187 [+0.026, +0.343] | −0.031 [−0.218, +0.144] |
| 120B committee | 0.649 [0.524, 0.758] | +0.131 [−0.012, +0.279] | −0.092 [−0.237, +0.041] |
| 20B committee | 0.635 [0.503, 0.752] | +0.144 [+0.013, +0.280] | −0.078 [−0.239, +0.080] |

## Loans marked below 90% (84 cases, 68 falls)

| Ranker | AUC [95% CI] | Data model minus it | Simple rule minus it |
|---|---|---|---|
| Data model | 0.709 [0.579, 0.832] | | +0.015 [−0.140, +0.157] |
| Simple rule, no training | 0.723 [0.561, 0.856] | −0.015 [−0.157, +0.140] | |
| Current mark alone | 0.635 [0.485, 0.781] | +0.074 [−0.052, +0.193] | +0.088 [−0.128, +0.286] |
| 120B analyst | 0.595 [0.439, 0.755] | +0.114 [−0.007, +0.239] | +0.129 [−0.066, +0.312] |
| 20B analyst | 0.590 [0.405, 0.768] | +0.119 [−0.015, +0.250] | +0.133 [−0.087, +0.331] |
| 120B analyst, base rate stated | 0.574 [0.425, 0.723] | +0.135 [−0.006, +0.266] | +0.150 [−0.052, +0.326] |
| 20B analyst, base rate stated | 0.458 [0.296, 0.632] | +0.251 [+0.054, +0.443] | +0.266 [+0.053, +0.456] |
| 120B committee | 0.650 [0.510, 0.782] | +0.007 [−0.114, +0.126] | +0.090 [−0.107, +0.279] |
| 20B committee | 0.553 [0.410, 0.702] | +0.107 [−0.035, +0.242] | +0.178 [−0.025, +0.365] |

## Every subset of the eight cues (255 rules)

| Cases | Lowest | Median | Highest |
|---|---|---|---|
| All 400 | 0.516 | 0.825 | 0.857 |
| Still marked at 90% or more | 0.452 | 0.554 | 0.619 |

## Stricter case sets

| Cases | n (falls) | Data model | Lead over the current mark | Lead over 120B, 20B analyst | Lead over 120B, 20B committee |
|---|---|---|---|---|---|
| Equity stakes removed | 393 (91) | 0.912 | +0.063 [+0.018, +0.113] | +0.094 [+0.057, +0.135], +0.101 [+0.060, +0.146] | +0.045 [+0.001, +0.090], +0.089 [+0.041, +0.140] |
| Clearly worded as debt | 289 (70) | 0.931 | +0.039 [+0.003, +0.082] | +0.088 [+0.049, +0.128], +0.102 [+0.054, +0.155] | +0.056 [+0.005, +0.115], +0.107 [+0.055, +0.163] |
| Both labels agree | 359 (63) | 0.957 | +0.070 [+0.028, +0.119] | +0.093 [+0.053, +0.134], +0.090 [+0.046, +0.144] | +0.067 [+0.024, +0.118], +0.088 [+0.040, +0.145] |

Healthy-looking loans with equity stakes and averaging errors removed (293 loans, 12 falls), AUC: data model 0.875, rule 0.633, current mark 0.547, 120B analyst 0.552, 20B analyst 0.685, 120B analyst, base rate stated 0.536, 20B analyst, base rate stated 0.581, 120B committee 0.691, 20B committee 0.715.

## One added line: the true base rate

AUC with the line minus without it: 120B −0.114 [−0.182, −0.046], 20B −0.163 [−0.244, −0.093]. Both setups were pre-registered; their difference was not a registered test.

## Bound for the full holdouts

If every LP interest that fell had been ranked perfectly, and 2% of the other loans too, removing them would move the AUC as follows.

| Holdout | Reported AUC | Falls | LP interests among them | Worst case |
|---|---|---|---|---|
| First | 0.905 | 96 | 5 | 0.898 |
| Second quarter | 0.902 | 93 | 0 | 0.900 |

## How often the plain analysts answer exactly 5% on loans still marked at 90% or more

120B 71%, 20B 91%.
