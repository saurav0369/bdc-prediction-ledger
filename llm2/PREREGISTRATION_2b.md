# Step 2b pre-registration: LLM committees on all 400 holdout cases (written 2026-12-07, before any of the new cases is run)

## Why this exists
Step 2 (`llm2/PREREGISTRATION.md`, results in `results/step2/results.md`) ran committees on a 120-case subset (60 events, 60 non-events). The 120B committee gap to boosting was +0.055 [-0.004, +0.120]: *no difference shown*. That subset was too small to settle the question, and the committee is the setup the paper's title is about.

**Disclosure:** this extension was decided after seeing that result. The step 2 results stay as reported and are not replaced. The paper reports both.

## What runs
- Setup `committee_br` (three members, two rounds, a chair, with the base-rate line) on the 280 holdout cases not yet run (36 events, 244 non-events), for both `openai/gpt-oss-120b` and `openai/gpt-oss-20b`.
- Everything else is frozen and unchanged from step 2: `llm2/cases.jsonl`, `llm2/labels.csv`, prompts `llm2/prompts_v2.py` (SHA-256 `f2c08cbe0c9d15fbc7905a08b7bae56eec091bf08c318d54c42bbad1a7dbf057`), temperature 0, seed 0, reasoning effort low, at most 1,024 output tokens, Groq free tier.
- The only code change: `llm2/run_llm.py` no longer limits `committee_br` to the subset.
- Scoring: `llm2/score_2b.py`, committed with this file, before any new case is run. Score used: p1 (next-quarter probability), as in step 2.

## Tests
- **H1b, primary:** boosting AUC minus committee AUC on all 400 cases (the 120 already scored plus the 280 new ones), 95% borrower-clustered bootstrap, 2,000 draws, seed 0. *Data model better* if the interval is above 0; *LLM better* if below 0; *no difference shown* otherwise. One verdict per model.
- **H2b:** weighted Brier of the committee minus that of the training base rate on all 400 cases (non-events weighted 36.50, events 1). *Worse than the base rate* if the interval is above 0; *better* if below 0.
- **Fresh-only check, reported, no bar:** H1b and H2b on the 280 new cases alone, the cases no one has seen committee answers for.
- **Descriptive:** committee minus single analyst (with and without the base-rate line) on all 400 cases, AUC with intervals; committee AUC on loans still marked ≥ 0.90 and on the rest.

Failed or unparseable answers count as missing and are reported.

**Cut-off:** scored on what is complete at **2026-12-24 23:59 UTC**. A model with fewer than 360 of 400 committee answers is reported as incomplete, with no verdict. Every result is reported, whatever it shows.

## What would change the paper
- *Data model better* for both models: the title's committee claim stands, with this extension and the step 2 subset result both reported.
- *No difference shown* or *LLM better* for either model: the abstract says committees closed the gap on this test, and the title is changed to name single analysts only.
