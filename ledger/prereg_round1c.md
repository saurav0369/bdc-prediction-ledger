# Ledger round 1c pre-registration: forecasting the size of mark changes (written 2026-12-07, before any forecast or backtest is computed)

## Why this exists
The shadow NAV tests (`shadow/PREREGISTRATION.md`, results in `shadow/results.md`) failed. The deep-markdown model finds rare collapses, but most markdown dollars come from many small markdowns. Round 1c tests a model built for that target: the full next-quarter change in each holding's mark. Its forecasts are sealed before the 2026Q4 filings exist, so nothing can be tuned on the outcome.

## Data and unit (frozen)
- SEC BDC Data Sets, built by `src/bdc_audit.py`, Debt A filter identical to `llm2/build_cases.py` and `shadow/shadow_nav.py`.
- Unit: a **holding** = one BDC × one borrower × one quarter, tranches summed, cost > 0. Mark m = fair value / cost, clipped to [0, 1.5]. All mark levels are included, distressed ones too.
- **As-of quarter:** the latest quarter in the data at run time (expected 2026Q3). The manifest records how many BDCs filed for each quarter.
- **Target:** Δm = m(t+1) − m(t) for holdings present at t+1 with cost > 0. Dollar change = cost(t) × Δm. Holdings that are repaid or sold are not scored (a stated limitation).

## Model M (fixed here, no tuning on any data)
`HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=16, min_samples_leaf=50, random_state=0)`, squared-error loss, weighted by cost.
Features at t: m; Δm over the last quarter and the one before (missing if not held); the borrower's mean, minimum and maximum mark across all lenders and their count; the borrower's mean mark change across lenders; the BDC's cost-weighted mean mark change across its portfolio; the BDC's cost share marked below 0.90; the cost-weighted coupon; log cost.
Training: every pair (t, t+1) with t+1 at or before the as-of quarter.

## Forecasts and sealing
- For every holding at the as-of quarter: predicted Δm and predicted dollar change.
- The run happens on GitHub Actions (`.github/workflows/round1c.yml`, `ledger/round1c/forecast.py`). The forecast file is encrypted with `ledger/round1c/public_key.pem` before anything is committed. Only the encrypted file, the SHA-256 of the plaintext and a manifest are public. The private key is held by the author and is published with the plaintext at scoring time, so anyone can check the hash.
- The run also stamps the plaintext's hash with OpenTimestamps where the calendars respond.

## Tests (scored on the first SEC release covering 2026Q4 for at least 80% of the BDCs in the forecast, and no later than 2027-04-30)
All intervals: 95%, borrower-clustered bootstrap, 2,000 draws, seed 0.
- **C1, loan level:** cost-weighted mean squared error of M minus that of zero change (B0). **PASS** if M's error is lower with the interval excluding 0. Also reported, no bar: against B1, the holding's own last change.
- **C2, dollar capture:** share of realised markdown dollars (cost × max(0, −Δm)) found in the top 5% of holdings ranked by M's predicted dollar loss. Compared with three simple rankings: current mark (lowest first), dollars already below par (cost × max(0, 1 − m)), and size (cost). **PASS** only if M beats all three, each with the interval of the difference above 0.
- **C3, fund level:** Spearman correlation across BDCs with ≥ 20 scored holdings between predicted and realised portfolio change (sum of dollar changes / sum of fair value at t). **PASS** if ρ ≥ 0.30 with the interval excluding 0. The difference from the naive measure (cost share marked below 0.90) is reported with an interval; "beats the naive measure" is claimed only if that interval is above 0.

## Backtest in the same run (descriptive, no bar)
The same code is trained on pairs with t+1 ≤ 2025Q4 and tested on t = 2026Q1 and 2026Q2, using C1–C3. Its results are published at once. Nothing in this file or the code is changed after seeing them, and the sealed forecasts are scored whatever the backtest shows.

## Reporting
Every result is reported, whatever it shows, in the paper and in this repository.
