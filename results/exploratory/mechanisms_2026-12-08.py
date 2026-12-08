"""Exploratory, post hoc (not pre-registered) analyses of step 2 LLM outputs, 2026-12-08. Committee records are restricted to the 120-case step 2 subset; no step 2b case is used. Run from the repo root."""
import json, re, numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
L = pd.read_csv('llm2/labels.csv').set_index('case_id')
sub = L[L.committee_subset].index
M = {'120B':'openai__gpt-oss-120b','20B':'openai__gpt-oss-20b'}
def auc(y,s):
    y=np.asarray(y);s=np.asarray(s,float);n1=y.sum();n0=len(y)-n1;r=rankdata(s);return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
def tie_rate(y,s):
    y=np.asarray(y);s=np.asarray(s,float);a=s[y==1];b=s[y==0]
    return np.mean(a[:,None]==b[None,:])
def load(m,s,key='p1'):
    out={}
    for l in open(f'llm2/out/{M[m]}/{s}.jsonl'):
        r=json.loads(l)
        if s=='committee_br' and r['case_id'] not in sub: continue   # only the 120-case step-2 subset
        out[r['case_id']]=r
    return out
cases={json.loads(l)['case_id']:json.loads(l)['text'] for l in open('llm2/cases.jsonl')}
cp=pd.Series({k:float(m.group(1)) if (m:=re.search(r'Interest: ([\d.]+)%',t)) else np.nan for k,t in cases.items()})
L['coupon']=cp
print('coupon parsed for',L.coupon.notna().sum(),'of 400')
br=0.009095719216911487
for m in M:
    print(f'\n===== {m} =====')
    S={}
    for s in ['single_br','single']:
        d=load(m,s); S[s]=pd.Series({k:v['final']['p1'] for k,v in d.items() if v['final'].get('ok')})
    C=load(m,'committee_br')
    fin=pd.Series({k:v['final']['p1'] for k,v in C.items() if v['final'].get('ok')})
    def mean_round(rk):
        return pd.Series({k:np.mean([x['p1'] for x in v[rk].values() if x.get('ok') and x.get('p1') is not None]) for k,v in C.items()})
    def med_round(rk):
        return pd.Series({k:np.median([x['p1'] for x in v[rk].values() if x.get('ok') and x.get('p1') is not None]) for k,v in C.items()})
    r1m=mean_round('r1'); r2m=mean_round('r2'); r1med=med_round('r1')
    personas=list(next(iter(C.values()))['r1'].keys())
    idx=fin.index.intersection(r1m.index); y=L.loc[idx,'y']
    print('Committee subset n',len(idx),'events',int(y.sum()))
    rows=[('single_br (same 120)',S['single_br'].reindex(idx)),('single no-BR (same 120)',S['single'].reindex(idx)),
          ('round-1 mean of 3 personas (no debate)',r1m[idx]),('round-1 median',r1med[idx]),('round-2 mean (after debate)',r2m[idx]),('chair final',fin[idx])]
    for p in personas:
        rows.append((f'  r1 {p}',pd.Series({k:C[k]['r1'][p]['p1'] for k in idx})))
        rows.append((f'  r2 {p}',pd.Series({k:C[k]['r2'][p]['p1'] for k in idx})))
    rows.append(('boosting',L.loc[idx,'boosting'])); rows.append(('current mark',L.loc[idx,'current_mark']))
    for n,s in rows:
        ok=s.notna(); print(f'{n:42s} AUC {auc(y[ok],s[ok]):.3f}  unique {s[ok].nunique():3d}  tie-rate {tie_rate(y[ok],s[ok]):.2f}')
    # anchoring & ties on full 400
    print('\nFull 400:')
    for s in ['single_br','single']:
        p=S[s]; yy=L.loc[p.index,'y']
        near=np.mean(np.abs(p-br)<=0.0015); mode=p.value_counts().index[0]; modesh=p.value_counts().iloc[0]/len(p)
        w=L.loc[p.index,'weight']; mp=np.sum(w*p)/np.sum(w); my=np.sum(w*yy)/np.sum(w)
        print(f'{s:10s} AUC {auc(yy,p):.3f} unique {p.nunique():3d} tie-rate {tie_rate(yy,p):.2f} share within 0.15pt of stated base rate {near:.2f} mode {mode} ({modesh:.0%}) weighted mean p {mp:.4f} vs realised {my:.4f}')
        print(f'           Spearman with current mark (risk dir) {spearmanr(p,L.loc[p.index,"current_mark"]).statistic:.2f}; with boosting {spearmanr(p,L.loc[p.index,"boosting"]).statistic:.2f}; with coupon {spearmanr(p,L.loc[p.index,"coupon"],nan_policy="omit").statistic:.2f}')
    # healthy loans: what signal exists
    h=L.healthy
    print('\nHealthy (mark>=0.90): events',int(L[h].y.sum()),'of',int(h.sum()))
    hh=L[h & L.coupon.notna()]
    print(f'  coupon AUC {auc(hh.y,hh.coupon):.3f} (n={len(hh)}, events {int(hh.y.sum())}); boosting AUC {auc(L[h].y,L[h].boosting):.3f}; current mark AUC {auc(L[h].y,L[h].current_mark):.3f}')
    for s in ['single_br','single']:
        p=S[s].reindex(hh.index)
        print(f'  {s}: AUC healthy {auc(hh.y[p.notna()],p.dropna()):.3f}; Spearman(LLM, coupon) healthy {spearmanr(p,hh.coupon,nan_policy="omit").statistic:.2f}; Spearman(boosting, coupon) healthy {spearmanr(hh.boosting,hh.coupon).statistic:.2f}')
import json, re, numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
L = pd.read_csv('llm2/labels.csv').set_index('case_id')
def auc(y,s):
    y=np.asarray(y);s=np.asarray(s,float);ok=~np.isnan(s);y=y[ok];s=s[ok];n1=y.sum();n0=len(y)-n1;r=rankdata(s);return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
F={}
for l in open('llm2/cases.jsonl'):
    c=json.loads(l); t=c['text']; rows=[]
    for line in t.split('\n'):
        if line.startswith('- ') and '%' in line:
            pts=[(q,float(v)) for q,v in re.findall(r'(\d{4}Q\d): ([\d.]+)%',line)]
            if pts: rows.append(pts)
    last=[r[-1][1] for r in rows]; prev=[r[-2][1] for r in rows if len(r)>=2]
    hist=[v for r in rows for _,v in r]
    d=dict(n_lenders=len(rows), last_min=min(last), last_max=max(last), gap=max(last)-min(last),
           chg=np.mean([r[-1][1]-r[-2][1] for r in rows if len(r)>=2]) if prev else np.nan,
           drop_from_peak=np.mean([max(v for _,v in r)-r[-1][1] for r in rows]),
           any_below_99=float(min(last)<99), n_quarters=max(len(r) for r in rows),
           coupon=float(m.group(1)) if (m:=re.search(r'Interest: ([\d.]+)%',t)) else np.nan,
           pik=float('PIK' in t or 'paid in kind' in t.lower()),
           maturity_reported=float('Maturity: not reported' not in t), industry_reported=float('Industry: not reported' not in t))
    F[c['case_id']]=d
F=pd.DataFrame(F).T.astype(float); D=L.join(F)
h=D[D.healthy]; print('healthy n',len(h),'events',int(h.y.sum()))
print('Single-feature AUC inside healthy loans (risk direction chosen so >0.5 means the feature flags risk):')
for c,sgn in [('gap',1),('chg',-1),('drop_from_peak',1),('last_min',-1),('n_lenders',1),('coupon',1),('pik',1),('n_quarters',-1),('any_below_99',1),('maturity_reported',-1),('industry_reported',-1)]:
    print(f'  {c:18s} {auc(h.y, sgn*h[c]):.3f}   events mean {h[h.y==1][c].mean():.2f} vs non-events {h[h.y==0][c].mean():.2f}')
for m,p in [('120B','openai__gpt-oss-120b'),('20B','openai__gpt-oss-20b')]:
    s=pd.Series({json.loads(l)['case_id']:json.loads(l)['final'].get('p1') for l in open(f'llm2/out/{p}/single.jsonl')}).astype(float)
    hh=h.join(s.rename('llm'))
    print(m,'single: Spearman in healthy with gap %.2f, drop_from_peak %.2f, chg %.2f, n_lenders %.2f, coupon %.2f; boosting with gap %.2f, drop %.2f, n_lenders %.2f'%(
        spearmanr(hh.llm,hh.gap,nan_policy='omit').statistic, spearmanr(hh.llm,hh.drop_from_peak,nan_policy='omit').statistic,
        spearmanr(hh.llm,-hh.chg,nan_policy='omit').statistic, spearmanr(hh.llm,hh.n_lenders,nan_policy='omit').statistic,
        spearmanr(hh.llm,hh.coupon,nan_policy='omit').statistic, spearmanr(hh.boosting,hh.gap).statistic,
        spearmanr(hh.boosting,hh.drop_from_peak).statistic, spearmanr(hh.boosting,hh.n_lenders).statistic))
    # what share of healthy events did LLM give its modal (lowest-tier) answer?
    ev=hh[hh.y==1]; print('   healthy events: LLM p1 values', ev.llm.value_counts().to_dict(), '| healthy non-events modal', hh[hh.y==0].llm.value_counts().head(3).to_dict())
# reasons text in healthy events
for m,p in [('120B','openai__gpt-oss-120b')]:
    R={json.loads(l)['case_id']:json.loads(l)['final'].get('reason','') for l in open(f'llm2/out/{p}/single.jsonl')}
    ev=h[h.y==1].index
    kw={'stable/steady':r'stabl|steady|consistent','100%/par':r'100%|at par|par\b|full value','sector/industry':r'sector|industry','maturity':r'maturit','coupon/rate/spread':r'coupon|interest|spread|rate\b|benchmark','lender disagreement':r'diverg|disagree|differ|dispersion|gap|split','decline/drop':r'declin|drop|fell|down|lower','PIK':r'pik|paid in kind'}
    for name,rx in kw.items():
        a=np.mean([bool(re.search(rx,R[k],re.I)) for k in ev]); b=np.mean([bool(re.search(rx,R[k],re.I)) for k in h[h.y==0].index])
        print(f'  reason mentions {name:20s} healthy events {a:.0%}  healthy non-events {b:.0%}')
    print('  sample reasons for healthy events (120B single):')
    for k in list(ev)[:6]: print('   -',R[k][:160])
