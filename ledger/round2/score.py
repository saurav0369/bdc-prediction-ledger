"""Score the sealed round 2 forecasts, as in ledger/prereg_round2.md.

    python ledger/round2/score.py --forecasts ledger_round2.csv

Checks the file against the sealed hash, builds the SEC panel with the same code and filter,
and applies tests T1-T3 to borrowers that still have a 2026Q4 mark."""
import argparse, hashlib, json, os, sys
import common as C

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--forecasts', required=True); a = ap.parse_args()
    man = json.load(open(os.path.join(HERE, 'manifest.json')))
    h = hashlib.sha256(open(a.forecasts, 'rb').read()).hexdigest()
    if h != man['plaintext_sha256']: sys.exit(f'forecast file does not match the sealed hash ({h})')
    fc = C.pd.read_csv(a.forecasts); p = C.R1C.load_panel(); nxt = '2026Q4'
    n = p[p.quarter == nxt].cik.nunique(); share = n / man['bdcs_with_2026Q3_data']
    if share < 0.8 and not os.environ.get('FORCE'): sys.exit(f'only {n} BDCs have {nxt} data ({share:.0%}); the rule needs 80%')
    x = p[p.quarter == nxt].dropna(subset=['borrower_key', 'fv_to_cost'])
    m = x.assign(m=x.fv_to_cost.clip(0, 1.5)).groupby('borrower_key').m.mean()
    d = fc.assign(m_next=fc.borrower_key.map(m)); gone = d[d.m_next.isna()]; d = d.dropna(subset=['m_next']).copy()
    d['y'] = ((d.m_next < C.B.MD_LEVEL) & (d.m_next - d.mark_mean <= -C.B.MD_DROP)).astype(int)
    R = C.evaluate(d)
    R['meta'] = {'sealed_rows': len(fc), 'scored_rows': len(d), 'not_scored': len(gone), 'mean_prediction_not_scored': float(gone.boosting.mean()) if len(gone) else None,
                 'bdcs_with_2026Q4_data': int(n), 'share_of_sealed_bdcs': float(share)}
    json.dump(R, open(os.path.join(HERE, 'score.json'), 'w'), indent=1)
    md = '# Round 2, Part B: sealed forecasts scored\n\n' + C.report(R, '2026Q3 to 2026Q4, sealed before the 2026Q4 filings')
    md += f"\nSealed {len(fc):,} rows; {len(d):,} scored; {len(gone):,} have no 2026Q4 mark. BDCs with 2026Q4 data: {n} ({share:.0%} of the seal).\n"
    open(os.path.join(HERE, 'score.md'), 'w').write(md); print(md)


if __name__ == '__main__':
    main()
