# LLM analysts against the current mark (descriptive)

Made by `results/step2/versus_current_mark.py`. `current_mark` in `llm2/labels.csv` is the ranking score (a lower mark means more risk).

## AUC difference on all 400 cases

| Ranker | Minus current mark [95% CI] |
|---|---|
| 120B, no base rate | -0.036 [-0.077, +0.007] |
| 120B, base rate stated | -0.150 [-0.219, -0.081] |
| 20B, no base rate | -0.042 [-0.095, +0.010] |
| 20B, base rate stated | -0.212 [-0.293, -0.129] |
| Boosting | +0.063 [+0.022, +0.107] |

## AUC on loans still marked at 90% or more (316 cases, 28 events)

| Ranker | AUC [95% CI] |
|---|---|
| Boosting | 0.779 [0.688, 0.866] |
| Current mark | 0.560 [0.415, 0.693] |
| 120B, no base rate | 0.484 [0.378, 0.594] |
| 120B, base rate stated | 0.454 [0.320, 0.593] |
| 20B, no base rate | 0.564 [0.494, 0.643] |
| 20B, base rate stated | 0.592 [0.491, 0.690] |
