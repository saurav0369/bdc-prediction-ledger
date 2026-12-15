# Round 1c scoring procedure (written 2026-12-15, before any 2026Q4 data exists)

This fixes how both round 1c seals (`ledger/round1c/` and `ledger/round1c_full/`) will be scored. Tests, bars and model are unchanged from `ledger/prereg_round1c.md`.

- **Script:** `ledger/round1c/score.py`, committed with this file. It refuses a forecast file whose SHA-256 differs from the sealed one, builds the panel with the same code and filters as `forecast.py`, and scores holdings still held in 2026Q4.
- **When:** on the first SEC release with 2026Q4 data for at least 80% of the BDCs in a seal, and no later than 2027-04-30. Coverage is printed with the result.
- **C3 interval (correction).** `forecast.py` bootstraps C3 by resampling BDCs, while the pre-registration says all intervals resample borrowers. An in-project review (2026-12-08) flagged this. Both intervals are reported, and C3 passes only if ρ ≥ 0.30 and the lower bound of *both* intervals is above 0. This can only make the test stricter.
- **First seal:** it covers 3 BDCs, so C3 is reported as not computable; C1 and C2 are scored as written.
- The private key is published with both decrypted files when the results are posted, so anyone can run `python verify.py --round1c-key ...` and the script.
