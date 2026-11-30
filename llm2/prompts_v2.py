"""
FROZEN PROMPTS v2 for step 2 (LLMs on the 2026 holdout). Identical to v1 except TARGET_TEXT,
which now names the deep-markdown label used for the data models.

These texts are fixed before any result is seen. Their SHA-256 hash is recorded in
the plan's decision log. Any change after that is a new version with a new hash and
a decision-log entry explaining why; results from different versions are never mixed.

Contestants that use these prompts
  - single_llm:  one call, one probability.
  - committee:   roleplay credit committee (three members debate for two rounds,
                 then a chair gives the committee's probability).

Both see exactly the same case text as each other. The world model and the
regression baselines see the same underlying fields in numeric form.
"""

PROMPT_VERSION = "v2"

TARGET_TEXT = (
    "a deep markdown: the average fair value reported by the lenders falls below 70% of cost, "
    "a drop of at least 10 percentage points from the latest quarter"
)

BASE_RATE_TEMPLATE = (
    "Context: in this dataset, about {pct} of loans like this one have such an event in any "
    "given quarter (roughly 1 in {one_in})."
)

CASE_TEMPLATE = """Loan case as of quarter end {asof}
Borrower: {borrower}
Industry: {industry}
Instrument: {instrument}
Interest: {rate_text}
Maturity: {maturity}
Lenders reporting this borrower (business development companies): {n_lenders}

Marks reported by each lender (fair value as % of cost), oldest to newest:
{marks_table}

Only information available on {asof} is shown. Do not use knowledge of events after {asof}."""

OUTPUT_SPEC = """Answer with JSON only, no other text:
{{"p_next_quarter": <probability 0-1 of {target} in the next quarter>,
  "p_next_four_quarters": <probability 0-1 of the same within the next four quarters>,
  "reason": "<one sentence>"}}"""

SINGLE_SYSTEM = (
    "You are a senior private credit analyst. You estimate default risk for loans held "
    "by business development companies. Give calibrated probabilities: across many "
    "loans, events you call 10% likely should happen about 10% of the time."
)

COMMITTEE_MEMBERS = {
    "sponsor_advocate": (
        "You are the deal team member who originated this loan. You know the sponsor and "
        "the business plan, and you argue the case for the borrower's resilience, while "
        "staying honest about real weaknesses."
    ),
    "credit_skeptic": (
        "You are the credit risk officer. Your job is to find what could go wrong: "
        "leverage, sector headwinds, deteriorating marks, and disagreement between lenders."
    ),
    "workout_specialist": (
        "You are the restructuring and workout specialist. You have seen many loans fail "
        "and you judge how close this one is to non-accrual, amendment, or a loss."
    ),
}

MEMBER_ROUND_1 = """{case}

Give your view of this loan's risk in at most 120 words, then your own probability
estimates.
""" + OUTPUT_SPEC

MEMBER_ROUND_2 = """{case}

The other committee members said:
{others}

Respond to their arguments in at most 120 words, then give your updated probability
estimates.
""" + OUTPUT_SPEC

CHAIR_SYSTEM = (
    "You chair a private credit investment committee. You weigh the members' arguments "
    "and give the committee's calibrated probabilities. You do not simply average them."
)

CHAIR_PROMPT = """{case}

The committee's final statements:
{transcript}

Give the committee's decision.
""" + OUTPUT_SPEC

SINGLE_PROMPT = """{case}

""" + OUTPUT_SPEC
