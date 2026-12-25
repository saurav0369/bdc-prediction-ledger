"""LLM analysts against ranking by the current mark, on the 400 step 2 cases, and AUCs on loans still marked at 90% or more.

Run from the repository root:  python results/step2/versus_current_mark.py
Descriptive: these comparisons were not pre-registered. Borrower-clustered bootstrap, 2,000 draws, seed 0.
"""
import json
import numpy as np, pandas as pd
from scipy.stats import rankdata

L = pd.read_csv('llm2/labels.csv').set_index('case_id')


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s, float)
    n1 = y.sum(); n0 = len(y) - n1
    return (rankdata(s)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def boot(df, stat, B=2000):
    rng = np.random.default_rng(0)
    pos = {c: i for i, c in enumerate(df.index)}
    groups = [np.array([pos[c] for c in g.index]) for _, g in df.groupby('borrower_key')]
    v = []
    for _ in range(B):
        d = df.iloc[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        if 0 < d.y.sum() < len(d):
            v.append(stat(d))
    lo, hi = np.percentile(v, [2.5, 97.5])
    return stat(df), lo, hi


names = {}
for m, p in [('120B', 'openai__gpt-oss-120b'), ('20B', 'openai__gpt-oss-20b')]:
    for s, tag in [('single', 'no base rate'), ('single_br', 'base rate stated')]:
        S = {}
        for line in open(f'llm2/out/{p}/{s}.jsonl'):
            r = json.loads(line); f = r['final']
            if f.get('ok') and f.get('p1') is not None:
                S[r['case_id']] = float(f['p1'])
        names[f'{m}, {tag}'] = f'{m}_{s}'
        L[f'{m}_{s}'] = pd.Series(S)

out = ['# LLM analysts against the current mark (descriptive)', '',
       'Made by `results/step2/versus_current_mark.py`. `current_mark` in `llm2/labels.csv` is the ranking score (a lower mark means more risk).', '',
       '## AUC difference on all 400 cases', '', '| Ranker | Minus current mark [95% CI] |', '|---|---|']
for lab, c in [*names.items(), ('Boosting', 'boosting')]:
    d = L.dropna(subset=[c])
    e = boot(d, lambda x: auc(x.y, x[c]) - auc(x.y, x.current_mark))
    out.append(f'| {lab} | {e[0]:+.3f} [{e[1]:+.3f}, {e[2]:+.3f}] |')
H = L[L.healthy]
out += ['', f'## AUC on loans still marked at 90% or more ({len(H)} cases, {int(H.y.sum())} events)', '', '| Ranker | AUC [95% CI] |', '|---|---|']
for lab, c in [('Boosting', 'boosting'), ('Current mark', 'current_mark'), *names.items()]:
    e = boot(H.dropna(subset=[c]), lambda x: auc(x.y, x[c]))
    out.append(f'| {lab} | {e[0]:.3f} [{e[1]:.3f}, {e[2]:.3f}] |')
open('results/step2/versus_current_mark.md', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
