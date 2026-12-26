# The sealed forecasting ledger

Each round commits to its forecasts before the outcomes exist: a SHA-256 hash (or, from round 1c on, an encrypted file) is published, the scoring rules are fixed, and the commitment is stamped with OpenTimestamps so it is anchored in Bitcoin. Run `python verify.py` from the repository root to check all of it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../figures/timeline-dark.svg">
  <img src="../figures/timeline-light.svg" width="100%" alt="Round 1 sealed 27 November, round 1c 11 December, rounds 2 and 3 on 25 December 2026, all before the quarter ended; scored in public by 30 April 2027">
</picture>

## Rounds

| Round | Sealed (UTC) | As of | Predicts | Rows | Commitment | Status |
|---|---|---|---|---|---|---|
| 1 | 2026-11-27 23:56 | 2026Q3 | 2026Q4 deep markdowns, all models | 1,082 | predictions SHA-256 `083f97a3d4f50da4d18ad9a0be958fac7d2177af039dadeb7e41aa06ed65c737`; scoring rules `d4b4242c0e709416f823e1e5b1e9393bc9328b36775643d56c3b318120d7e43d`; OpenTimestamps proof in [`ledger/timestamps/`](../ledger/timestamps/) | Sealed; reveal after the 2026Q4 filings |
| 1c | 2026-12-07 10:43 | 2026Q3 | 2026Q4 mark change per holding | 911 (3 BDCs) | encrypted file, plaintext hash and manifest in [`ledger/round1c/`](../ledger/round1c/); rules [`ledger/prereg_round1c.md`](../ledger/prereg_round1c.md) | Sealed (encrypted commit-reveal); key published at scoring |
| 1c-full | 2026-12-11 22:26 | 2026Q3 | same, all BDCs | 24,326 (146 BDCs) | [`ledger/prereg_round1c_amendment.md`](../ledger/prereg_round1c_amendment.md); sealed automatically once 150+ BDCs had 2026Q3 data | Sealed (encrypted); key published at scoring |
| 2 | 2026-12-25 07:32 | 2026Q3 | 2026Q4 deep markdowns, headline model, debt only | 15,689 borrower names (171 BDCs) | encrypted file, plaintext hash and manifest in [`ledger/round2/`](../ledger/round2/); rules [`ledger/prereg_round2.md`](../ledger/prereg_round2.md) | Sealed (encrypted); key published at scoring |
| 3 (main test) | 2026-12-25 08:14 | 2026Q3 | same, under a corrected label | 15,213 borrower names (171 BDCs) | encrypted file, plaintext hash and manifest in [`ledger/round3/`](../ledger/round3/); rules [`ledger/prereg_round3.md`](../ledger/prereg_round3.md) | Sealed (encrypted with the round 2 key); key published at scoring |

Round 3 exists because an audit found that about a quarter of the original deep-markdown events were produced by averaging, not by loans being marked down ([`audit/`](../audit/NOTES.md)). Rounds 1 and 2 keep their own rules and will be scored as sealed. Code and data are public, so others could rebuild the encrypted forecasts; the hash and the timestamp are the commitment.

An added check, registered on 2026-12-26, scores round 3 a second time without the few equity stakes that the debt filter let through: [`ledger/prereg_round3_instruments.md`](../ledger/prereg_round3_instruments.md). Round 3 on all sealed names stays the main test.

Forward lender tests R1, F1 and F2 are pre-registered in [`ledger/prereg_round1_addendum.md`](../ledger/prereg_round1_addendum.md) (SHA-256 `2f91f264…ff65`). Since 2026-12-08 every version of every pre-registration file gets an OpenTimestamps (Bitcoin) proof automatically: [`ledger/timestamps/prereg/`](../ledger/timestamps/prereg/).

