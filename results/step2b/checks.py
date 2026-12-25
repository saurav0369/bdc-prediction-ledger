"""Checks and exploratory analyses for step 2b (2026-12-25). Run from the repo root: python results/step2b/checks.py

1. Independent recomputation of the committee and boosting AUCs with scikit-learn.
2. Exploratory, not pre-registered: a wider interval that allows for two looks, committee vs current mark, healthy-loan intervals, and the committee
   decomposition (persona average, debate round, chair) on all scored cases and on the new cases only.
Uses committee answers returned by the cut-off, 2026-12-24 23:59 UTC."""
import json
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score as A
L = pd.read_csv('llm2/labels.csv').set_index('case_id')
MODELS = {'120B': 'openai__gpt-oss-120b', '20B': 'openai__gpt-oss-20b'}
CUT = '2026-12-24T23:59:59Z'

def boot(df, stat, B=2000, level=95):
    rng = np.random.default_rng(0); pos = {c: i for i, c in enumerate(df.index)}
    gi = [np.array([pos[c] for c in g.index]) for _, g in df.groupby('borrower_key')]
    v = []
    for _ in range(B):
        d = df.iloc[np.concatenate([gi[i] for i in rng.integers(0, len(gi), len(gi))])]
        if 0 < d.y.sum() < len(d): v.append(stat(d))
    lo, hi = np.percentile(v, [(100 - level) / 2, 100 - (100 - level) / 2]); return f'{stat(df):+.3f} [{lo:+.3f}, {hi:+.3f}]'

def mean(rnd):
    p = [x['p1'] for x in rnd.values() if x.get('ok') and x.get('p1') is not None]
    return np.mean(p) if p else np.nan

for m, d in MODELS.items():
    C = {}
    for l in open(f'llm2/out/{d}/committee_br.jsonl'):
        r = json.loads(l)
        if r['final'].get('ok') and r['utc'] <= CUT: C[r['case_id']] = r
    S = {}
    for s in ['single', 'single_br']:
        S[s] = {}
        for l in open(f'llm2/out/{d}/{s}.jsonl'):
            r = json.loads(l)
            if r['final'].get('ok') and r['final'].get('p1') is not None: S[s][r['case_id']] = r['final']['p1']
    df = L.loc[list(C)].copy()
    df['chair'] = [C[k]['final']['p1'] for k in df.index]
    df['r1'] = [mean(C[k]['r1']) for k in df.index]; df['r2'] = [mean(C[k]['r2']) for k in df.index]
    df['single'] = pd.Series(S['single']); df['single_br'] = pd.Series(S['single_br']); df['mark'] = -df.current_mark if A(df.y, df.current_mark) < 0.5 else df.current_mark
    miss = L.drop(df.index)
    print(f'\n===== {m}: {len(df)} scored, {int(df.y.sum())} events; not scored {len(miss)} ({int(miss.y.sum())} events)')
    print(f' sklearn AUC: chair {A(df.y, df.chair):.4f}, boosting {A(df.y, df.boosting):.4f}, current mark {A(df.y, df.mark):.4f}')
    # The extension was decided after the 120-case result, so the 400-case sample was looked at twice.
    # A Bonferroni-style 97.5% interval allows for two looks.
    print(f' boosting - chair, 97.5% interval (two looks): {boot(df, lambda q: A(q.y, q.boosting) - A(q.y, q.chair), B=10000, level=97.5)}')
    n1, n0 = int(L.y.sum()), float(L[L.y == 0].weight.sum())
    w = np.where(df.y == 1, n1 / df.y.sum(), n0 / (1 - df.y).sum())
    print(f' weighted mean prediction: chair {np.average(df.chair, weights=w):.4f}, realised {n1 / (n1 + n0):.4f}')
    for name, x in [('all scored', df), ('new cases only', df[~df.committee_subset])]:
        z = x.dropna(subset=['r1', 'r2', 'single', 'single_br'])
        print(f' -- {name} (n={len(z)}, events {int(z.y.sum())})')
        print('   AUC: ' + ', '.join(f'{c} {A(z.y, z[c]):.3f}' for c in ['single_br', 'single', 'r1', 'r2', 'chair', 'mark', 'boosting']))
        for a, b in [('r1', 'chair'), ('r2', 'r1'), ('chair', 'single'), ('r1', 'single'), ('chair', 'mark'), ('boosting', 'r1')]:
            print(f'   {a} - {b}: {boot(z, lambda q: A(q.y, q[a]) - A(q.y, q[b]))}')
    h = df[df.healthy]
    print(f' healthy loans (n={len(h)}, events {int(h.y.sum())}): chair {boot(h, lambda q: A(q.y, q.chair))}; boosting {boot(h, lambda q: A(q.y, q.boosting))}; boosting - chair {boot(h, lambda q: A(q.y, q.boosting) - A(q.y, q.chair))}')
