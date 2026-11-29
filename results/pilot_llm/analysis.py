"""Pilot analysis for the preprint. Every number in the paper comes from results.json,
which this script writes. Inputs are the Kaggle outputs in data/ (md5s listed in results.json)."""
import json, hashlib, sys
import numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/bdc')
import llm_run as L

D = '/home/claude/bdc/paper/data/'
s = pd.read_csv(D + 'pilot_all_predictions.csv')
v1 = pd.read_csv(D + 'llm_v1.csv')
vb = pd.read_csv(D + 'llm_v1br.csv')
pr = pd.read_csv(D + 'preds_v3.csv.gz')
N_EV, N_NE = int(pr.y.sum()), int((pr.y == 0).sum())
assert (N_EV, N_NE) == (98, 49869)
assert len(s) == 60 and int(s.y.sum()) == 30
assert (v1.borrower_key.values == s.borrower_key.values).all() and (vb.borrower_key.values == s.borrower_key.values).all()
assert np.allclose(v1.committee, s.llm_committee) and np.allclose(vb.committee, s.br_committee)
w = np.where(s.y == 1, N_EV / 30, N_NE / 30)
TRUE_RATE = N_EV / (N_EV + N_NE)

MODELS = ['base_rate', 'logistic', 'boosting', 'world_model', 'hybrid',
          'llm_single', 'llm_committee', 'br_single', 'br_committee']
R = {'inputs_md5': {f: hashlib.md5(open(D + f, 'rb').read()).hexdigest() for f in
                    ['pilot_all_predictions.csv', 'llm_v1.csv', 'llm_v1br.csv', 'preds_v3.csv.gz']},
     'n_events_test': N_EV, 'n_nonevents_test': N_NE, 'test_event_rate': TRUE_RATE}

tab = L.score(s, MODELS, w)
tab['brier_skill'] = 1 - tab.brier_w / tab.loc['base_rate', 'brier_w']
tab['overstatement'] = tab.mean_p_w / TRUE_RATE
tab['n_distinct'] = [s[m].round(6).nunique() for m in MODELS]
R['pilot'] = tab.to_dict(orient='index')


def wbrier(df, c):
    ww = np.where(df.y == 1, N_EV / 30, N_NE / 30)
    return float(np.sum(ww * (df[c] - df.y) ** 2) / np.sum(ww))


def boot(fn, n=4000, seed=0):
    rng = np.random.default_rng(seed)
    g = s.groupby('borrower_key').indices; keys = list(g)
    d0 = fn(s); ds = []
    for _ in range(n):
        idx = np.concatenate([g[k] for k in rng.choice(keys, len(keys))])
        t = s.iloc[idx]
        if t.y.nunique() < 2: continue
        ds.append(fn(t))
    lo, hi = np.nanpercentile(ds, [2.5, 97.5])
    return [float(d0), float(lo), float(hi)]


R['auc_diff'] = {f'{a}-{b}': boot(lambda t, a=a, b=b: L.auc(t.y, t[a]) - L.auc(t.y, t[b]))
                 for a, b in [('boosting', 'llm_committee'), ('world_model', 'llm_committee'),
                              ('llm_single', 'llm_committee'), ('boosting', 'world_model'),
                              ('br_committee', 'llm_committee'), ('boosting', 'br_committee'),
                              ('world_model', 'br_committee'), ('logistic', 'br_committee')]}
R['auc'] = {m: boot(lambda t, m=m: L.auc(t.y, t[m])) for m in MODELS if m not in ('base_rate',)}
# weighted Brier differences (positive = first model worse)
R['brier_diff'] = {f'{a}-{b}': boot(lambda t, a=a, b=b: wbrier(t, a) - wbrier(t, b))
                   for a, b in [('llm_committee', 'base_rate'), ('llm_single', 'base_rate'),
                                ('br_committee', 'base_rate'), ('br_committee', 'boosting'),
                                ('boosting', 'base_rate'), ('world_model', 'base_rate')]}

# committee aggregation: chair vs the members' round-2 views
def agg(df):
    m = df[['r2_sponsor_advocate', 'r2_credit_skeptic', 'r2_workout_specialist']]
    mean, lo, hi = m.mean(axis=1), m.min(axis=1), m.max(axis=1)
    return dict(chair_above_mean=int((df.committee > mean + 1e-9).sum()),
                chair_below_mean=int((df.committee < mean - 1e-9).sum()),
                chair_equal_mean=int((abs(df.committee - mean) <= 1e-9).sum()),
                chair_outside_range=int(((df.committee < lo - 1e-9) | (df.committee > hi + 1e-9)).sum()),
                mean_abs_gap=float((df.committee - mean).abs().mean()),
                auc_member_mean=L.auc(df.y, mean), auc_chair=L.auc(df.y, df.committee),
                reason_says_average=int(df.committee_reason.str.contains('averag', case=False).sum()))
R['aggregation'] = {'v1': agg(v1), 'v1br': agg(vb)}
R['rounds'] = {}
for tag, df in [('v1', v1), ('v1br', vb)]:
    r = {}
    for n in ['sponsor_advocate', 'credit_skeptic', 'workout_specialist']:
        r[n] = dict(auc_r1=L.auc(df.y, df[f'r1_{n}']), auc_r2=L.auc(df.y, df[f'r2_{n}']),
                    mean_r1=float(df[f'r1_{n}'].mean()), mean_r2=float(df[f'r2_{n}'].mean()))
    R['rounds'][tag] = r
R['br_single_values'] = {str(k): int(v) for k, v in s.br_single.round(6).value_counts().items()}
R['br_single_nonmodal_outcomes'] = s.loc[s.br_single.round(6) != 0.0016, 'y'].astype(int).tolist()
R['llm_single_values'] = {str(k): int(v) for k, v in s.llm_single.round(6).value_counts().items()}

# full test set (all 49,967 borrower-quarters, 98 events), data models only
full = {}
for m in ['base_rate', 'logistic', 'boosting', 'world_model', 'hybrid']:
    p = pr[m].to_numpy(float); y = pr.y.to_numpy(int)
    full[m] = dict(auc=L.auc(y, p), brier=float(np.mean((p - y) ** 2)), mean_p=float(p.mean()))
R['full_test'] = full
R['full_test_auc_diff'] = {}
rng = np.random.default_rng(1)
g = pr.groupby('borrower_key').indices; keys = np.array(list(g)); idxs = list(g.values())
for a, b in [('boosting', 'world_model'), ('logistic', 'world_model'), ('hybrid', 'world_model'), ('boosting', 'logistic')]:
    d0 = L.auc(pr.y, pr[a]) - L.auc(pr.y, pr[b]); ds = []
    for _ in range(1000):
        pick = rng.integers(0, len(keys), len(keys))
        idx = np.concatenate([idxs[i] for i in pick]); t = pr.iloc[idx]
        ds.append(L.auc(t.y, t[a]) - L.auc(t.y, t[b]))
    R['full_test_auc_diff'][f'{a}-{b}'] = [float(d0), *map(float, np.percentile(ds, [2.5, 97.5]))]

json.dump(R, open('/home/claude/bdc/paper/results.json', 'w'), indent=1, default=float)
print(json.dumps({k: R[k] for k in ['auc_diff', 'brier_diff', 'aggregation', 'full_test', 'full_test_auc_diff', 'br_single_values', 'br_single_nonmodal_outcomes']}, indent=1, default=float))
print(tab.round(4).to_string())
print(json.dumps(R['rounds'], indent=1))

# chair vs simple mean of the members' round-2 probabilities (ranking)
for tag, df in [('v1', v1), ('v1br', vb)]:
    s[f'{tag}_member_mean'] = df[['r2_sponsor_advocate', 'r2_credit_skeptic', 'r2_workout_specialist']].mean(axis=1).values
R['auc_diff']['v1_member_mean-llm_committee'] = boot(lambda t: L.auc(t.y, t['v1_member_mean']) - L.auc(t.y, t['llm_committee']))
R['auc_diff']['v1br_member_mean-br_committee'] = boot(lambda t: L.auc(t.y, t['v1br_member_mean']) - L.auc(t.y, t['br_committee']))
R['auc_diff']['world_model-v1_member_mean'] = boot(lambda t: L.auc(t.y, t['world_model']) - L.auc(t.y, t['v1_member_mean']))
json.dump(R, open('/home/claude/bdc/paper/results.json', 'w'), indent=1, default=float)
print({k: R['auc_diff'][k] for k in ['v1_member_mean-llm_committee', 'v1br_member_mean-br_committee', 'world_model-v1_member_mean']})
