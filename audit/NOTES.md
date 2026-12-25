# Event audit: what was done and what it found (2026-12-10)

Exploratory. This audit changes no pipeline, sealed ledger or pre-registered result. The corrected label that follows from it is in `ledger/prereg_round3.md`.

## What was done

1. Rebuilt the panel from the SEC BDC Data Sets with `src/bdc_audit.py` on 2026-12-10: 204 BDCs, 1,065,763 holding rows, periods 2022-08-31 to 2026-09-30. These are the same counts as the README.
2. Rebuilt the Debt A deep-markdown holdout exactly as `llm2/build_cases.py` does: 11,193 rows and 96 events. All 96 events match `llm2/labels.csv`.
3. For each event, `audit/event_audit.py` compares the raw holding rows in quarters t and t+1. It asks whether the same holdings, held by the same lenders, fell enough to meet the label rule, or whether the label moved because rows or lenders came and went. Separately, it rates each borrower key as clean, garbled or non-company. The rules are in the script's docstring, including a revision made after the first output, which is disclosed there.
4. The existing LLM answers in `llm2/out/` were rescored on the audited events. No new model calls were made.

Results: [`results/audit/summary.md`](../results/audit/summary.md). Per-event table: `results/audit/events_audit.csv`. Raw rows behind every event: `results/audit/events_rows.csv`.

## Findings

- **71 of 96 events (74%) are real markdowns of the same holdings.** 65 of these are operating companies. The other 6 are CLO equity or structured notes.
- **25 events (26%) are fully or partly artifacts of how the label averages rows:**
  - **Composition (12):** a lender leaves, or rows appear or disappear. *Avison Young*: CION's seven par-marked loans drop out, leaving Monroe's junior loans at 27–51%.
  - **Unfunded commitments:** *Datalink* gets a revolver with $1k cost and −$76k fair value. Its ratio is clipped to 0 and drags the average below 70%.
  - **Weighting (4):** the label averages rows without weights. *Smartronix*: a $1.1M tranche at 41% next to a $292M loan at 98.5% counts as a deep markdown.
  - **Partial (9):** the same holdings fell, but by less than the rule needs. *Securonix*: newly reported revolvers at 34% pull the average down while the term loans moved 2–3 points.
- **Borrower names are often garbled.** On 46.8% of holdout rows, the key carries portfolio headings, industry or instrument text, or an XBRL "member" suffix. One company then appears under several keys: Kaseya appears three times among the events, and Avalign, Perforce and Midwest Vision twice each. This understates the number of lenders and lender disagreement, and it weakens the borrower-clustered bootstrap.
- **The headline survives the audit, and gets stronger** (exploratory, 400-case sample, 65 audited company events against 300 company non-events):
  - Boosting AUC is 0.950, against 0.913 before the audit.
  - Boosting minus current mark: +0.082 [+0.037, +0.137].
  - Boosting minus 120B single analyst: +0.106 [+0.065, +0.150]. Boosting minus 20B single analyst: +0.099 [+0.055, +0.148].
  - On healthy loans (mark ≥ 0.90, 17 events), boosting scores 0.886 and the LLMs 0.50–0.63. No intervals are given for this subset.

## Caveats

- The mark test is automatic. Seven events were checked by hand (Avison Young, Datalink, STG Distribution, the JMP CLO, Runzy, Smartronix and Securonix), and each matched its category. The rest were not checked by hand.
- Holdings are matched across quarters on the instrument text with numbers removed. When the text changes between quarters, a match is missed, which pushes real events toward "partial" or "composition" and makes the 74% conservative.
- Only events were audited. Non-events may also contain label errors: real markdowns hidden by the same averaging.
- The 2026 holdout has now been looked at again. Any re-analysis on it is not a fresh test; the next sealed forward round is.
