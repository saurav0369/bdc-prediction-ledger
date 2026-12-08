# Step 2b amendment (2026-12-08, before step 2b is complete or scored)

`results/step2/ERRATUM.md` found that Brier scores on a subsample must reweight it to represent the holdout. In `llm2/score_2b.py`, the "280 new only" check used the full-sample weights (events 1, non-events 36.50); for 36 events and 244 non-events that gives events a 0.40% share instead of 0.86%.

Change: `llm2/score_2b.py` now weights every sample so that events represent all 96 holdout events and non-events all 11,097 holdout non-events. For the primary sample (all 400 cases) this is identical to the original weights, so H1b and H2b are unchanged; only the no-bar fresh-only Brier row changes. Committed before any step 2b result was computed. At the time of this change, 163 (120B) and 164 (20B) of 400 committee answers existed, and none of the 280 new cases had been scored or inspected.
