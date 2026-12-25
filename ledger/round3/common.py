"""Shared code for ledger round 3 (ledger/prereg_round3.md): the corrected label, its features and company-level intervals."""
import os, re, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import importlib.util            # noqa: E402
_s = importlib.util.spec_from_file_location('round2_common', os.path.join(ROOT, 'ledger', 'round2', 'common.py'))
R2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(R2)     # models, tests and report, unchanged since round 2
from companies import company_ids   # noqa: E402

B, R1C, ASOF, MODELS, q = R2.B, R2.R1C, R2.ASOF, R2.MODELS, R2.q
LEVEL, DROP, MIN_COST = B.MD_LEVEL, B.MD_DROP, 25_000
NONCOMPANY = re.compile(r'collateralized loan|\bclo\b|structured (?:finance|note|subordinated|credit)|money market|cash and cash'
                        r'|short term investments|^(?:total|sub total|subtotal)\b')
KEY = ['borrower_key', 'quarter']


def clean_rows(p):
    p = p.dropna(subset=['borrower_key', 'quarter', 'cost', 'fair_value'])
    p = p[(p.cost >= MIN_COST) & (p.fair_value >= 0)]
    return p[~p.borrower_key.str.contains(NONCOMPANY)].copy()


def lender_marks(p):
    """One row per name, quarter and lender: cost, fair value and mark."""
    x = p.groupby(KEY + ['cik'], as_index=False)[['cost', 'fair_value']].sum()
    x['m'] = (x.fair_value / x.cost).clip(0, 1.5); x['qi'] = pd.PeriodIndex(x.quarter, freq='Q').astype('int64')
    return x


def same_lender_event(now, nxt):
    """now, nxt: lender marks at t and t+1 with columns id, cik, cost, fair_value. Returns y (0, 1 or missing) per id."""
    j = now.merge(nxt, on=['id', 'cik'], suffixes=('0', '1')).groupby('id')[['cost0', 'fair_value0', 'cost1', 'fair_value1']].sum()
    m0 = (j.fair_value0 / j.cost0).clip(0, 1.5); m1 = (j.fair_value1 / j.cost1).clip(0, 1.5)
    y = ((m1 < LEVEL) & (m0 - m1 >= DROP)).astype(float)
    return y.where(m0 >= LEVEL)


def borrower_table(p):
    """p: cleaned rows. One row per eligible name and quarter, with the ten features and event_1q."""
    x = lender_marks(p); g = x.groupby(KEY)
    t = g.agg(cost=('cost', 'sum'), fair_value=('fair_value', 'sum'), mark_min=('m', 'min'), mark_max=('m', 'max'), n_lenders=('cik', 'nunique')).reset_index()
    t['mark_mean'] = (t.fair_value / t.cost).clip(0, 1.5); t['mark_gap'] = t.mark_max - t.mark_min
    p = p.copy(); raw = p.maturity.astype(str).str.strip() if 'maturity' in p else pd.Series('', index=p.index)
    mat = pd.to_datetime(raw, format='%Y%m%d', errors='coerce')
    mat = mat.fillna(pd.to_datetime(raw.where(mat.isna()), errors='coerce', format='mixed'))
    p['years_to_maturity'] = (mat - pd.PeriodIndex(p.quarter, freq='Q').end_time).dt.days / 365.25
    for c in ['rate', 'spread']:
        if c not in p: p[c] = np.nan
    t = t.merge(p.groupby(KEY)[['rate', 'spread', 'years_to_maturity']].mean().reset_index(), on=KEY, how='left')
    if 'industry' in p: t = t.merge(p.groupby('borrower_key')[['industry']].first().reset_index(), on='borrower_key', how='left')
    t['qi'] = pd.PeriodIndex(t.quarter, freq='Q').astype('int64'); t = t.sort_values(['borrower_key', 'qi']).reset_index(drop=True)
    t['d_mark_mean'] = t.groupby('borrower_key').mark_mean.diff().fillna(0)
    t['d2_mark_mean'] = t.groupby('borrower_key').d_mark_mean.diff().fillna(0)
    ids = lambda d, lag: d.assign(id=d.borrower_key + '|' + (d.qi - lag).astype(str))[['id', 'cik', 'cost', 'fair_value']]
    y = same_lender_event(ids(x, 0), ids(x, 1))
    t['event_1q'] = (t.borrower_key + '|' + t.qi.astype(str)).map(y)
    return t[t.mark_mean >= LEVEL].reset_index(drop=True)


def by_company(d, names=None):
    """Replace the resampling unit by the company. names: all names, so that word counts do not depend on the sample."""
    ids = dict(zip(names, company_ids(names))) if names is not None else dict(zip(d.borrower_key, company_ids(d.borrower_key)))
    return d.assign(borrower_key=d.borrower_key.map(ids))


def gap(d, a, b):
    """AUC of a minus AUC of b on rows where both exist, with a company-level interval."""
    d = d.dropna(subset=[a, b, 'y']).reset_index(drop=True); P, D = R2.auc_table(d, [a, b])
    return {'n': len(d), 'events': int(d.y.sum()), a: float(P[a]), b: float(P[b]), 'gap': R2.interval(P[a] - P[b], D[a] - D[b])}
