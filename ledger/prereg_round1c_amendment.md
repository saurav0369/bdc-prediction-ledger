# Ledger round 1c amendment: a second seal once the 2026Q3 data is complete (written 2026-12-07, after the first seal)

## What happened
The first round 1c run (manifest `ledger/round1c/manifest.json`, sealed 2026-12-07 10:43 UTC) found that the SEC BDC Data Sets currently hold 2026Q3 filings for only 4 BDCs (about 175 filed for each earlier quarter). The as-of quarter rule in `ledger/prereg_round1c.md` therefore sealed only 911 holdings at 3 BDCs. That seal stands and will be scored. Test C3 needs at least 20 holdings at each of many BDCs, so for this seal C3 will be reported as not computable.

The backtest from that run has been seen (`ledger/round1c/backtest.md`). Nothing about the model, its features, the tests or the bars changes.

## The second seal (round 1c-full)
- **Trigger, checked daily by `.github/workflows/round1c_full.yml`:** the SEC panel's latest quarter is still 2026Q3, and at least 150 BDCs have filed for 2026Q3. If the latest quarter is already 2026Q4, no second seal is made.
- **What runs:** `ledger/round1c/forecast.py`, unchanged (SHA-256 `78b8b0406dcb44b8a783b1e16da348db5dde20c90fe64370a78917acc33a4a47`). The workflow copies its outputs into `ledger/round1c_full/` and leaves the first seal's files untouched.
- **Scoring:** tests C1–C3 and their bars exactly as in `ledger/prereg_round1c.md`, on the second seal's holdings. Both seals are reported.
