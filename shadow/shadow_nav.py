"""Shadow NAV tests S1 and S2, exactly as in shadow/PREREGISTRATION.md.

Run from the repository root:  python shadow/shadow_nav.py
Writes shadow/results.md, shadow/results.json and shadow/bdc_quarters.csv.
"""
import json, os, subprocess, sys, time
import numpy as np, pandas as pd
from scipy.stats import spearmanr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'src')]
import baselines as B

USER_AGENT = os.environ.get('SEC_USER_AGENT', 'Saurav Sharma sauravsharma0369@gmail.com')
NBOOT = int(os.environ.get('NBOOT', 2000)); OUT = os.path.join(ROOT, 'shadow')
T0 = time.time(); lg = lambda m: print(f'[{(time.time() - T0) / 60:5.1f} min] {m}', flush=True)

work = os.environ.get('WORKDIR', '/tmp/shadow_work'); os.makedirs(work, exist_ok=True)
panel_path = os.path.join(work, 'bdc_data', 'panel.parquet')
if not os.path.exists(panel_path):
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'src', 'bdc_audit.py'), '--out', os.path.join(work, 'bdc_data'),
                        '--user-agent', USER_AGENT], capture_output=True, text=True, cwd=work)
    print(r.stderr[-800:]); assert r.returncode == 0, 'SEC download failed'
p = pd.read_parquet(panel_path); lg('panel loaded')

# Debt A filter, identical to llm2/build_cases.py
k = p.borrower_key.fillna('')
agg = k.str.match(r'^(total|sub total|debt investments|equity investments|warrant investments|affiliate investments|control investments|investment fund|non control non affiliate investments)') | k.str.contains('money market|cash and cash equivalents|structured finance securities')
p = p[~agg].copy(); k = p.borrower_key.fillna('')
eqtxt = p.investment.fillna('').str.contains(r'warrant|units|shares|common|preferred|equity|membership|partnership interest', case=False) | k.str.contains(r'warrant|units|shares|common stock|preferred|equity|partnership interest')
p = p[~p.inst_class.isin(['equity']) & ~eqtxt].copy()

df = B.borrower_quarters(p, event_source='markdown')
tr, te = B.time_split(df, '2026Q1', horizon=1)
te = te.dropna(subset=['event_1q']).copy()
te['p'] = B.boosting(tr, te, 'event_1q'); te['cur'] = -te.mark_mean
lg(f'test borrower-quarters: {len(te)}, events {int(te.event_1q.sum())}')

# E[drop | event] from training events only
nxt = (p.dropna(subset=['fv_to_cost']).assign(m=lambda d: d.fv_to_cost.clip(0, 1.5)).groupby(['borrower_key', 'quarter', 'cik']).m.mean()
       .groupby(['borrower_key', 'quarter']).mean().rename('mark_mean').reset_index())  # all borrowers, incl. below 0.70
nxt['quarter'] = (pd.PeriodIndex(nxt.quarter, freq='Q') - 1).astype(str)
trd = tr[tr.event_1q == 1].merge(nxt.rename(columns={'mark_mean': 'm_next'}), on=['borrower_key', 'quarter'])
E_DROP = float((trd.mark_mean - trd.m_next).mean()); lg(f'E[drop|event] = {E_DROP:.3f} from {len(trd)} training events')

# holdings: BDC x borrower x quarter, tranches summed
h = p[p.cost > 0].groupby(['cik', 'borrower_key', 'quarter'], as_index=False)[['fair_value', 'cost']].sum()
h['m'] = (h.fair_value / h.cost).clip(0, 1.5)
h1 = h[['cik', 'borrower_key', 'quarter', 'm']].copy(); h1['quarter'] = (pd.PeriodIndex(h1.quarter, freq='Q') - 1).astype(str)
H = h.merge(h1.rename(columns={'m': 'm1'}), on=['cik', 'borrower_key', 'quarter'])
H = H.merge(te[['borrower_key', 'quarter', 'p', 'cur', 'event_1q']], on=['borrower_key', 'quarter'])
H['F'] = H.cost * H.m; H['drop_usd'] = H.cost * (H.m - H.m1).clip(lower=0); H['net_usd'] = H.cost * (H.m - H.m1)
lg(f'continuing holdings in test: {len(H)}, total markdown $ {H.drop_usd.sum():,.0f}')

# S1: dollar capture by borrower-quarter
bq = H.groupby(['borrower_key', 'quarter'], as_index=False).agg(drop_usd=('drop_usd', 'sum'))
bq = bq.merge(te[['borrower_key', 'quarter', 'p', 'cur']], on=['borrower_key', 'quarter'], how='right').fillna({'drop_usd': 0})

def capture(d, score, k):
    n = max(1, int(round(len(d) * k / 100))); tot = d.drop_usd.sum()
    return float(d.nlargest(n, score).drop_usd.sum() / tot) if tot > 0 else np.nan

rng = np.random.default_rng(0); bks = bq.borrower_key.unique(); grp = {b: i for b, i in bq.groupby('borrower_key').groups.items()}
S1 = {}
for kk in (1, 5, 10):
    S1[kk] = {'boosting': capture(bq, 'p', kk), 'current_mark': capture(bq, 'cur', kk)}
diffs = []
for _ in range(NBOOT):
    idx = np.concatenate([grp[b] for b in rng.choice(bks, len(bks))]); d = bq.loc[idx]
    diffs.append(capture(d, 'p', 5) - capture(d, 'cur', 5))
lo, hi = np.nanpercentile(diffs, [2.5, 97.5]); d5 = S1[5]['boosting'] - S1[5]['current_mark']
S1['diff5'] = [d5, float(lo), float(hi)]; S1['pass'] = bool(lo > 0); lg(f'S1 {S1}')

# S2: BDC-level shadow NAV
H['pred_usd'] = H.cost * H.p * E_DROP; H['under90'] = H.cost * (H.m < 0.90)
g = H.groupby(['cik', 'quarter']).agg(n=('m', 'size'), F=('F', 'sum'), pred=('pred_usd', 'sum'), net=('net_usd', 'sum'),
                                      under90=('under90', 'sum'), cost=('cost', 'sum')).reset_index()
g = g[g.n >= 20].copy()
g['pred_pct'] = g.pred / g.F * 100; g['real_pct'] = g.net / g.F * 100; g['naive'] = g.under90 / g.cost
names = p.drop_duplicates('cik').set_index('cik')['name']; g['bdc'] = g.cik.map(names)
rho = lambda d, c: spearmanr(d[c], d.real_pct).correlation
ciks = g.cik.unique(); gi = {c: i for c, i in g.groupby('cik').groups.items()}; bs, bn, bd = [], [], []
for _ in range(NBOOT):
    d = g.loc[np.concatenate([gi[c] for c in rng.choice(ciks, len(ciks))])]
    a, b = rho(d, 'pred_pct'), rho(d, 'naive'); bs.append(a); bn.append(b); bd.append(a - b)
r0, rn = rho(g, 'pred_pct'), rho(g, 'naive')
pc = lambda x: [float(v) for v in np.nanpercentile(x, [2.5, 97.5])]
S2 = {'bdc_quarters': int(len(g)), 'bdcs': int(len(ciks)), 'E_drop': E_DROP,
      'spearman': [float(r0), *pc(bs)], 'naive_spearman': [float(rn), *pc(bn)], 'diff_vs_naive': [float(r0 - rn), *pc(bd)]}
S2['pass'] = bool(r0 >= 0.30 and S2['spearman'][1] > 0); lg(f'S2 {S2}')

g.sort_values('pred_pct', ascending=False).to_csv(os.path.join(OUT, 'bdc_quarters.csv'), index=False)
json.dump({'S1': S1, 'S2': S2, 'holdings': int(len(H)), 'markdown_usd': float(H.drop_usd.sum())}, open(os.path.join(OUT, 'results.json'), 'w'), indent=1)
f = lambda v: f'{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]'
L = ['# Shadow NAV results (S1, S2)', '', 'Pre-registered in `shadow/PREREGISTRATION.md`.', '',
     f'Continuing debt holdings in the 2026 test quarters: {len(H):,}; realized markdown dollars: ${H.drop_usd.sum():,.0f}.', '',
     '## S1: share of next-quarter markdown dollars in the top-ranked loans', '', '| top % of borrower-quarters | boosting | current mark |', '|---|---|---|',
     *[f'| {kk}% | {S1[kk]["boosting"]:.1%} | {S1[kk]["current_mark"]:.1%} |' for kk in (1, 5, 10)], '',
     f'- Boosting minus current mark at 5%: {f(S1["diff5"])}. **{"PASS" if S1["pass"] else "FAIL"}**', '',
     '## S2: BDC-level predicted vs realized debt-portfolio markdown', '',
     f'- {S2["bdc_quarters"]} BDC-quarters from {S2["bdcs"]} BDCs (at least 20 continuing debt holdings); E[drop | event] = {E_DROP:.3f}',
     f'- Spearman, shadow NAV forecast vs realized: {f(S2["spearman"])}. **{"PASS" if S2["pass"] else "FAIL"}**',
     f'- Naive predictor (cost share marked below 0.90): {f(S2["naive_spearman"])}; difference {f(S2["diff_vs_naive"])} (no bar)']
open(os.path.join(OUT, 'results.md'), 'w').write('\n'.join(L)); print('\n'.join(L)); lg('done')
