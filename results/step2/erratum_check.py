"""Erratum check for results/step2/results.md (2026-12-08): recomputes Brier scores on the 120-case committee subset with weights that make the subset represent the full holdout (events 96/60, non-events 11,097/60), and decomposes the committee AUC. Uses only the 120-case step 2 subset. Run from the repo root."""
import json, re, numpy as np, pandas as pd
from scipy.stats import rankdata
L = pd.read_csv('llm2/labels.csv').set_index('case_id'); sub=L[L.committee_subset].index
M = {'120B':'openai__gpt-oss-120b','20B':'openai__gpt-oss-20b'}
def auc(y,s):
    y=np.asarray(y);s=np.asarray(s,float);n1=y.sum();n0=len(y)-n1;r=rankdata(s);return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
def boot(df,stat,B=2000):
    rng=np.random.default_rng(0);pos={c:i for i,c in enumerate(df.index)};gi=[np.array([pos[c] for c in g.index]) for _,g in df.groupby('borrower_key')]
    v=[stat(df.iloc[np.concatenate([gi[i] for i in rng.integers(0,len(gi),len(gi))])]) for _ in range(B)]
    v=[x for x in v if np.isfinite(x)];return stat(df),*np.percentile(v,[2.5,97.5])
f=lambda t:f'{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]'; f4=lambda t:f'{t[0]:+.4f} [{t[1]:+.4f}, {t[2]:+.4f}]'
N1=int(L.y.sum()); N0=float(L[L.y==0].weight.sum()); print('population events',N1,'non-events',round(N0))
for m in M:
    C={};S={}
    for l in open(f'llm2/out/{M[m]}/committee_br.jsonl'):
        r=json.loads(l)
        if r['case_id'] in sub: C[r['case_id']]=r
    for s in ['single_br','single']:
        S[s]={json.loads(l)['case_id']:json.loads(l)['final'] for l in open(f'llm2/out/{M[m]}/{s}.jsonl')}
    d=L.loc[[k for k in C if C[k]['final'].get('ok')]].copy()
    d['chair']=[C[k]['final']['p1'] for k in d.index]
    d['r1']=[np.mean([x['p1'] for x in C[k]['r1'].values() if x.get('ok')]) for k in d.index]
    d['r2']=[np.mean([x['p1'] for x in C[k]['r2'].values() if x.get('ok')]) for k in d.index]
    d['sbr']=[S['single_br'][k]['p1'] for k in d.index]; d['s']=[S['single'][k].get('p1',np.nan) for k in d.index]
    d=d.dropna(subset=['s'])
    # correct subset weights: subset events represent all 96 events; subset non-events represent all non-events
    ne=d.y.sum(); nn=(1-d.y).sum(); d['w']=np.where(d.y==1,N1/ne,N0/nn)
    br=lambda x,c,w: np.sum(x[w]*(x.y-x[c])**2)/np.sum(x[w])
    print(f'\n== {m} committee subset (n={len(d)}) ==')
    print(' AUC r1-mean minus chair      ',f(boot(d,lambda x:auc(x.y,x.r1)-auc(x.y,x.chair))))
    print(' AUC r2-mean minus r1-mean    ',f(boot(d,lambda x:auc(x.y,x.r2)-auc(x.y,x.r1))))
    print(' AUC r1-mean minus single noBR',f(boot(d,lambda x:auc(x.y,x.r1)-auc(x.y,x.s))))
    print(' AUC chair minus single noBR  ',f(boot(d,lambda x:auc(x.y,x.chair)-auc(x.y,x.s))))
    for c in ['chair','sbr','s','r1']:
        print(f' Brier {c:5s} reported weights {br(d,c,"weight"):.4f} | corrected weights {br(d,c,"w"):.4f}')
    print(f' Brier base rate reported {br(d,"base_rate_model","weight"):.4f} | corrected {br(d,"base_rate_model","w"):.4f}')
    print(' H2 committee minus base rate, CORRECTED weights', f4(boot(d,lambda x:br(x,'chair','w')-br(x,'base_rate_model','w'))))
    print(' committee minus single_br Brier, corrected', f4(boot(d,lambda x:br(x,'chair','w')-br(x,'sbr','w'))))
    wm=lambda c: np.sum(d.w*d[c])/np.sum(d.w)
    print(f' weighted mean p: chair {wm("chair"):.4f}, single_br {wm("sbr"):.4f}, single {wm("s"):.4f}; population rate {N1/(N1+N0):.4f}')
