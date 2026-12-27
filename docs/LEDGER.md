# The sealed forecasts

Each round commits to its forecasts before the outcomes exist. The rules are fixed, a fingerprint of the file (or, from round 1c on, the encrypted file itself) is published, and the commitment is timestamped in Bitcoin. `python verify.py` checks all of it.

## Rounds

All rounds use filings up to 2026Q3 and predict 2026Q4. All are still sealed.

| Round | Sealed (UTC) | Predicts | Forecasts |
|:--|:--|:--|--:|
| 1 | 2026-11-27 23:56 | Deep markdowns, every model | 1,082 |
| 1c | 2026-12-07 10:43 | Change in value of each holding, 3 lenders | 911 |
| 1c-full | 2026-12-11 22:26 | The same, 146 lenders | 24,326 |
| 2 | 2026-12-25 07:32 | Deep markdowns, headline model, debt only | 15,689 |
| **3, the main test** | 2026-12-25 08:14 | The same, under the corrected label | 15,213 |

Rounds 2 and 3 count borrower names, across 171 lenders. Each encrypted round is opened by publishing its key when it is scored, after the 2026Q4 filings.

## Commitments

| Round | Rules | Commitment |
|:--|:--|:--|
| 1 | [scoring rules](../ledger/ledger_round1_scoring_rules.md) | the two hashes below, with [proofs](../ledger/timestamps/) |
| 1c | [`prereg_round1c.md`](../ledger/prereg_round1c.md) | [`round1c/`](../ledger/round1c/) |
| 1c-full | [amendment](../ledger/prereg_round1c_amendment.md): sealed by itself once 150 lenders had filed | [`round1c_full/`](../ledger/round1c_full/) |
| 2 | [`prereg_round2.md`](../ledger/prereg_round2.md) | [`round2/`](../ledger/round2/) |
| 3 | [`prereg_round3.md`](../ledger/prereg_round3.md) | [`round3/`](../ledger/round3/), encrypted with the round 2 key |

```
round 1 forecasts  083f97a3d4f50da4d18ad9a0be958fac7d2177af039dadeb7e41aa06ed65c737
round 1 rules      d4b4242c0e709416f823e1e5b1e9393bc9328b36775643d56c3b318120d7e43d
```

## Notes

Round 3 exists because an audit found that about a quarter of the original deep-markdown events were produced by averaging, not by loans being marked down ([`audit/`](../audit/NOTES.md)). Rounds 1 and 2 keep their own rules and will be scored as sealed. Code and data are public, so others could rebuild the encrypted forecasts; the hash and the timestamp are the commitment.

An added check, registered on 2026-12-26, scores round 3 a second time without the few equity stakes that the debt filter let through: [`ledger/prereg_round3_instruments.md`](../ledger/prereg_round3_instruments.md). Round 3 on all sealed names stays the main test.

Forward lender tests R1, F1 and F2 are pre-registered in [`ledger/prereg_round1_addendum.md`](../ledger/prereg_round1_addendum.md) (SHA-256 `2f91f264…ff65`). Since 2026-12-08 every version of every pre-registration file gets an OpenTimestamps (Bitcoin) proof automatically: [`ledger/timestamps/prereg/`](../ledger/timestamps/prereg/).

