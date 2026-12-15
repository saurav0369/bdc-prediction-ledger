"""Score a sealed round 1c forecast file against realised marks, as in ledger/prereg_round1c.md
and ledger/prereg_round1c_scoring.md.

    python ledger/round1c/score.py --forecasts ledger_round1c_full.csv --out ledger/round1c_full/score

Steps: check the forecast file against the sealed hash in the manifest, build the SEC panel
(same code and filters as forecast.py), take each sealed holding's mark in the next quarter,
and compute tests C1-C3. Holdings that are no longer held are not scored (pre-registered).
"""
import argparse, hashlib, json, os, sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forecast as F  # noqa: E402  (same panel, holdings and scoring code that produced the seal)


def c3_borrower_clustered(d, nboot):
    """C3 interval from a bootstrap that resamples borrowers, as the pre-registration states."""
    rng = np.random.default_rng(0); pos = {c: i for i, c in enumerate(d.index)}
    gi = [np.array([pos[c] for c in g.index]) for _, g in d.groupby('borrower_key')]
    rho, dn = [], []
    for _ in range(nboot):
        s = d.iloc[np.concatenate([gi[i] for i in rng.integers(0, len(gi), len(gi))])]
        g = F.fund_table(s)
        if len(g) < 3: continue
        a = spearmanr(g.pred, g.real).statistic; b = spearmanr(g.naive, g.real).statistic
        if np.isfinite(a) and np.isfinite(b): rho.append(a); dn.append(a - b)
    return [float(x) for x in np.percentile(rho, [2.5, 97.5])], [float(x) for x in np.percentile(dn, [2.5, 97.5])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--forecasts', required=True, help='decrypted forecast CSV')
    ap.add_argument('--manifest', default=None, help='manifest.json of the seal (default: guessed from --out)')
    ap.add_argument('--out', required=True, help='output prefix, e.g. ledger/round1c_full/score')
    a = ap.parse_args()

    man_path = a.manifest or os.path.join(os.path.dirname(a.out), 'manifest.json')
    man = json.load(open(man_path))
    h = hashlib.sha256(open(a.forecasts, 'rb').read()).hexdigest()
    if h != man['plaintext_sha256']:
        sys.exit(f'forecast file does not match the sealed hash ({h} vs {man["plaintext_sha256"]})')
    fc = pd.read_csv(a.forecasts)
    asof = pd.Period(man['as_of_quarter'], freq='Q'); nxt = asof + 1

    hold = F.holdings(F.load_panel())
    have = sorted(set(hold.quarter))
    if str(nxt) not in have:
        sys.exit(f'no {nxt} data in the SEC panel yet (latest {have[-1]})')
    cov = hold[hold.quarter == str(nxt)].cik.nunique() / max(1, fc.cik.nunique())
    t = hold[hold.quarter == str(asof)][['cik', 'borrower_key', 'dm1']]
    t1 = hold[hold.quarter == str(nxt)][['cik', 'borrower_key', 'm']].rename(columns={'m': 'm_next'})
    d = fc.merge(t, on=['cik', 'borrower_key'], how='left').merge(t1, on=['cik', 'borrower_key'], how='left')
    d['y'] = d.m_next - d.m

    res = F.score(d)
    dd = d.dropna(subset=['y']).reset_index(drop=True)
    if res['C3']['n_bdcs'] >= 3:
        rho_b, dn_b = c3_borrower_clustered(dd, F.NBOOT)
        r = res['C3']['rho']
        res['C3']['rho_interval_borrower_clustered'] = rho_b
        res['C3']['rho_minus_naive_interval_borrower_clustered'] = dn_b
        lower = min(r[1], rho_b[0])                         # the more conservative of the two intervals decides
        res['C3_pass'] = r[0] >= 0.30 and lower > 0
    else:
        res['C3_pass'] = None; res['C3']['note'] = 'not computable (fewer than 3 BDCs with 20 scored holdings)'
    res.update(sealed_rows=len(fc), scored_rows=len(dd), share_scored=len(dd) / len(fc),
               outcome_quarter=str(nxt), bdc_coverage_next_quarter=float(cov), forecast_sha256=h)
    json.dump(res, open(a.out + '.json', 'w'), indent=1, default=float)
    md = F.report(res, f"Round 1c scored: {man['as_of_quarter']} -> {nxt}")
    if res['C3_pass'] is None:
        md = '\n'.join(l if not l.startswith('**C3**') else '**C3** not computable: fewer than 3 BDCs with 20 scored holdings.' for l in md.split('\n'))
    else:
        md = md.replace('-> PASS; naive', '-> see below; naive').replace('-> FAIL; naive', '-> see below; naive')
    md += (f"\nSealed rows {len(fc):,}; scored {len(dd):,} ({len(dd)/len(fc):.0%}; holdings no longer held are not scored). "
           f"BDCs with {nxt} data relative to the seal: {cov:.0%}.\n")
    if res['C3_pass'] is not None:
        lo, hi = res['C3']['rho_interval_borrower_clustered']
        md += (f"C3 borrower-clustered interval [{lo:+.4f}, {hi:+.4f}]; "
               f"verdict uses the more conservative interval -> {'PASS' if res['C3_pass'] else 'FAIL'}.\n")
    open(a.out + '.md', 'w').write(md)
    print(md)


if __name__ == '__main__':
    main()
