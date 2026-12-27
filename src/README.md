# src

The data pipeline and the models.

| File | What it does |
|:--|:--|
| `bdc_audit.py` | Builds the loan-by-quarter panel from the SEC's BDC data sets and checks it |
| `baselines.py` | The outcome label, the features and every contestant that is not an LLM |
| `bwm.py` | An early state-space model of borrower health; the results use the boosting model in `baselines.py` |
| `prompts.py`, `committee.py`, `llm_run.py` | The frozen prompts and runner of the first LLM pilot |
| `evaluate.py` | Scores, intervals and comparisons |

`bdc_audit.py` is part of what the sealed rounds commit to, so it does not change until they are scored.
