# DRAFT: cleaning rules for a corrected label (not yet a pre-registration)

This is a draft for the author to review. It is deliberately not named `PREREGISTRATION*.md`, so the timestamp workflow does not stamp it. Once agreed, rename it (for example to `clean/PREREGISTRATION.md`) and commit it before any code that applies these rules is run.

**Disclosure that belongs in the final version.** The author has seen the event audit (`audit/NOTES.md`), including an exploratory rescoring on the 2026 holdout: boosting AUC 0.950 on audited events. Any re-analysis of that holdout is therefore not a blind test. The blind test is the forward round in section 4.

## 1. Rows

- Keep the Debt A filter used in `llm2/build_cases.py` unchanged.
- Drop rows with fair value < 0 or cost < $25,000. These are unfunded or near-unfunded commitments; the audit found one (Datalink) that alone created an event.
- Drop non-company keys: CLO, collateralized loan, structured note, structured finance, money market, cash, totals (the `NONCOMPANY` regex in `audit/event_audit.py`).
- Do not clip ratios to [0, 1.5]. After the drops above, cap each row's ratio at 1.5 only for display.

## 2. Borrower key

- Use the issuer name where tagged. Otherwise strip, in this order:
  1. leading portfolio headings (`investments`, `non-controlled/non-affiliated`, `debt investments`, `portfolio`, `affiliate portfolio companies`);
  2. country and industry headings that come before the company name;
  3. instrument text after it (`first lien`, `senior secured`, `term loan`, `revolving`, `investment type`, `interest rate …`, `maturity …`);
  4. XBRL `member` suffixes;
  5. then the existing legal-suffix rule.
- Report how many old keys merge into each new key, and list a random 50 merges for a hand check. *(Open question for the author: whether a fuzzy merge step should be allowed, and with what threshold.)*

## 3. Label (deep markdown, corrected)

- A borrower's mark in quarter t is the cost-weighted mean of fair value / cost over its rows, not the unweighted mean.
- **Same-lender rule:** the event at t+1 is computed only over lenders present in both t and t+1. An event happens when that cost-weighted mark is ≥ 0.70 at t, < 0.70 at t+1, and lower by ≥ 0.10. Rows with no lender present in both quarters are unscored and counted.
- The features are unchanged (`NUM_FEATURES` in `src/baselines.py`), so the change in results reflects the label and the cleaning only. The PIK rate is tested separately as an extra feature, with its own bar.

## 4. Tests

- **Re-analysis of the seen 2026 holdout (not blind):** the same bars as before. Boosting AUC ≥ 0.75 and Brier ≤ the base rate; boosting beats current mark by ≥ 0.02 with the interval above 0. The existing LLM answers are rescored on cases whose borrower key and label are unchanged.
- **Rolling origin (more power):** for each test quarter from 2024Q1 to 2026Q2, train on all labelled rows before it and score that quarter. Report pooled AUC, precision among the top 1% and the top 5%, and the boosting-minus-current-mark gap, with intervals clustered by borrower.
- **Forward blind round (round 2):** seal the cleaned pipeline's 2026Q4 forecasts once 2026Q3 is complete for 150+ BDCs, with the same sealing and timestamping as round 1. Round 1 is scored under its own sealed rules, unchanged.

## 5. What would change the paper

- If the cleaned holdout passes but the forward round fails, the paper says so, and the holdout result is treated as optimistic.
- If the boosting-minus-current-mark gap loses its interval above 0 under the cleaned label, the claim that boosting adds information beyond the mark is withdrawn.
