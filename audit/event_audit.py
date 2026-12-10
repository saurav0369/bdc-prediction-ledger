"""Event audit: are the 2026 holdout deep-markdown events real markdowns?

Run from the repository root, after building the panel with src/bdc_audit.py:
    python audit/event_audit.py --panel PATH/TO/panel.parquet --out results/audit

For every holdout event (Debt A, deep-markdown label, train to 2025Q3, test 2026Q1-Q2,
exactly as in llm2/build_cases.py) it looks at the raw holding rows behind the label in
quarters t and t+1 and asks whether the same holdings, held by the same lenders, were
really marked down, or whether the label moved because rows came and went.

Two separate judgements per event.

1. Mark test (did the same holdings really fall?), applied in this order:
  genuine      holdings present in both quarters (same lender, same instrument),
               cost-weighted, meet the label rule: mark >= 0.70 at t, < 0.70 at t+1,
               drop >= 0.10
  genuine_lender  same test on lenders present in both quarters (cost-weighted over each
               lender's rows); holdings could not be matched one-to-one but the same lenders
               marked down
  partial      matched holdings or lenders fell by >= 0.05 but do not meet the full rule
  composition  matched holdings/lenders fell by < 0.05 (or none matched) and the set of
               rows or lenders changed between t and t+1: the label moved because of mix
  weighting    no change in rows or lenders, but the equal-weighted mean meets the rule
               while the cost-weighted mean does not
  unclear      anything else

2. Name quality of the borrower key:
  non_company  a CLO or structured-finance tranche, portfolio total, cash or money-market
               line: not an operating borrower (regex NONCOMPANY)
  garbled      a real company name mixed with portfolio headings, industry text, instrument
               text or an XBRL "member" suffix (regex GARBLED); the same company can then
               appear under several keys
  clean        neither

Revision note (2026-12-10). The first version of this script put a single "junk_key"
category ahead of the mark test. Its first output showed that most junk-key events were
real companies with garbled names whose holdings had in fact been marked down, so the two
judgements were separated as above. This change was made after seeing that output.

This is an audit of labels. It does not change the pipeline, the sealed ledger or any
pre-registered result. The rescoring at the end is exploratory.
"""
import argparse, json, os, re, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import baselines as B  # noqa: E402

LEVEL, DROP = B.MD_LEVEL, B.MD_DROP

NONCOMPANY = re.compile(
    r'collateralized loan|\bclo\b|structured (finance|note|subordinated)|money market|cash and cash'
    r'|^(total|sub total|subtotal)\b'
)
GARBLED = re.compile(
    r'^(debt investments|equity investments|warrant investments|affiliate investments|'
    r'control investments|investment fund|investments?\b|investmentsnon|'
    r'non ?control(led)? non ?affiliat(e|ed)|non affiliated|controlled|affiliated|'
    r'first lien|second lien|senior secured|unitranche|one stop|portfolio|aerospace defense)'
    r'|\bmember\b|investment type|non affiliated issuer|non controlled|first lien|second lien'
    r'|senior secured|term loan|revolving loan|interest non affiliated'
)


def name_quality(key):
    return 'non_company' if NONCOMPANY.search(key) else ('garbled' if GARBLED.search(key) else 'clean')


def norm_inv(s):
    """Instrument identifier with numbers removed, so rate resets and date text do not
    break the match between quarters."""
    s = str(s).lower()
    s = re.sub(r'\d+(\.\d+)?', ' ', s)
    s = re.sub(r'[^a-z ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def debt_a(p):
    """Debt A filter, identical to llm2/build_cases.py and notebooks 03 and 05."""
    k = p.borrower_key.fillna('')
    agg = k.str.match(r'^(total|sub total|debt investments|equity investments|warrant investments|affiliate investments|control investments|investment fund|non control non affiliate investments)') | k.str.contains('money market|cash and cash equivalents|structured finance securities')
    p = p[~agg].copy(); k = p.borrower_key.fillna('')
    eqtxt = p.investment.fillna('').str.contains(r'warrant|units|shares|common|preferred|equity|membership|partnership interest', case=False) | k.str.contains(r'warrant|units|shares|common stock|preferred|equity|partnership interest')
    return p[~p.inst_class.isin(['equity']) & ~eqtxt].copy()


def cw(d):
    c = d['cost'].clip(lower=0)
    return float((d['r'] * c).sum() / c.sum()) if c.sum() > 0 else np.nan


def meets(m0, m1):
    return bool(np.isfinite(m0) and np.isfinite(m1) and m0 >= LEVEL and m1 < LEVEL and m0 - m1 >= DROP)


def audit_event(key, q0, q1, rows):
    d0, d1 = rows[rows.quarter == q0], rows[rows.quarter == q1]
    out = {'borrower_key': key, 'quarter': q0, 'next_quarter': q1,
           'rows_t': len(d0), 'rows_t1': len(d1),
           'mean_t': d0.r.mean(), 'mean_t1': d1.r.mean(),
           'cw_t': cw(d0), 'cw_t1': cw(d1)}
    l0, l1 = set(d0.cik), set(d1.cik)
    out.update(lenders_t=len(l0), lenders_t1=len(l1), lenders_both=len(l0 & l1),
               lenders_set_changed=l0 != l1)
    h0 = d0.groupby(['cik', 'inv_n']).apply(lambda g: pd.Series({'c': g.cost.sum(), 'm': cw(g)}), include_groups=False)
    h1 = d1.groupby(['cik', 'inv_n']).apply(lambda g: pd.Series({'c': g.cost.sum(), 'm': cw(g)}), include_groups=False)
    both = h0.index.intersection(h1.index)
    out['holdings_t'], out['holdings_t1'], out['holdings_both'] = len(h0), len(h1), len(both)
    out['rows_set_changed'] = set(h0.index) != set(h1.index)
    if len(both):
        w = h0.loc[both, 'c'].clip(lower=0)
        w = w if w.sum() > 0 else pd.Series(1.0, index=both)
        out['matched_t'] = float((h0.loc[both, 'm'] * w).sum() / w.sum())
        out['matched_t1'] = float((h1.loc[both, 'm'] * w).sum() / w.sum())
    else:
        out['matched_t'] = out['matched_t1'] = np.nan
    lb = sorted(l0 & l1)
    if lb:
        a, b = d0[d0.cik.isin(lb)], d1[d1.cik.isin(lb)]
        out['lender_t'], out['lender_t1'] = cw(a), cw(b)
    else:
        out['lender_t'] = out['lender_t1'] = np.nan
    new = d1[~d1.set_index(['cik', 'inv_n']).index.isin(h0.index)]
    out['new_rows_t1'] = len(new)
    out['new_rows_mean_mark'] = new.r.mean() if len(new) else np.nan
    tot1 = d1.cost.clip(lower=0).sum()
    out['tiny_cost_low_mark_rows_t1'] = int(((d1.cost < 0.01 * tot1) & (d1.r < LEVEL)).sum()) if tot1 > 0 else 0
    out['clipped_rows'] = int(((rows.raw <= 0) | (rows.raw >= 1.5)).sum())
    names = rows['issuer'] if 'issuer' in rows else rows['investment']
    out['distinct_names'] = names.fillna(rows['investment']).map(lambda s: norm_inv(s)[:25]).nunique()
    out['name_quality'] = name_quality(key)

    if meets(out['matched_t'], out['matched_t1']):
        cat = 'genuine'
    elif meets(out['lender_t'], out['lender_t1']):
        cat = 'genuine_lender'
    else:
        drops = [x - y for x, y in ((out['matched_t'], out['matched_t1']), (out['lender_t'], out['lender_t1']))
                 if np.isfinite(x) and np.isfinite(y)]
        if drops and max(drops) >= 0.05:
            cat = 'partial'
        elif out['rows_set_changed'] or out['lenders_set_changed']:
            cat = 'composition'
        elif meets(out['mean_t'], out['mean_t1']) and not meets(out['cw_t'], out['cw_t1']):
            cat = 'weighting'
        else:
            cat = 'unclear'
    out['category'] = cat
    return out


def auc(y, s):
    from scipy.stats import rankdata
    y = np.asarray(y); s = np.asarray(s, float)
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(s)
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--panel', required=True)
    ap.add_argument('--out', default=os.path.join(ROOT, 'results', 'audit'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    p = debt_a(pd.read_parquet(a.panel))
    df = B.borrower_quarters(p, event_source='markdown')
    tr, te = B.time_split(df, '2026Q1', horizon=1)
    te = te.dropna(subset=['event_1q'])
    ev = te[te.event_1q == 1][['borrower_key', 'quarter', 'mark_mean']]
    print(f'holdout rows {len(te)}, events {len(ev)}')

    labels = pd.read_csv(os.path.join(ROOT, 'llm2', 'labels.csv'))
    lab_ev = set(map(tuple, labels.loc[labels.y == 1, ['borrower_key', 'quarter']].values))
    rebuilt = set(map(tuple, ev[['borrower_key', 'quarter']].values))
    sanity = {'events_rebuilt': len(rebuilt), 'events_in_labels_csv': len(lab_ev),
              'overlap': len(rebuilt & lab_ev)}
    print('sanity vs llm2/labels.csv:', sanity)

    q = p.dropna(subset=['borrower_key', 'quarter', 'fv_to_cost']).copy()
    q['raw'] = q.fv_to_cost
    q['r'] = q.fv_to_cost.clip(0, 1.5)
    q['inv_n'] = q.investment.map(norm_inv) + '|' + q.inst_class.astype(str)
    q = q[q.borrower_key.isin(ev.borrower_key)]

    recs, detail = [], []
    for key, q0 in ev[['borrower_key', 'quarter']].itertuples(index=False):
        q1 = str(pd.Period(q0, freq='Q') + 1)
        rows = q[(q.borrower_key == key) & q.quarter.isin([q0, q1])]
        recs.append(audit_event(key, q0, q1, rows))
        cols = [c for c in ['quarter', 'name', 'cik', 'investment', 'issuer', 'inst_class',
                            'cost', 'fair_value', 'raw'] if c in rows.columns]
        detail.append(rows[cols].assign(event_key=key, event_quarter=q0))
    A = pd.DataFrame(recs)
    A.to_csv(os.path.join(a.out, 'events_audit.csv'), index=False)
    pd.concat(detail).sort_values(['event_key', 'quarter', 'name']).to_csv(
        os.path.join(a.out, 'events_rows.csv'), index=False)

    counts = A.category.value_counts()
    real = A.category.isin(['genuine', 'genuine_lender'])
    usable = real & (A.name_quality != 'non_company')
    cross = pd.crosstab(A.name_quality, A.category, margins=True, margins_name='all')

    # Name quality across the whole holdout, events and non-events.
    nq = te.borrower_key.map(name_quality)
    name_rates = {'holdout_rows': int(len(te))}
    for k in ('clean', 'garbled', 'non_company'):
        m = nq == k
        name_rates[f'{k}_rows'] = int(m.sum())
        name_rates[f'{k}_share'] = float(m.mean())
        name_rates[f'{k}_event_rate'] = float(te.loc[m, 'event_1q'].mean()) if m.any() else float('nan')

    # Exploratory rescoring of existing outputs on the 400-case sample: events that the
    # audit calls real against all non-events, non-company keys dropped. No new LLM calls.
    L = labels.merge(A[['borrower_key', 'quarter', 'category']], on=['borrower_key', 'quarter'], how='left')
    L['nq'] = L.borrower_key.map(name_quality)
    keep = (L.nq != 'non_company') & (((L.y == 1) & L.category.isin(['genuine', 'genuine_lender'])) | (L.y == 0))
    S = L[keep].set_index('case_id')
    rescore = {'n_events': int(S.y.sum()), 'n_nonevents': int((S.y == 0).sum()),
               'auc_boosting_original_400': auc(labels.y, labels.boosting),
               'auc_current_mark_original_400': auc(labels.y, labels.current_mark),
               'auc_boosting': auc(S.y, S.boosting), 'auc_current_mark': auc(S.y, S.current_mark)}
    H = S[S.healthy]
    rescore.update(healthy_events=int(H.y.sum()), auc_boosting_healthy=auc(H.y, H.boosting),
                   auc_current_mark_healthy=auc(H.y, H.current_mark))
    for m, d in {'120B': 'openai__gpt-oss-120b', '20B': 'openai__gpt-oss-20b'}.items():
        for setup in ('single', 'single_br'):
            fn = os.path.join(ROOT, 'llm2', 'out', d, f'{setup}.jsonl')
            if not os.path.exists(fn):
                continue
            pr = {}
            for line in open(fn):
                r = json.loads(line)
                if r['final'].get('ok') and r['final'].get('p1') is not None:
                    pr[r['case_id']] = float(r['final']['p1'])
            s = pd.Series(pr).reindex(S.index)
            ok = s.notna()
            rescore[f'auc_{m}_{setup}'] = auc(S.y[ok], s[ok])
            hk = ok & S.healthy
            rescore[f'auc_{m}_{setup}_healthy'] = auc(S.y[hk], s[hk])

    # Borrower-clustered bootstrap (2,000 draws, seed 0) for boosting minus each other ranker.
    rng = np.random.default_rng(0)
    S2 = S.copy()
    for m, d in {'120B': 'openai__gpt-oss-120b', '20B': 'openai__gpt-oss-20b'}.items():
        pr = {}
        for line in open(os.path.join(ROOT, 'llm2', 'out', d, 'single.jsonl')):
            r = json.loads(line)
            if r['final'].get('ok') and r['final'].get('p1') is not None:
                pr[r['case_id']] = float(r['final']['p1'])
        S2[f'{m}_single'] = pd.Series(pr)
    groups = [g.index.values for _, g in S2.reset_index().groupby('borrower_key')]
    S2 = S2.reset_index()
    diffs = {k: [] for k in ('current_mark', '120B_single', '20B_single')}
    for _ in range(2000):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        b = S2.iloc[idx]
        for k in diffs:
            ok = b[k].notna()
            diffs[k].append(auc(b.y[ok], b.boosting[ok]) - auc(b.y[ok], b[k][ok]))
    for k, v in diffs.items():
        ok = S2[k].notna()
        rescore[f'boosting_minus_{k}'] = [auc(S2.y[ok], S2.boosting[ok]) - auc(S2.y[ok], S2[k][ok]),
                                          *np.nanpercentile(v, [2.5, 97.5])]

    summary = {'sanity': sanity, 'categories': counts.to_dict(),
               'name_quality_events': A.name_quality.value_counts().to_dict(),
               'real_events': int(real.sum()), 'real_share': float(real.mean()),
               'real_company_events': int(usable.sum()),
               'name_quality_holdout': name_rates, 'rescore_exploratory': rescore}
    json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1, default=float)

    f = lambda x: 'n/a' if x is None or (isinstance(x, float) and np.isnan(x)) else f'{x:.3f}'
    md = ['# Event audit: 2026 holdout deep-markdown events', '',
          'Produced by `audit/event_audit.py`. Rules are in the script docstring and were fixed before any event was classified. '
          'This audit changes no pipeline, sealed ledger or pre-registered result; the rescoring section is exploratory.', '',
          f"Events rebuilt: {sanity['events_rebuilt']} (llm2/labels.csv: {sanity['events_in_labels_csv']}, overlap {sanity['overlap']}).", '',
          '## Categories', '', '| Category | Events | Share |', '|---|---|---|']
    for c, n in counts.items():
        md.append(f'| {c} | {n} | {n / len(A):.0%} |')
    md += ['', f"**Real markdowns of the same holdings (genuine + genuine_lender): {int(real.sum())} of {len(A)} ({real.mean():.0%}).** "
           f"Of these, {int(usable.sum())} are operating companies; the rest are CLO or structured-finance tranches.", '',
           '## Name quality of the event borrower keys', '',
           '| Name quality | ' + ' | '.join(cross.columns) + ' |', '|---' * (len(cross.columns) + 1) + '|']
    for idx, row in cross.iterrows():
        md.append(f'| {idx} | ' + ' | '.join(str(int(v)) for v in row) + ' |')
    md += ['', '## Name quality across the whole holdout', '',
           '| Name quality | Rows | Share | Event rate |', '|---|---|---|---|']
    for k in ('clean', 'garbled', 'non_company'):
        md.append(f"| {k} | {name_rates[k + '_rows']:,} | {name_rates[k + '_share']:.1%} | {name_rates[k + '_event_rate']:.2%} |")
    md += ['',
           '## Exploratory rescoring on the 400-case sample (no new model runs)', '',
           f"Events that pass the mark test ({rescore['n_events']}) against all non-events ({rescore['n_nonevents']}); CLO, structured-finance and other non-company keys dropped from both.", '',
           '| Ranker | AUC, original 400 | AUC, audited | AUC, audited, healthy (mark >= 0.90) |', '|---|---|---|---|',
           f"| Boosting | {f(rescore['auc_boosting_original_400'])} | {f(rescore['auc_boosting'])} | {f(rescore['auc_boosting_healthy'])} |",
           f"| Current mark | {f(rescore['auc_current_mark_original_400'])} | {f(rescore['auc_current_mark'])} | {f(rescore['auc_current_mark_healthy'])} |"]
    for m in ('120B', '20B'):
        for setup in ('single', 'single_br'):
            k = f'auc_{m}_{setup}'
            if k in rescore:
                md.append(f"| {m} {setup} | see results/step2 | {f(rescore[k])} | {f(rescore[k + '_healthy'])} |")
    md += ['', '| Boosting minus | AUC difference [95% borrower-clustered interval] |', '|---|---|']
    for k in ('current_mark', '120B_single', '20B_single'):
        pt, lo, hi = rescore[f'boosting_minus_{k}']
        md.append(f'| {k} | {pt:+.3f} [{lo:+.3f}, {hi:+.3f}] |')
    md += ['', f"Healthy events after the audit: {rescore['healthy_events']}. The healthy column has no intervals. All of this is a preview, not a pre-registered test.", '',
           'Per-event table: `events_audit.csv`. Raw holding rows behind each event: `events_rows.csv`.']
    open(os.path.join(a.out, 'summary.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
