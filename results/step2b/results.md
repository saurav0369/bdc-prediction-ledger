# Step 2b results: committees on all 400 holdout cases (llm2/score_2b.py, following llm2/PREREGISTRATION_2b.md)

Score: p1. Bootstrap: 2000 borrower-clustered draws, seed 0. Non-events weighted 36.50 in Brier.

| Model | Sample | n (events) | AUC committee | AUC boosting | H1b gap [95% CI] | H1b verdict | Brier committee | Brier base rate | H2b diff [95% CI] | H2b verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 120B | all 400 (primary) | 371 (94) | 0.858 | 0.911 | +0.053 [+0.010, +0.101] | Data model better | 0.0089 | 0.0085 | +0.0004 [-0.0012, +0.0025] | No difference shown |
| 120B | 280 new only (no bar) | 251 (34) | 0.877 | 0.916 | +0.040 [-0.029, +0.113] | No difference shown | 0.0091 | 0.0085 | +0.0006 [-0.0016, +0.0034] | No difference shown |
| 20B | all 400 (primary) | 370 (94) | 0.821 | 0.911 | +0.091 [+0.045, +0.140] | Data model better | 0.0091 | 0.0085 | +0.0006 [-0.0007, +0.0020] | No difference shown |
| 20B | 280 new only (no bar) | 251 (35) | 0.818 | 0.917 | +0.100 [+0.008, +0.201] | Data model better | 0.0090 | 0.0085 | +0.0005 [-0.0011, +0.0022] | No difference shown |

## Descriptive: committee minus single analyst on all 400 cases (AUC)

| Model | vs single + base-rate line | vs single, no base-rate line | Committee AUC, healthy (mark >= 0.90) | Committee AUC, rest |
|---|---|---|---|---|
| 120B | +0.166 [+0.094, +0.239] | +0.046 [-0.000, +0.095] | 0.649 | 0.650 |
| 20B | +0.186 [+0.105, +0.265] | +0.021 [-0.027, +0.068] | 0.635 | 0.553 |
