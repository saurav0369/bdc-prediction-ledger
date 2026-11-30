# Step 2 pre-registration: LLMs on the 2026 holdout (written 2026-11-30, before any case is built or any model is called on it)

## Question
On the same 2026 loans, label and split on which gradient boosting scored AUC 0.905, do LLM analysts and LLM credit committees rank and calibrate as well as the data model, and does a larger model close the gap?

## Frozen inputs
- **Data and label:** Debt A, deep-markdown label (average mark ≥ 0.70 at t; below 0.70 next quarter after a drop of ≥ 0.10). Train to 2025Q3, test 2026Q1–Q2. These are identical to notebooks 03 and 05.
- **Sample:** all holdout events (96 expected) plus 304 non-events drawn with seed 0, for about 400 cases. Non-events carry weight (all holdout non-events) / 304 in Brier scores and averages. AUC is unweighted, which is unbiased because non-events are a random sample.
- **Committee subset:** 60 events and 60 non-events from the sample, drawn with seed 1.
- **Cases:** built by `llm2/build_cases.py` with the case format of the pilot (`src/committee.py`). That means the borrower name, industry, instrument, coupon, maturity and each lender's marks for the last six quarters. Labels are kept in a separate file that the models never see.
- **Prompts:** `llm2/prompts_v2.py` (SHA-256 `f2c08cbe0c9d15fbc7905a08b7bae56eec091bf08c318d54c42bbad1a7dbf057`). This is identical to the pilot's v1 except that the target sentence names the deep-markdown event.
- **Base-rate line:** its template is in the prompts file. The rate is computed from training data only and recorded in `llm2/cases_meta.json`.
- **Models:** `openai/gpt-oss-120b` and `openai/gpt-oss-20b` on Groq, the free plan's available open models. Their training data predates 2026, so they cannot know these outcomes. Calls use temperature 0, seed 0, reasoning effort "low" and at most 1,024 output tokens.

## Setups, in a fixed priority order
1. `single_br`: single analyst with the base-rate line, on all cases.
2. `single`: single analyst without it, on all cases.
3. `committee_br`: three members, two rounds and a chair, with the base-rate line, on the committee subset.

Runs proceed in this order for each model and resume after rate limits.

**Cut-off:** results are scored on whatever is complete at **2026-12-20 23:59 UTC**. A setup with less than 90% of its cases answered is reported as incomplete, with no scores. Every setup is reported, whatever it shows.

## Primary tests (each model and each completed setup)
- **H1, ranking:** boosting AUC minus LLM AUC on the same cases, with a 95% borrower-clustered bootstrap interval (2,000 draws). *Data model better* if the interval is above 0; *LLM better* if below 0; *no difference shown* otherwise.
- **H2, calibration:** weighted Brier score of the LLM minus that of the training base rate on the same cases, with a bootstrap interval. *Worse than the base rate* if the interval is above 0.

Failed or unparseable answers count as missing. The failure rate is reported, and H1 and H2 use only the answered cases, for both models being compared.

## Secondary tests
- **H3, scale:** AUC of the 120B model minus AUC of the 20B model on `single_br` and on `single`, with intervals. No bar. Also reported: the change in the boosting-minus-LLM gap between sizes.
- **H4, LLM as an input:** with 5-fold cross-fitting on the sample (seed 0, stratified by label), compare a logistic model on the logits of [boosting] against one on [boosting, LLM]. These are `single` answers, the 120B model, or the 20B if the 120B is incomplete. *LLM adds information* if the out-of-fold AUC gain is ≥ 0.01 with a bootstrap interval above 0.
- **H5, regimes, descriptive:** AUC of boosting, current mark and each LLM setup on cases still marked ≥ 0.90 and on the rest. No bar, given about 28 events in the healthy group.
- **Committee vs single:** AUC and Brier of `committee_br` minus `single_br` on the committee subset, with intervals. No bar.

## What would change the paper
- If H1 shows *data model better* for both models in their completed primary setups, the title claim stands, now on a matched test with two model sizes.
- If either model is *LLM better* or *no difference shown*, the abstract says so and the title changes.
- H4 decides whether the paper says LLMs add information as an input.
