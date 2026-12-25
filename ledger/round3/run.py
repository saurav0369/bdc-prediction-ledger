"""Ledger round 3, exactly as in ledger/prereg_round3.md. Run from the repository root:  python ledger/round3/run.py

The sealed file (part A) is written before parts B, C and D are computed.
Public outputs:  manifest.json, forecasts.enc.json, reanalysis.md, reanalysis.json, llm_cases.csv (all in ledger/round3/)
Private output:  the plaintext forecasts are written only to WORKDIR and are never committed.
"""
import hashlib, json, os, platform, time
import numpy as np, pandas as pd, sklearn
import common as C

HERE = C.HERE; work = C.R1C.work; PUB = os.path.join(C.ROOT, 'ledger', 'round2', 'public_key.pem')
T0 = time.time(); lg = lambda m: print(f'[{(time.time() - T0) / 60:5.1f} min] {m}', flush=True)
sha = lambda path: hashlib.sha256(open(path, 'rb').read()).hexdigest()
MIN_BDCS = int(os.environ.get('MIN_BDCS', 150))
LLMS = [('120B', 'openai__gpt-oss-120b'), ('20B', 'openai__gpt-oss-20b')]
SETUPS = [('single_br', 'single, base rate stated'), ('single', 'single, no base rate'), ('committee_br', 'committee, base rate stated')]


def seal(p0, t):
    n_q3 = int(p0[p0.quarter == C.ASOF].cik.nunique()); later = p0[p0.quarter > C.ASOF]
    known = set(later.borrower_key.dropna()); n_later = int(later.cik.nunique())
    lg(f'BDCs with {C.ASOF} data: {n_q3}; with later data: {n_later}')
    assert n_q3 >= MIN_BDCS, f'{C.ASOF} data is not complete'
    assert n_later <= 20, 'too many BDCs already have 2026Q4 data'
    tr = t[(t.qi < C.q(C.ASOF)) & t.event_1q.notna()]; te = t[t.qi == C.q(C.ASOF)]
    out = C.R2.fit_predict(tr, te); n_all = len(out)
    x = C.lender_marks(C.clean_rows(p0[p0.quarter == C.ASOF]))
    x['s'] = x.cik.astype(int).astype(str) + ':' + x.cost.round(0).astype('int64').astype(str) + ':' + x.fair_value.round(0).astype('int64').astype(str)
    out['lenders'] = out.borrower_key.map(x.sort_values('cik').groupby('borrower_key').s.agg(';'.join))
    out = out[~out.borrower_key.isin(known)].sort_values('borrower_key').reset_index(drop=True)
    assert out.lenders.notna().all() and out.borrower_key.is_unique
    plain = out.to_csv(index=False, float_format='%.6f', lineterminator='\n').encode()
    open(os.path.join(work, 'ledger_round3.csv'), 'wb').write(plain)
    enc = os.path.join(HERE, 'forecasts.enc.json'); json.dump(C.R1C.encrypt(plain, PUB), open(enc, 'w'))
    files = ['ledger/prereg_round3.md', *(f'ledger/round3/{f}' for f in ['common.py', 'companies.py', 'run.py', 'score.py']),
             'ledger/round2/common.py', 'ledger/round2/public_key.pem', 'ledger/round1c/forecast.py', 'src/baselines.py', 'src/bdc_audit.py']
    man = {'round': '3', 'sealed_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'as_of_quarter': C.ASOF,
           'predicts': 'deep markdown in 2026Q4 under the corrected label, debt only', 'rows': len(out),
           'companies_approx': len(set(C.company_ids(out.borrower_key))), 'rows_at_90_or_more': int((out.mark_mean >= 0.90).sum()),
           'dropped_outcome_already_public': n_all - len(out), 'bdcs_with_2026Q3_data': n_q3, 'bdcs_with_later_data': n_later,
           'train_rows': len(tr), 'train_events': int(tr.event_1q.sum()),
           'mean_prediction': {m: round(float(out[m].mean()), 6) for m in C.MODELS},
           'plaintext_sha256': hashlib.sha256(plain).hexdigest(), 'encrypted_file': 'forecasts.enc.json', 'encrypted_sha256': sha(enc),
           'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__, 'scikit-learn': sklearn.__version__},
           'code_sha256': {f: sha(os.path.join(C.ROOT, f)) for f in files}}
    json.dump(man, open(os.path.join(HERE, 'manifest.json'), 'w'), indent=1)
    lg(f"sealed {len(out):,} forecasts; plaintext sha256 {man['plaintext_sha256']}")


def holdout(df):
    tr, te = C.B.time_split(df, '2026Q1', horizon=1); te = te[te.quarter <= '2026Q2']
    d = C.R2.fit_predict(tr.dropna(subset=['event_1q']), te).assign(y=te.event_1q.values)
    return d, {'train_rows': int(tr.event_1q.notna().sum()), 'train_events': int(tr.event_1q.sum())}


def llm_answers(folder, setup):
    S = {}
    for line in open(os.path.join(C.ROOT, 'llm2', 'out', folder, f'{setup}.jsonl')):
        r = json.loads(line); f = r['final']
        if f.get('ok') and f.get('p1') is not None: S[r['case_id']] = float(f['p1'])
    return S


def main():
    p0 = C.R1C.load_panel(); lg('panel loaded'); names = sorted(p0.borrower_key.dropna().unique())
    p = p0[p0.quarter <= C.ASOF]; rows = C.clean_rows(p); t = C.borrower_table(rows)
    lg(f'corrected table: {len(t):,} name-quarters')
    seal(p0, t)                                                                            # A

    co = lambda d: C.by_company(d, names); R = {}
    new, meta = holdout(t); d = new.dropna(subset=['y']).copy()                             # B
    R['B'] = {k: C.R2.evaluate(co(x)) for k, x in {'both': d, '2026Q1': d[d.quarter == '2026Q1'], '2026Q2': d[d.quarter == '2026Q2']}.items()}
    R['B_meta'] = {**meta, 'eligible_rows': len(new), 'not_scored': int(new.y.isna().sum())}
    lg('B done')

    old, _ = holdout(C.B.borrower_quarters(p, event_source='markdown')); o = old.dropna(subset=['y']).copy()     # C
    R['C'] = {k: C.R2.evaluate(co(x)) for k, x in {'both': o, '2026Q1': o[o.quarter == '2026Q1'], '2026Q2': o[o.quarter == '2026Q2']}.items()}
    j = o.merge(d[['borrower_key', 'quarter', 'y']], on=['borrower_key', 'quarter'], suffixes=('_old', '_new'))
    R['labels'] = {'rows_with_both_labels': len(j), 'both_event': int(((j.y_old == 1) & (j.y_new == 1)).sum()),
                   'only_original': int(((j.y_old == 1) & (j.y_new == 0)).sum()), 'only_corrected': int(((j.y_old == 0) & (j.y_new == 1)).sum()),
                   'original_events_without_corrected_label': int(o.y.sum() - (j.y_old == 1).sum())}
    L = pd.read_csv(os.path.join(C.ROOT, 'llm2', 'labels.csv')).rename(columns={'y': 'y_old', 'current_mark': 'mark_rank'})
    L = L.merge(d[['borrower_key', 'quarter', 'y']].rename(columns={'y': 'y_new'}), on=['borrower_key', 'quarter'], how='left')
    for m, folder in LLMS:
        for s, _ in SETUPS: L[f'{m}|{s}'] = L.case_id.map(llm_answers(folder, s))
    L = co(L.assign(name=L.borrower_key)); L['agree'] = L.y_new.notna() & (L.y_new == L.y_old)
    R['cases'] = {'cases': len(L), 'companies': int(L.borrower_key.nunique()), 'event_companies': int(L[L.y_old == 1].borrower_key.nunique()),
                  'agree': int(L.agree.sum()), 'agree_events': int(L[L.agree].y_old.sum()), 'no_corrected_label': int(L.y_new.isna().sum()),
                  'events_not_confirmed': int(((L.y_old == 1) & (L.y_new == 0)).sum()), 'missed_events': int(((L.y_old == 0) & (L.y_new == 1)).sum())}
    for part, x in [('C_llm', L), ('D_llm', L[L.agree])]:                                   # C (cases) and D
        x = x.assign(y=x.y_old); R[part] = {f'{m}|{s}': C.gap(x, 'boosting', f'{m}|{s}') for m, _ in LLMS for s, _ in SETUPS}
        R[part]['current mark'] = C.gap(x, 'boosting', 'mark_rank'); h = x[x.healthy]
        R[part + '_healthy'] = {f'{m}|{s}': C.gap(h, 'boosting', f'{m}|{s}') for m, _ in LLMS for s, _ in SETUPS}
    L.rename(columns={'borrower_key': 'company'})[['case_id', 'name', 'company', 'quarter', 'y_old', 'y_new', 'agree']].to_csv(os.path.join(HERE, 'llm_cases.csv'), index=False)
    json.dump(R, open(os.path.join(HERE, 'reanalysis.json'), 'w'), indent=1)

    g = lambda v: f'{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]'; lab = dict(SETUPS); c = R['cases']; b = R['labels']
    T = ['# Round 3: re-analysis under the corrected label', '',
         'Rules: `ledger/prereg_round3.md`. Intervals resample companies, not names. **Not a blind test**: the corrected label was chosen after an audit of the first holdout. The blind test is the sealed 2026Q4 file.', '',
         '# B. Corrected label', '', f"{R['B_meta']['eligible_rows']:,} eligible name-quarters; {R['B_meta']['not_scored']:,} not scored (no lender in both quarters, or already below 70%).", '',
         C.R2.report(R['B']['both'], '2026Q1 and 2026Q2 pooled (bars apply, not blind)'), C.R2.report(R['B']['2026Q1'], '2026Q1 (no bar)', bars=False),
         C.R2.report(R['B']['2026Q2'], '2026Q2 (no bar)', bars=False),
         '## Where the two labels differ', '', f"Of {b['rows_with_both_labels']:,} name-quarters with both labels: {b['both_event']} events under both, {b['only_original']} only under the original label, {b['only_corrected']} only under the corrected one. "
         f"{b['original_events_without_corrected_label']} original events have no corrected label.", '',
         '# C. Original label with company-level intervals', '', C.R2.report(R['C']['both'], '2026Q1 and 2026Q2 pooled', bars=False),
         C.R2.report(R['C']['2026Q1'], '2026Q1', bars=False), C.R2.report(R['C']['2026Q2'], '2026Q2, all rows', bars=False)]
    for part, title in [('C_llm', f"## LLM cases, original label ({c['cases']} cases from {c['companies']} companies; the {int(L.y_old.sum())} events come from {c['event_companies']})"),
                        ('D_llm', f"# D. LLM cases where both labels agree ({c['agree']} cases, {c['agree_events']} events)")]:
        T += [title, '', '| Ranker | n (events) | Its AUC | Boosting | Boosting minus it [95% CI] | On marks of 90% or more: gap (events) |', '|---|---|---|---|---|---|']
        for k, v in R[part].items():
            n = k if '|' not in k else k.split('|')[0] + ' ' + lab[k.split('|')[1]]; hv = R[part + '_healthy'].get(k)
            other = [z for kk, z in v.items() if kk not in ('n', 'events', 'gap', 'boosting')][0]
            T.append(f"| {n} | {v['n']} ({v['events']}) | {other:.3f} | {v['boosting']:.3f} | {g(v['gap'])} | {g(hv['gap']) + ' (' + str(hv['events']) + ')' if hv else ''} |")
        T.append('')
    T.append(f"Cases dropped in D: {c['events_not_confirmed']} events the corrected label does not confirm, {c['missed_events']} it adds, {c['no_corrected_label']} without a corrected label. Per case: `llm_cases.csv`.")
    open(os.path.join(HERE, 'reanalysis.md'), 'w').write('\n'.join(T) + '\n'); lg('C and D done')


if __name__ == '__main__':
    main()
