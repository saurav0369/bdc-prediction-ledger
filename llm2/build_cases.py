"""Step 2, phase A: build the frozen LLM case set from the 2026 Debt A holdout.

Run from the repository root:  python llm2/build_cases.py
Writes llm2/cases.jsonl (case texts only, no labels), llm2/labels.csv and llm2/cases_meta.json.
Everything follows llm2/PREREGISTRATION.md; nothing here looks at any LLM output.
"""
import hashlib, json, os, subprocess, sys, time
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'src'), os.path.join(ROOT, 'llm2')]
import baselines as B, llm_run as L, committee as C, prompts_v2 as P

USER_AGENT = os.environ.get('SEC_USER_AGENT', 'Saurav Sharma sauravsharma0369@gmail.com')
N_NONEVENTS, SEED_SAMPLE, N_COMMITTEE_EACH, SEED_COMMITTEE = 304, 0, 60, 1
OUT = os.path.join(ROOT, 'llm2')
T0 = time.time(); lg = lambda m: print(f'[{(time.time() - T0) / 60:5.1f} min] {m}', flush=True)

work = os.environ.get('WORKDIR', '/tmp/llm2_work'); os.makedirs(work, exist_ok=True)
panel_path = os.path.join(work, 'bdc_data', 'panel.parquet')
if not os.path.exists(panel_path):
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'src', 'bdc_audit.py'), '--out', os.path.join(work, 'bdc_data'),
                        '--user-agent', USER_AGENT], capture_output=True, text=True, cwd=work)
    print(r.stderr[-800:]); assert r.returncode == 0, 'SEC download failed'
p = pd.read_parquet(panel_path); lg('panel loaded')

# Debt A filter, identical to notebooks 03 and 05
k = p.borrower_key.fillna('')
agg = k.str.match(r'^(total|sub total|debt investments|equity investments|warrant investments|affiliate investments|control investments|investment fund|non control non affiliate investments)') | k.str.contains('money market|cash and cash equivalents|structured finance securities')
p = p[~agg].copy(); k = p.borrower_key.fillna('')
eqtxt = p.investment.fillna('').str.contains(r'warrant|units|shares|common|preferred|equity|membership|partnership interest', case=False) | k.str.contains(r'warrant|units|shares|common stock|preferred|equity|partnership interest')
p = p[~p.inst_class.isin(['equity']) & ~eqtxt].copy()

df = B.borrower_quarters(p, event_source='markdown')
tr, te = B.time_split(df, '2026Q1', horizon=1)
out = te[['borrower_key', 'quarter', 'mark_mean', 'event_1q']].rename(columns={'event_1q': 'y'}).copy()
out['current_mark'] = -te.mark_mean.values
out['boosting'] = B.boosting(tr, te, 'event_1q')
out['base_rate_model'] = B.base_rate(tr, te, 'event_1q')
out = out.dropna(subset=['y']).reset_index(drop=True); out['y'] = out.y.astype(int)
lg(f'holdout: {len(out)} rows, {out.y.sum()} events')

trd = tr.dropna(subset=['event_1q']); BR = float(trd.event_1q.mean())
br_line = P.BASE_RATE_TEMPLATE.format(pct=f'{BR:.2%}', one_in=round(1 / BR))

ev = out[out.y == 1]; ne = out[out.y == 0].sample(N_NONEVENTS, random_state=SEED_SAMPLE)
s = pd.concat([ev, ne]).sample(frac=1, random_state=SEED_SAMPLE).reset_index(drop=True)
s['case_id'] = [f'c{i:03d}' for i in range(len(s))]
s['weight'] = np.where(s.y == 1, len(ev) / len(ev), (out.y == 0).sum() / N_NONEVENTS)
ce = s[s.y == 1].sample(min(N_COMMITTEE_EACH, len(ev)), random_state=SEED_COMMITTEE)
cn = s[s.y == 0].sample(N_COMMITTEE_EACH, random_state=SEED_COMMITTEE)
s['committee_subset'] = s.case_id.isin(set(ce.case_id) | set(cn.case_id))
s['healthy'] = s.mark_mean >= 0.90

cases = L.build_cases(p, s)
with open(os.path.join(OUT, 'cases.jsonl'), 'w') as f:
    for cid, c in zip(s.case_id, cases):
        text = C.format_case(c)
        f.write(json.dumps({'case_id': cid, 'text': text, 'text_br': text + '\n' + br_line}) + '\n')
s.to_csv(os.path.join(OUT, 'labels.csv'), index=False)
h = lambda fn: hashlib.sha256(open(os.path.join(OUT, fn), 'rb').read()).hexdigest()
meta = {'holdout_rows': len(out), 'holdout_events': int(out.y.sum()), 'sample': len(s), 'sample_events': int(s.y.sum()),
        'committee_subset': int(s.committee_subset.sum()), 'base_rate_train': BR, 'base_rate_line': br_line,
        'prompts_v2_sha256': h('prompts_v2.py'), 'cases_sha256': h('cases.jsonl'), 'labels_sha256': h('labels.csv'),
        'mean_case_chars': float(np.mean([len(C.format_case(c)) for c in cases]))}
json.dump(meta, open(os.path.join(OUT, 'cases_meta.json'), 'w'), indent=1); print(json.dumps(meta, indent=1)); lg('done')
