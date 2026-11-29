# Ledger round 1: scoring rules (fixed before any outcome is known)

Sealed predictions file: `ledger_round1.csv`, SHA-256 `083f97a3d4f50da4d18ad9a0be958fac7d2177af039dadeb7e41aa06ed65c737`, sealed 2026-11-27 23:56 UTC. It holds 1,082 rows as of 2026Q3 and predicts events in 2026Q4.

These rules were written on 2026-11-28, before any 2026Q4 filing was available. They are hashed and published alongside the predictions hash.

## Outcome data
- Source: the SEC BDC Data Sets release that first contains 2026Q4 (period ending 2026-12-31) schedules of investments, processed with the same code (`bdc_audit.py` md5 4332d41b…, `baselines.py` md5 43c4766c…).
- A row is scored only if the same borrower key appears in 2026Q4 with a fair value and cost. Rows with no 2026Q4 record are excluded, and their count is reported.

## Targets
- **Primary: `markdown`.** An event occurs when the borrower's average mark across lenders (fair value / cost, clipped to [0, 1.5]) is below 0.70 in 2026Q4 and is at least 0.10 lower than in 2026Q3. Only rows with a non-missing `markdown_*` prediction are scored (those were at or above 0.70 in 2026Q3).
- **Secondary: `nonaccrual`.** The `nonaccrual_drop` label as defined in the paper. This target is reported with a caveat, because footnote tagging coverage changed in 2026.

## Exclusions
Rows that are portfolio aggregates or structured-finance tranches rather than operating borrowers are excluded from scoring. A row is excluded if its borrower key:
- starts with `total`, `sub total`, `debt investments`, `equity investments`, `warrant investments`, `affiliate investments`, `control investments`, `investment fund`, or `non control non affiliate investments`; or
- contains `money market`, `cash and cash equivalents`, or `structured finance securities`.

There are 23 such rows in the sealed file. No other row is excluded for any reason.

## Metrics and bar
- Primary model: `boosting`. All five models are reported.
- Reported: AUC with a 95% bootstrap interval, the Brier score, the average prediction against the realised event rate, and the number of events.
- **Pass bar (primary target, primary model):** AUC ≥ 0.75 and Brier ≤ the `base_rate` Brier.
- **Power rule:** fewer than 30 scored events means the round is reported as underpowered, whatever the result.

## Known limitation, stated now
At sealing, the SEC data contained 2026Q3 schedules only for BDCs that had filed early. So round 1 covers 1,082 rows rather than the full market, and is expected to contain about 10–20 primary events and only about 3 secondary events. Round 1 tests the sealing process. A larger round follows once the remaining 2026Q3 filings are in the SEC data.
