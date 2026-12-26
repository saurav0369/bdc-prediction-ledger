# Ledger round 3, added check: the same tests without equity stakes (written 2026-12-26)

## Why
The debt filter works by wording and lets a few equity stakes through, mostly positions described only as an "LP interest". In the 400 LLM cases there are 7, and 5 of them fell ([`results/fair_control/`](../results/fair_control/no_training_rule.md)). They stay in the sealed files, which cannot change. This check asks whether the round 3 result depends on them.

No 2026Q4 outcome existed when this was written. The sealed forecasts, their label and their tests are unchanged, and round 3 on all sealed names stays the main test ([`prereg_round3.md`](prereg_round3.md)).

## Rule
Every 2026Q3 holding row behind a sealed name is classed by its investment description in the SEC data:

- **debt** if it contains one of: loan, lien, note, debt, revolv-, term, secured, bond, unitranche, delayed draw, debenture;
- **equity** if it has none of those words and contains: LP, LLC, limited partner, limited partnership, member or membership followed by "interest", or co-invest;
- **unclear** otherwise.

The exact patterns are in [`round3/score_by_instrument.py`](round3/score_by_instrument.py).

Two smaller sets of sealed names are then scored:

- **A. Equity removed:** names with no equity row.
- **B. Clearly debt:** names whose rows are all classed as debt.

## Tests
T1, T2 and T3 of round 3, with the same bars, the same power rule and the same company-level intervals, on set A and on set B.

- If T2 passes on all sealed names but fails on set A, the paper and the README say that the lead over the current mark depended on equity stakes.
- If it fails only on set B, they say that the lead is not shown for clearly worded debt.
- An underpowered test gets no verdict.

Both sets are reported whatever they show, next to the main result, in the same release.
