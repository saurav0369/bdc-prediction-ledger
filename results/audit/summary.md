# Event audit: 2026 holdout deep-markdown events

Produced by `audit/event_audit.py`. Rules are in the script docstring and were fixed before any event was classified. This audit changes no pipeline, sealed ledger or pre-registered result; the rescoring section is exploratory.

Events rebuilt: 96 (llm2/labels.csv: 96, overlap 96).

## Categories

| Category | Events | Share |
|---|---|---|
| genuine | 62 | 65% |
| composition | 12 | 12% |
| partial | 9 | 9% |
| genuine_lender | 9 | 9% |
| weighting | 4 | 4% |

**Real markdowns of the same holdings (genuine + genuine_lender): 71 of 96 (74%).** Of these, 65 are operating companies; the rest are CLO or structured-finance tranches.

## Name quality of the event borrower keys

| Name quality | composition | genuine | genuine_lender | partial | weighting | all |
|---|---|---|---|---|---|---|
| clean | 5 | 26 | 2 | 6 | 4 | 43 |
| garbled | 7 | 32 | 5 | 3 | 0 | 47 |
| non_company | 0 | 4 | 2 | 0 | 0 | 6 |
| all | 12 | 62 | 9 | 9 | 4 | 96 |

## Name quality across the whole holdout

| Name quality | Rows | Share | Event rate |
|---|---|---|---|
| clean | 5,738 | 51.3% | 0.75% |
| garbled | 5,242 | 46.8% | 0.90% |
| non_company | 213 | 1.9% | 2.82% |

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
