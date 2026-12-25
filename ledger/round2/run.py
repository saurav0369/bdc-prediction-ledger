"""Ledger round 2, exactly as in ledger/prereg_round2.md. Run from the repository root:  python ledger/round2/run.py

Part B (the seal) is written before Part A (the second-quarter holdout) is computed.
Public outputs:  ledger/round2/manifest.json, forecasts.enc.json, holdout_2026Q2.md, holdout_2026Q2.json
Private output:  the plaintext forecasts are written only to WORKDIR and are never committed.
"""
import hashlib, json, os, platform, time
import numpy as np, pandas as pd, sklearn
import common as C

HERE = os.path.dirname(os.path.abspath(__file__)); work = C.R1C.work
T0 = time.time(); lg = lambda m: print(f'[{(time.time() - T0) / 60:5.1f} min] {m}', flush=True)
sha = lambda path: hashlib.sha256(open(path, 'rb').read()).hexdigest()
MIN_BDCS = int(os.environ.get('MIN_BDCS', 150))
SEEN_BY = pd.Timestamp('2026-10-31')      # 2026Q3 filings in the data when the first holdout was scored


def main():
    p = C.R1C.load_panel(); lg('panel loaded')
    n_q3 = int(p[p.quarter == C.ASOF].cik.nunique()); later = p[p.quarter > C.ASOF]
    known = set(later.borrower_key.dropna()); n_later = int(later.cik.nunique())
    lg(f'BDCs with {C.ASOF} data: {n_q3}; with later data: {n_later}')
    assert n_q3 >= MIN_BDCS, f'{C.ASOF} data is not complete'
    assert n_later <= 20, 'too many BDCs already have 2026Q4 data'
    p = p[p.quarter <= C.ASOF].copy()
    df = C.B.borrower_quarters(p, event_source='markdown')

    # ---------- Part B: sealed forecasts for 2026Q4 (written first)
    tr = df[(df.qi < C.q(C.ASOF)) & df.event_1q.notna()]; te = df[df.qi == C.q(C.ASOF)]
    out = C.fit_predict(tr, te); n_all = len(out)
    out = out[~out.borrower_key.isin(known)].sort_values('borrower_key').reset_index(drop=True)
    plain = out.to_csv(index=False, float_format='%.6f', lineterminator='\n').encode()
    open(os.path.join(work, 'ledger_round2.csv'), 'wb').write(plain)
    enc = os.path.join(HERE, 'forecasts.enc.json'); json.dump(C.R1C.encrypt(plain, os.path.join(HERE, 'public_key.pem')), open(enc, 'w'))
    files = ['ledger/prereg_round2.md', 'ledger/round2/common.py', 'ledger/round2/run.py', 'ledger/round2/score.py',
             'ledger/round2/public_key.pem', 'ledger/round1c/forecast.py', 'src/baselines.py', 'src/bdc_audit.py']
    man = {'round': '2', 'sealed_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'as_of_quarter': C.ASOF,
           'predicts': 'deep markdown in 2026Q4 (next quarter), debt only', 'rows': len(out),
           'rows_at_90_or_more': int((out.mark_mean >= 0.90).sum()), 'dropped_outcome_already_public': n_all - len(out),
           'bdcs_with_2026Q3_data': n_q3, 'bdcs_with_later_data': n_later, 'train_rows': len(tr), 'train_events': int(tr.event_1q.sum()),
           'mean_prediction': {m: round(float(out[m].mean()), 6) for m in C.MODELS},
           'plaintext_sha256': hashlib.sha256(plain).hexdigest(), 'encrypted_file': 'forecasts.enc.json', 'encrypted_sha256': sha(enc),
           'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__, 'scikit-learn': sklearn.__version__},
           'code_sha256': {f: sha(os.path.join(C.ROOT, f)) for f in files}}
    json.dump(man, open(os.path.join(HERE, 'manifest.json'), 'w'), indent=1)
    lg(f"sealed {len(out):,} forecasts; plaintext sha256 {man['plaintext_sha256']}")

    # ---------- Part A: second-quarter holdout, same split and model as the first holdout
    tr, te = C.B.time_split(df, '2026Q1', horizon=1)
    d = C.fit_predict(tr, te).assign(y=te.event_1q.values).dropna(subset=['y']); d['y'] = d.y.astype(int)
    filed = pd.to_datetime(p.filed.astype(str), errors='coerce', format='mixed')
    early = p[(p.quarter == C.ASOF) & (filed <= SEEN_BY)]
    seen = set(early.borrower_key.dropna())
    q2 = d[d.quarter == '2026Q2']; fresh = q2[~q2.borrower_key.isin(seen)]
    lg(f'2026Q2 rows {len(q2):,}; already seen {len(q2) - len(fresh):,} (from {early.cik.nunique()} early filers); fresh {len(fresh):,}')
    parts = {'fresh_2026Q2': fresh, 'all_2026Q2': q2, '2026Q1': d[d.quarter == '2026Q1'], 'both_quarters': d[d.quarter <= '2026Q2']}
    R = {k: C.evaluate(v) for k, v in parts.items()}
    R['meta'] = {'train_rows': int(tr.event_1q.notna().sum()), 'train_events': int(tr.event_1q.sum()),
                 'early_filers': int(early.cik.nunique()), 'rows_already_seen': len(q2) - len(fresh)}
    json.dump(R, open(os.path.join(HERE, 'holdout_2026Q2.json'), 'w'), indent=1)
    t = {'fresh_2026Q2': 'Primary: 2026Q2 to 2026Q3, borrowers not seen before', 'all_2026Q2': 'All 2026Q2 rows (no bar applies)',
         '2026Q1': 'For reference: 2026Q1 rows, already reported in the first holdout (no bar applies)',
         'both_quarters': 'Both quarters pooled (no bar applies)'}
    head = ('# Round 2, Part A: second-quarter holdout\n\nTraining is identical to the first 2026 holdout. Tests and bars: `ledger/prereg_round2.md`. '
            'Only the primary sample carries verdicts; the others are descriptive.\n\n')
    open(os.path.join(HERE, 'holdout_2026Q2.md'), 'w').write(head + '\n'.join(C.report(R[k], t[k], bars=k == 'fresh_2026Q2') for k in t))
    lg('Part A scored')


if __name__ == '__main__':
    main()
