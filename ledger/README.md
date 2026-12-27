# ledger: the sealed forecasts

Forecasts for 2026Q4, committed before the filings exist. Nothing here changes until they are scored.

| | |
|:--|:--|
| `prereg_*.md` | The rules of each round |
| `round1c/`, `round1c_full/`, `round2/`, `round3/` | The encrypted forecasts, their hashes and the scoring code |
| `timestamps/` | Bitcoin timestamp proofs for the forecasts and for every version of the rules |
| `frozen/` | Lender tables fixed in advance for the lender tests |

[The rounds in one table](../docs/LEDGER.md). To check them, run `python verify.py` from the top folder.
