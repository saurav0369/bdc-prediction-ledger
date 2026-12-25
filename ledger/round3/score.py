"""Score the sealed round 3 forecasts, as in ledger/prereg_round3.md.

    python ledger/round3/score.py --forecasts ledger_round3.csv [--round2 ledger_round2.csv]

Checks each file against its sealed hash, builds the SEC panel with the same code and filter, and applies tests T1-T3
under the corrected label. With --round2, round 2's sealed forecasts are scored against the same label, without a bar."""
import argparse, hashlib, json, os, sys
import common as C

HERE = C.HERE; NEXT = '2026Q4'


def check(path, manifest):
    man = json.load(open(manifest)); h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    if h != man['plaintext_sha256']: sys.exit(f'{path} does not match the sealed hash ({h})')
    return C.pd.read_csv(path), man


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--forecasts', required=True); ap.add_argument('--round2'); a = ap.parse_args()
    fc, man = check(a.forecasts, os.path.join(HERE, 'manifest.json')); p = C.R1C.load_panel(); n = p[p.quarter == NEXT].cik.nunique()
    share = n / man['bdcs_with_2026Q3_data']
    if share < 0.8 and not os.environ.get('FORCE'): sys.exit(f'only {n} BDCs have {NEXT} data ({share:.0%}); the rule needs 80%')
    now = [(k, int(c), float(x), float(f)) for k, s in zip(fc.borrower_key, fc.lenders) for c, x, f in (z.split(':') for z in s.split(';'))]
    now = C.pd.DataFrame(now, columns=['id', 'cik', 'cost', 'fair_value'])
    nxt = C.lender_marks(C.clean_rows(p[p.quarter == NEXT])).rename(columns={'borrower_key': 'id'})[['id', 'cik', 'cost', 'fair_value']]
    y = C.same_lender_event(now, nxt); names = sorted(p.borrower_key.dropna().unique()); names = sorted(set(names) | set(fc.borrower_key))
    d = fc.assign(y=fc.borrower_key.map(y)); s = d.dropna(subset=['y']).copy(); s['y'] = s.y.astype(int)
    R = {'round3': C.R2.evaluate(C.by_company(s, names)), 'meta': {'sealed_rows': len(fc), 'scored_rows': len(s), 'bdcs_with_2026Q4_data': int(n), 'share_of_sealed_bdcs': float(share)}}
    md = '# Round 3: sealed forecasts scored under the corrected label\n\n' + C.R2.report(R['round3'], '2026Q3 to 2026Q4, sealed before the 2026Q4 filings')
    md += f"\nSealed {len(fc):,} names; {len(s):,} scored. BDCs with 2026Q4 data: {n} ({share:.0%} of the seal).\n"
    if a.round2:
        f2, _ = check(a.round2, os.path.join(C.ROOT, 'ledger', 'round2', 'manifest.json'))
        x = f2.assign(y=f2.borrower_key.map(y)).dropna(subset=['y']); R['round2_forecasts'] = C.R2.evaluate(C.by_company(x, sorted(set(names) | set(x.borrower_key))))
        md += '\n' + C.R2.report(R['round2_forecasts'], 'Round 2 forecasts against the corrected label', bars=False)
    json.dump(R, open(os.path.join(HERE, 'score.json'), 'w'), indent=1); open(os.path.join(HERE, 'score.md'), 'w').write(md); print(md)


if __name__ == '__main__':
    main()
