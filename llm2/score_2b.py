"""Step 2b scoring, following llm2/PREREGISTRATION_2b.md. Run from the repo root: python llm2/score_2b.py
Written and committed before any of the 280 new committee cases was run."""
import json, os
import numpy as np, pandas as pd
from scipy.stats import rankdata

B = 2000; SEED = 0; MIN_DONE = 360
L = pd.read_csv('llm2/labels.csv').set_index('case_id')
MODELS = {'120B': 'openai__gpt-oss-120b', '20B': 'openai__gpt-oss-20b'}

def auc(y, s):
    y = np.asarray(y); s = np.asarray(s, float); n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return np.nan
    r = rankdata(s); return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

def brier(y, p, w): return np.sum(w * (np.asarray(y) - p) ** 2) / np.sum(w)

def load(model, setup):
    out = {}; path = f'llm2/out/{MODELS[model]}/{setup}.jsonl'
    if not os.path.exists(path): return pd.Series(dtype=float)
    for line in open(path):
        r = json.loads(line); f = r['final']
        if f.get('ok') and f.get('p1') is not None: out[r['case_id']] = float(f['p1'])
    return pd.Series(out)

def boot(df, stat):
    rng = np.random.default_rng(SEED); pos = {c: i for i, c in enumerate(df.index)}
    gi = [np.array([pos[c] for c in g.index]) for _, g in df.groupby('borrower_key')]
    vals = []
    for _ in range(B):
        idx = np.concatenate([gi[i] for i in rng.integers(0, len(gi), len(gi))]); v = stat(df.iloc[idx])
        if not np.isnan(v): vals.append(v)
    lo, hi = np.percentile(vals, [2.5, 97.5]); return stat(df), lo, hi

def v1(lo, hi): return 'Data model better' if lo > 0 else ('LLM better' if hi < 0 else 'No difference shown')
def v2(lo, hi): return 'Worse than base rate' if lo > 0 else ('Better than base rate' if hi < 0 else 'No difference shown')
f3 = lambda t: f'{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]'
f4 = lambda t: f'{t[0]:+.4f} [{t[1]:+.4f}, {t[2]:+.4f}]'

md = []; R = {}
def P(s=''): md.append(s); print(s)
P('# Step 2b results: committees on all 400 holdout cases (llm2/score_2b.py, following llm2/PREREGISTRATION_2b.md)\n')
P(f'Score: p1. Bootstrap: {B} borrower-clustered draws, seed {SEED}. Non-events weighted {L[L.y==0].weight.iloc[0]:.2f} in Brier.\n')
P('| Model | Sample | n (events) | AUC committee | AUC boosting | H1b gap [95% CI] | H1b verdict | Brier committee | Brier base rate | H2b diff [95% CI] | H2b verdict |')
P('|---|---|---|---|---|---|---|---|---|---|---|')
for m in MODELS:
    c = load(m, 'committee_br'); R[m] = {}
    if len(c) < MIN_DONE:
        P(f'| {m} | all 400 | incomplete: {len(c)} of 400 answered | | | | | | | | |'); continue
    for name in ['all 400 (primary)', '280 new only (no bar)']:
        df = L.loc[c.index].copy(); df['p'] = c
        if name.startswith('280'): df = df[~df.committee_subset]
        # Amendment 2026-12-08 (llm2/PREREGISTRATION_2b_amendment.md): weights make each sample represent the holdout.
        # On all 400 cases this equals the original weights (events 1, non-events 36.50).
        N1 = int(L.y.sum()); N0 = float(L[L.y == 0].weight.sum())
        df['weight'] = np.where(df.y == 1, N1 / df.y.sum(), N0 / (1 - df.y).sum())
        h1 = boot(df, lambda d: auc(d.y, d.boosting) - auc(d.y, d.p))
        h2 = boot(df, lambda d: brier(d.y, d.p, d.weight) - brier(d.y, d.base_rate_model, d.weight))
        R[m][name] = dict(n=len(df), events=int(df.y.sum()), auc_c=auc(df.y, df.p), auc_b=auc(df.y, df.boosting), h1=h1, h2=h2,
                          h1_verdict=v1(h1[1], h1[2]), h2_verdict=v2(h2[1], h2[2]))
        P(f'| {m} | {name} | {len(df)} ({int(df.y.sum())}) | {auc(df.y, df.p):.3f} | {auc(df.y, df.boosting):.3f} | {f3(h1)} | {v1(h1[1], h1[2])} | '
          f'{brier(df.y, df.p, df.weight):.4f} | {brier(df.y, df.base_rate_model, df.weight):.4f} | {f4(h2)} | {v2(h2[1], h2[2])} |')
P()
P('## Descriptive: committee minus single analyst on all 400 cases (AUC)\n')
P('| Model | vs single + base-rate line | vs single, no base-rate line | Committee AUC, healthy (mark >= 0.90) | Committee AUC, rest |'); P('|---|---|---|---|---|')
for m in MODELS:
    c = load(m, 'committee_br')
    if len(c) < MIN_DONE: P(f'| {m} | incomplete | | | |'); continue
    cells = []
    for s in ['single_br', 'single']:
        o = load(m, s); idx = c.index.intersection(o.index); df = L.loc[idx].copy(); df['c'] = c[idx]; df['o'] = o[idx]
        cells.append(f3(boot(df, lambda d: auc(d.y, d.c) - auc(d.y, d.o))))
    df = L.loc[c.index].copy(); df['p'] = c; h = df.healthy.values
    P(f'| {m} | {cells[0]} | {cells[1]} | {auc(df.y[h], df.p[h]):.3f} | {auc(df.y[~h], df.p[~h]):.3f} |')
os.makedirs('results/step2b', exist_ok=True)
open('results/step2b/results.md', 'w').write('\n'.join(md) + '\n')
json.dump(R, open('results/step2b/results.json', 'w'), indent=1, default=float)
