"""The added round 3 check (ledger/prereg_round3_instruments.md), on made-up holdings."""
import os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ledger', 'round3'))
import score_by_instrument as I


def test_descriptions_are_classed_as_the_rule_says():
    cases = {'Acme Holdings, First lien senior secured loan': 'debt', 'Acme Delayed Draw Term Loan': 'debt', 'Acme Topco LP Interest': 'equity', 'Acme L.P. Interests': 'equity',
             'Acme Co-Invest Fund': 'equity', 'Acme LLC Interest Term Loan': 'debt', 'Acme, Inc.': 'unclear', None: 'unclear', 'Interest rate 9.5%': 'unclear'}
    assert {t: I.instrument(t) for t in cases} == cases


def test_sets_drop_names_not_rows():
    rows = pd.DataFrame({'borrower_key': ['a', 'a', 'b', 'c', 'd', 'd'],
                         'investment': ['Term Loan', 'LP Interest', 'Term Loan', 'Unnamed position', 'Term Loan', 'Unnamed position']})
    assert I.name_sets(rows) == {'A': {'b', 'c', 'd'}, 'B': {'b'}}


def synthetic(n=600, seed=1):
    rng = np.random.default_rng(seed); names = [f'{a} {b}{i}' for i, (a, b) in enumerate(zip(rng.choice(list('abcdefgh'), n), rng.choice(['north', 'south', 'delta'], n)))]
    risk = rng.random(n); fell = risk + rng.normal(0, .15, n) > .95; cost = rng.uniform(1e6, 9e6, n).round()
    text = np.where(np.arange(n) % 20 == 0, 'LP Interest', np.where(np.arange(n) % 7 == 0, 'Position', 'First lien term loan'))
    side = lambda q, m: pd.DataFrame({'borrower_key': names, 'quarter': q, 'cik': 1 + np.arange(n) % 5, 'cost': cost, 'fair_value': (cost * m).round(), 'investment': text})
    now, nxt = side('2026Q3', np.full(n, .98)), side('2026Q4', np.where(fell, .5, .97))
    fc = pd.DataFrame({'borrower_key': names, 'mark_mean': .98 - .01 * rng.random(n), 'mark_min': .97, 'base_rate': fell.mean(), 'logistic': risk / 5, 'boosting': risk / 5,
                       'lenders': [f'{c}:{int(x)}:{int(f)}' for c, x, f in zip(now.cik, now.cost, now.fair_value)]})
    return fc, pd.concat([now, nxt], ignore_index=True), fell, text


def test_scoring_runs_on_both_sets_and_counts_the_right_events(monkeypatch):
    fc, panel, fell, text = synthetic(); monkeypatch.setattr(I.C.R2, 'NBOOT', 50, raising=False)
    R = I.evaluate(fc, panel)
    assert R['A']['events'] == int(fell[text != 'LP Interest'].sum()) and R['B']['events'] == int(fell[text == 'First lien term loan'].sum())
    assert R['A']['sealed_names'] == int((text != 'LP Interest').sum()) and R['A']['auc']['boosting'][0] > .9 and R['A']['T1'] in ('PASS', 'underpowered')
