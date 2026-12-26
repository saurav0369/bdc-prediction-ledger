"""Round 3 tests without equity stakes, as in ledger/prereg_round3_instruments.md.

    python ledger/round3/score_by_instrument.py --forecasts ledger_round3.csv

Uses the sealed forecasts, the label and the tests of score.py. Only the set of names changes: each 2026Q3 holding row
behind a sealed name is classed by its investment description, then names with an equity row (set A) or with any row
that is not clearly debt (set B) are left out."""
import argparse, importlib.util, json, os, re, sys


def load(name):         # by path: other rounds also have a score.py and a common.py
    spec = importlib.util.spec_from_file_location(f'round3_{name}', os.path.join(os.path.dirname(os.path.abspath(__file__)), f'{name}.py'))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


S = load('score'); C = S.C

DEBT = re.compile(r'\bloans?\b|\blien\b|\bnotes?\b|\bdebt\b|revolv|\bterm\b|\bsecured\b|\bbonds?\b|unitranche|delayed draw|\bdebenture', re.I)
EQUITY = re.compile(r'\b(?:l\.?p\.?|l\.?l\.?c\.?|limited partner(?:ship)?|member(?:ship)?) interests?\b|\bco-?\s?invest', re.I)
SETS = {'A': 'Set A: equity removed', 'B': 'Set B: clearly debt'}


def instrument(text):
    text = '' if text is None else str(text)
    return 'debt' if DEBT.search(text) else 'equity' if EQUITY.search(text) else 'unclear'


def name_sets(rows):
    """rows: the 2026Q3 holding rows, with borrower_key and investment. Returns the names in sets A and B."""
    kinds = rows.investment.map(instrument).groupby(rows.borrower_key).agg(set)
    return {'A': {k for k, v in kinds.items() if 'equity' not in v}, 'B': {k for k, v in kinds.items() if v == {'debt'}}}


def outcomes(fc, p):
    """The sealed names with their 2026Q4 outcome under the corrected label, exactly as in score.py."""
    now = [(k, int(c), float(x), float(f)) for k, s in zip(fc.borrower_key, fc.lenders) for c, x, f in (z.split(':') for z in s.split(';'))]
    now = C.pd.DataFrame(now, columns=['id', 'cik', 'cost', 'fair_value'])
    nxt = C.lender_marks(C.clean_rows(p[p.quarter == S.NEXT])).rename(columns={'borrower_key': 'id'})[['id', 'cik', 'cost', 'fair_value']]
    d = fc.assign(y=fc.borrower_key.map(C.same_lender_event(now, nxt))).dropna(subset=['y'])
    return d.assign(y=d.y.astype(int))


def evaluate(fc, p):
    sets = name_sets(C.clean_rows(p[(p.quarter == '2026Q3') & p.borrower_key.isin(fc.borrower_key)]))
    d = outcomes(fc, p); names = sorted(set(p.borrower_key.dropna()) | set(fc.borrower_key))
    return {k: {'sealed_names': int(fc.borrower_key.isin(sets[k]).sum()), **C.R2.evaluate(C.by_company(d[d.borrower_key.isin(sets[k])], names))} for k in SETS}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--forecasts', required=True); a = ap.parse_args()
    fc, man = S.check(a.forecasts, os.path.join(C.HERE, 'manifest.json')); p = C.R1C.load_panel(); n = p[p.quarter == S.NEXT].cik.nunique()
    share = n / man['bdcs_with_2026Q3_data']
    if share < 0.8: sys.exit(f'only {n} BDCs have {S.NEXT} data ({share:.0%}); the rule needs 80%')
    R = evaluate(fc, p); md = '# Round 3 without equity stakes\n'
    for k, title in SETS.items():
        md += f"\n{C.R2.report(R[k], title)}\nSealed names in this set: {R[k]['sealed_names']:,} of {len(fc):,}.\n"
    json.dump(R, open(os.path.join(C.HERE, 'score_by_instrument.json'), 'w'), indent=1)
    open(os.path.join(C.HERE, 'score_by_instrument.md'), 'w').write(md); print(md)


if __name__ == '__main__':
    main()
