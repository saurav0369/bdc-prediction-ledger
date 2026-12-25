# Event audit: 2026 holdout deep-markdown events

Produced by `audit/event_audit.py`. Rules are in the script docstring and were fixed before any event was classified. This audit changes no pipeline, sealed ledger or pre-registered result; the rescoring section is exploratory.

Events rebuilt: 187 (llm2/labels.csv: 96, overlap 94).

## Categories

| Category | Events | Share |
|---|---|---|
| genuine | 129 | 69% |
| composition | 21 | 11% |
| partial | 17 | 9% |
| genuine_lender | 14 | 7% |
| weighting | 6 | 3% |

**Real markdowns of the same holdings (genuine + genuine_lender): 143 of 187 (76%).** Of these, 134 are operating companies; the rest are CLO or structured-finance tranches.

## Name quality of the event borrower keys

| Name quality | composition | genuine | genuine_lender | partial | weighting | all |
|---|---|---|---|---|---|---|
| clean | 13 | 60 | 5 | 9 | 6 | 93 |
| garbled | 8 | 62 | 7 | 8 | 0 | 85 |
| non_company | 0 | 7 | 2 | 0 | 0 | 9 |
| all | 21 | 129 | 14 | 17 | 6 | 187 |

## Name quality across the whole holdout

| Name quality | Rows | Share | Event rate |
|---|---|---|---|
| clean | 10,743 | 49.3% | 0.87% |
| garbled | 10,665 | 48.9% | 0.80% |
| non_company | 383 | 1.8% | 2.35% |

## Exploratory rescoring on the 400-case sample (no new model runs)

Events that pass the mark test (65) against all non-events (300); CLO, structured-finance and other non-company keys dropped from both.

| Ranker | AUC, original 400 | AUC, audited | AUC, audited, healthy (mark >= 0.90) |
|---|---|---|---|
| Boosting | 0.913 | 0.950 | 0.886 |
| Current mark | 0.849 | 0.868 | 0.574 |
| 120B single | see results/step2 | 0.844 | 0.537 |
| 120B single_br | see results/step2 | 0.704 | 0.499 |
| 20B single | see results/step2 | 0.850 | 0.632 |
| 20B single_br | see results/step2 | 0.635 | 0.544 |

| Boosting minus | AUC difference [95% borrower-clustered interval] |
|---|---|
| current_mark | +0.082 [+0.037, +0.137] |
| 120B_single | +0.106 [+0.065, +0.150] |
| 20B_single | +0.099 [+0.055, +0.148] |

Healthy events after the audit: 17. The healthy column has no intervals. All of this is a preview, not a pre-registered test.

Per-event table: `events_audit.csv`. Raw holding rows behind each event: `events_rows.csv`.
