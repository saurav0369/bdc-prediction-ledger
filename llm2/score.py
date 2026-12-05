"""Step 2 scoring, following llm2/PREREGISTRATION.md. Run from repo root: python llm2/score.py
Choice made before looking at any LLM score: the ranking/calibration score is p1 (next-quarter probability),
because the label is a next-quarter event. p4 (four-quarter) is reported only as a secondary AUC.
"""
import json, glob, os, sys
import numpy as np, pandas as pd
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

B = 2000
rng_seed = 0
L = pd.read_csv('llm2/labels.csv').set_index('case_id')
MODELS = {'120B': 'openai__gpt-oss-120b', '20B': 'openai__gpt-oss-20b'}
SETUPS = ['single_br', 'single', 'committee_br']

def auc(y, s):
    y = np.asarray(y); s = np.asarray(s, float)
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return np.nan
    r = rankdata(s)
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

def brier(y, p, w): return np.sum(w * (np.asarray(y) - p) ** 2) / np.sum(w)

def load(model, setup, key='p1'):
    out = {}
    for line in open(f'llm2/out/{MODELS[model]}/{setup}.jsonl'):
        r = json.loads(line); f = r['final']
        if f.get('ok') and f.get(key) is not None:
            out[r['case_id']] = float(f[key])
    return pd.Series(out, name=f'{model}_{setup}')

def fail_rate(model, setup, n_expected):
    n = len(load(model, setup)); return 1 - n / n_expected

def clustered_boot(df, stat, B=B, seed=rng_seed):
    """df has 'borrower_key'; stat(df_resampled)->float. Returns point, lo, hi."""
    rng = np.random.default_rng(seed)
    groups = {k: g.index.values for k, g in df.groupby('borrower_key')}
    keys = list(groups); pos = {c: i for i, c in enumerate(df.index)}
    gi = [np.array([pos[c] for c in groups[k]]) for k in keys]
    point = stat(df)
    vals = []
    for _ in range(B):
        pick = rng.integers(0, len(keys), len(keys))
        idx = np.concatenate([gi[i] for i in pick])
        v = stat(df.iloc[idx])
        if not np.isnan(v): vals.append(v)
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return point, lo, hi

def verdict(lo, hi, pos='Data model better', neg='LLM better'):
    return pos if lo > 0 else (neg if hi < 0 else 'No difference shown')

R = {}; md = []
def P(s=''): md.append(s); print(s)

base = L.copy()
P('# Step 2 results: LLMs on the 2026 holdout (scored by llm2/score.py, following llm2/PREREGISTRATION.md)\n')
P(f'Cases: {len(L)} ({int(L.y.sum())} events, {int((1-L.y).sum())} non-events; non-events weighted {L[L.y==0].weight.iloc[0]:.2f} in Brier). Score used: p1 (next-quarter probability). Bootstrap: {B} borrower-clustered draws, 95% percentile intervals.\n')

# completeness
P('## Completeness\n'); P('| Model | Setup | Answered / expected | Failure rate |'); P('|---|---|---|---|')
comp = {}
for m in MODELS:
    for s in SETUPS:
        exp = 120 if s == 'committee_br' else 400
        n = len(load(m, s)); comp[(m, s)] = n / exp
        P(f'| {m} | {s} | {n} / {exp} | {1-n/exp:.1%} |')
P()

# H1 / H2
P('## H1 (ranking) and H2 (calibration)\n')
P('H1 = AUC(boosting) minus AUC(LLM) on the same answered cases (positive favours the data model). H2 = weighted Brier(LLM) minus weighted Brier(base rate) (positive = LLM worse than base rate).\n')
P('| Model | Setup | n | AUC LLM | AUC boosting | H1 diff [95% CI] | H1 verdict | Brier LLM | Brier base rate | H2 diff [95% CI] | H2 verdict |'); P('|---|---|---|---|---|---|---|---|---|---|---|')
R['H1H2'] = {}
for m in MODELS:
    for s in SETUPS:
        if comp[(m, s)] < 0.9: P(f'| {m} | {s} | incomplete | | | | | | | | |'); continue
        p = load(m, s); df = base.loc[p.index].copy(); df['p'] = p
        if s == 'committee_br': df = df[df.committee_subset]
        a_l = auc(df.y, df.p); a_b = auc(df.y, df.boosting)
        h1 = clustered_boot(df, lambda d: auc(d.y, d.boosting) - auc(d.y, d.p))
        bl = brier(df.y, df.p, df.weight); bb = brier(df.y, df.base_rate_model, df.weight)
        h2 = clustered_boot(df, lambda d: brier(d.y, d.p, d.weight) - brier(d.y, d.base_rate_model, d.weight))
        v1 = verdict(h1[1], h1[2]); v2 = 'Worse than base rate' if h2[1] > 0 else ('Better than base rate' if h2[2] < 0 else 'No difference shown')
        R['H1H2'][f'{m}|{s}'] = dict(n=len(df), auc_llm=a_l, auc_boost=a_b, h1=h1, h1_verdict=v1, brier_llm=bl, brier_base=bb, h2=h2, h2_verdict=v2)
        P(f'| {m} | {s} | {len(df)} | {a_l:.3f} | {a_b:.3f} | {h1[0]:+.3f} [{h1[1]:+.3f}, {h1[2]:+.3f}] | {v1} | {bl:.4f} | {bb:.4f} | {h2[0]:+.4f} [{h2[1]:+.4f}, {h2[2]:+.4f}] | {v2} |')
P()

# current-mark reference and p4
P('## Reference rankers on all 400 cases\n')
P(f'AUC boosting {auc(L.y, L.boosting):.3f}; AUC current mark (lower mark = riskier) {auc(L.y, L.current_mark):.3f}; AUC base-rate model {auc(L.y, L.base_rate_model):.3f} (constant, so 0.5).\n')
P('Secondary: AUC using p4 (four-quarter probability) instead of p1, for reference only.\n')
P('| Model | Setup | AUC p1 | AUC p4 |'); P('|---|---|---|---|')
for m in MODELS:
    for s in ['single_br', 'single']:
        p1 = load(m, s); p4 = load(m, s, 'p4')
        P(f'| {m} | {s} | {auc(L.loc[p1.index].y, p1):.3f} | {auc(L.loc[p4.index].y, p4):.3f} |')
P()

# H3
P('## H3 (scale): AUC(120B) minus AUC(20B) on cases answered by both\n'); P('| Setup | n | AUC 120B | AUC 20B | diff [95% CI] | Boosting-minus-LLM gap 20B -> 120B |'); P('|---|---|---|---|---|---|')
R['H3'] = {}
for s in ['single_br', 'single']:
    a = load('120B', s); b = load('20B', s); idx = a.index.intersection(b.index)
    df = base.loc[idx].copy(); df['a'] = a[idx]; df['b'] = b[idx]
    d = clustered_boot(df, lambda x: auc(x.y, x.a) - auc(x.y, x.b))
    ab = auc(df.y, df.boosting)
    R['H3'][s] = dict(n=len(df), auc120=auc(df.y, df.a), auc20=auc(df.y, df.b), diff=d)
    P(f'| {s} | {len(df)} | {auc(df.y, df.a):.3f} | {auc(df.y, df.b):.3f} | {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}] | {ab-auc(df.y, df.b):.3f} -> {ab-auc(df.y, df.a):.3f} |')
P()

# H4
P('## H4 (LLM as an input): 5-fold cross-fitted logistic, seed 0, stratified\n')
def logit(p): p = np.clip(p, 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
def oof(X, y, seed=0):
    o = np.zeros(len(y)); skf = StratifiedKFold(5, shuffle=True, random_state=seed)
    for tr, te in skf.split(X, y):
        o[te] = LogisticRegression(C=1.0, max_iter=1000).fit(X[tr], y[tr]).decision_function(X[te])
    return o
R['H4'] = {}
for m in ['120B', '20B']:
    p = load(m, 'single')
    if len(p) / 400 < 0.9: continue
    df = base.loc[p.index].copy(); df['llm'] = p
    y = df.y.values
    o0 = oof(logit(df[['boosting']].values), y); o1 = oof(np.c_[logit(df.boosting.values), logit(df.llm.values)], y)
    df['o0'] = o0; df['o1'] = o1
    d = clustered_boot(df, lambda x: auc(x.y, x.o1) - auc(x.y, x.o0))
    adds = 'LLM adds information' if (d[0] >= 0.01 and d[1] > 0) else 'LLM does not add information by the bar'
    R['H4'][m] = dict(n=len(df), auc_boost_only=auc(y, o0), auc_boost_llm=auc(y, o1), gain=d, verdict=adds)
    P(f'- **{m} (single, no base-rate line):** out-of-fold AUC boosting only {auc(y,o0):.3f}; boosting + LLM {auc(y,o1):.3f}; gain {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]. Verdict: {adds}.')
P('\n(The pre-registration names the 120B model for H4; the 20B row is extra, for reference.)\n')

# H5
P('## H5 (regimes, descriptive): AUC on healthy (current mark >= 0.90, 28 events) vs the rest\n')
P('| Ranker | Healthy AUC | Rest AUC |'); P('|---|---|---|')
def reg(name, y, s, h):
    return f'| {name} | {auc(y[h], s[h]):.3f} | {auc(y[~h], s[~h]):.3f} |'
h = L.healthy.values; y = L.y.values
P(reg('Boosting', y, L.boosting.values, h)); P(reg('Current mark', y, L.current_mark.values, h))
for m in MODELS:
    for s in ['single_br', 'single']:
        p = load(m, s).reindex(L.index)
        if p.isna().any():
            ok = p.notna().values; yy = y[ok]; hh = h[ok]; ss = p.values[ok]
            P(reg(f'{m} {s}', yy, ss, hh))
        else: P(reg(f'{m} {s}', y, p.values, h))
P()

# committee vs single
P('## Committee vs single analyst (both with base-rate line), committee subset (60 events, 60 non-events)\n')
P('| Model | n | AUC committee | AUC single | AUC diff [95% CI] | Brier diff (committee - single) [95% CI] |'); P('|---|---|---|---|---|---|')
R['committee'] = {}
for m in MODELS:
    c = load(m, 'committee_br'); s_ = load(m, 'single_br'); idx = c.index.intersection(s_.index)
    df = base.loc[idx].copy(); df['c'] = c[idx]; df['s'] = s_[idx]; df = df[df.committee_subset]
    da = clustered_boot(df, lambda x: auc(x.y, x.c) - auc(x.y, x.s))
    db = clustered_boot(df, lambda x: brier(x.y, x.c, x.weight) - brier(x.y, x.s, x.weight))
    R['committee'][m] = dict(n=len(df), auc_c=auc(df.y, df.c), auc_s=auc(df.y, df.s), dauc=da, dbrier=db)
    P(f'| {m} | {len(df)} | {auc(df.y, df.c):.3f} | {auc(df.y, df.s):.3f} | {da[0]:+.3f} [{da[1]:+.3f}, {da[2]:+.3f}] | {db[0]:+.4f} [{db[1]:+.4f}, {db[2]:+.4f}] |')
P()
os.makedirs('results/step2', exist_ok=True)
open('results/step2/results.md', 'w').write('\n'.join(md) + '\n')
json.dump(R, open('results/step2/results.json', 'w'), indent=1, default=float)
