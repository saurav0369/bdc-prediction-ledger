"""A control with no training for the LLM comparison. Run from the repo root:
    python results/fair_control/no_training_rule.py

The data model learned from past loans and the LLM analysts did not. This script scores a rule that also had no
training and reads only the case text the analysts read. The recipe below was fixed before the rule was scored, but
after the LLM results were known, so the check is exploratory.

Recipe: eight cues, each turned so that higher means riskier (direction set by plain credit logic): average, lowest
and highest lender mark at the case quarter (lower), gap between lenders (wider), last change in the average mark
(falling), change in that change (falling faster), all-in rate (higher), spread (higher). Lender count and maturity
are left out because their direction is not obvious. Each cue becomes its percentile among the 400 cases, ties
averaged; a missing cue counts as 0.5. The score is the plain average. Nothing is fitted to outcomes.
"""
import itertools, json, re
import numpy as np, pandas as pd
from scipy.stats import rankdata

B, SEED = 2000, 0
SETUPS = {'120B analyst': ('120b', 'single'), '20B analyst': ('20b', 'single'), '120B analyst, base rate stated': ('120b', 'single_br'),
          '20B analyst, base rate stated': ('20b', 'single_br'), '120B committee': ('120b', 'committee_br'), '20B committee': ('20b', 'committee_br')}

def quarter(q): return int(q[:4]) * 4 + int(q[5])

def cues(text):
    t = quarter(re.search(r'as of quarter end (\d{4}Q\d)', text).group(1)); marks = {}
    for line in re.findall(r'^- .*$', text, re.M):
        for q, m in re.findall(r'(\d{4}Q\d): (-?\d+)%', line): marks.setdefault(quarter(q), []).append(float(m))
    mean = lambda k: np.mean(marks[k]) if k in marks else np.nan
    now = marks.get(t, [np.nan]); rate = re.search(r'^Interest: (.*)$', text, re.M).group(1)
    coupon, spread = re.search(r'([\d.]+)% all-in', rate), re.search(r'benchmark \+ ([\d.]+)%', rate)
    change, before = mean(t) - mean(t - 1), mean(t - 1) - mean(t - 2)
    return dict(average=-mean(t), lowest=-min(now), highest=-max(now), gap=max(now) - min(now), change=-change, acceleration=-(change - before),
                rate=float(coupon.group(1)) if coupon else np.nan, spread=float(spread.group(1)) if spread else np.nan)

def auc(y, s):
    y = np.asarray(y, int); n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return np.nan
    return (rankdata(s)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

def interval(x, a, b=None, by='borrower_key'):
    """AUC of a, or AUC of a minus AUC of b, with the resampling of llm2/score.py."""
    x = x.dropna(subset=[a] + ([b] if b else [])); y, s = x.y.values, x[a].values; z = x[b].values if b else None
    where = {c: i for i, c in enumerate(x.index)}; groups = [np.array([where[c] for c in g.index]) for _, g in x.groupby(by)]
    f = lambda i: auc(y[i], s[i]) - (auc(y[i], z[i]) if b else 0); rng = np.random.default_rng(SEED)
    v = [f(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(B)]
    lo, hi = np.nanpercentile(v, [2.5, 97.5]); return f(np.arange(len(x))), lo, hi

plain = lambda t: f'{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]'
diff = lambda t: (f'{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]').replace('-', '−')

cases = {c['case_id']: c['text'] for c in map(json.loads, open('llm2/cases.jsonl'))}
raw = pd.DataFrame({k: cues(v) for k, v in cases.items()}).T
pct = pd.DataFrame({c: np.where(raw[c].isna(), 0.5, (raw[c].rank() - 0.5) / raw[c].notna().sum()) for c in raw}, index=raw.index)
d = pd.read_csv('llm2/labels.csv').set_index('case_id').join(pct)
d = d.join(pd.read_csv('ledger/round3/llm_cases.csv').set_index('case_id')[['company', 'agree']]); d['rule'] = d[list(raw)].mean(axis=1)
for name, (m, s) in SETUPS.items():
    d[name] = pd.Series({r['case_id']: float(r['final']['p1']) for r in map(json.loads, open(f'llm2/out/openai__gpt-oss-{m}/{s}.jsonl'))
                         if r['final'].get('ok') and r['final'].get('p1') is not None})
text = pd.Series(cases).str.extract(r'(?m)^Instrument: (.*)$')[0]
debt = text.str.contains(r'\bloans?\b|\blien\b|\bnotes?\b|\bdebt\b|revolv|\bterm\b|\bsecured\b|\bbonds?\b|unitranche|delayed draw|\bdebenture', case=False)
d['equity'] = text.str.contains(r'\bLP interest', case=False) & ~debt | text.str.contains(r'co-?invest', case=False) & ~debt; d['debt'] = debt
healthy = d.current_mark <= -0.90

out = ['# A control with no training', '', 'Made by `results/fair_control/no_training_rule.py`. Exploratory: the recipe was fixed before scoring, but after the LLM results were known.', '']
for title, x in [('All 400 cases', d), ('Loans still marked at 90% or more', d[healthy]), ('Loans marked below 90%', d[~healthy])]:
    out += [f'## {title} ({len(x)} cases, {int(x.y.sum())} falls)', '', '| Ranker | AUC [95% CI] | Data model minus it | Simple rule minus it |', '|---|---|---|---|',
            f"| Data model | {plain(interval(x, 'boosting'))} | | {diff(interval(x, 'rule', 'boosting'))} |", f"| Simple rule, no training | {plain(interval(x, 'rule'))} | {diff(interval(x, 'boosting', 'rule'))} | |"]
    for c in ['current_mark'] + list(SETUPS): out.append(f"| {c.replace('current_mark', 'Current mark alone')} | {plain(interval(x, c))} | {diff(interval(x, 'boosting', c))} | {diff(interval(x, 'rule', c))} |")
    out.append('')
subsets = [list(s) for k in range(1, 9) for s in itertools.combinations(list(raw), k)]
A = np.array([[auc(x.y, x[s].mean(axis=1)) for s in subsets] for x in (d, d[healthy])])
out += ['## Every subset of the eight cues (255 rules)', '', '| Cases | Lowest | Median | Highest |', '|---|---|---|---|'] + [f'| {n} | {a.min():.3f} | {np.median(a):.3f} | {a.max():.3f} |' for n, a in zip(['All 400', 'Still marked at 90% or more'], A)] + ['']
out += ['## Stricter case sets', '', '| Cases | n (falls) | Data model | Lead over the current mark | Lead over 120B, 20B analyst | Lead over 120B, 20B committee |', '|---|---|---|---|---|---|']
for n, x in [('Equity stakes removed', d[~d.equity]), ('Clearly worded as debt', d[d.debt]), ('Both labels agree', d[d.agree.astype(bool)])]:
    g = [diff(interval(x, 'boosting', c)) for c in ['current_mark', '120B analyst', '20B analyst', '120B committee', '20B committee']]
    out.append(f'| {n} | {len(x)} ({int(x.y.sum())}) | {auc(x.y, x.boosting):.3f} | {g[0]} | {g[1]}, {g[2]} | {g[3]}, {g[4]} |')
s = d[healthy & ~d.equity & d.agree.astype(bool)]
out += ['', f"Healthy-looking loans with equity stakes and averaging errors removed ({len(s)} loans, {int(s.y.sum())} falls), AUC: " + ', '.join(f"{c.replace('boosting', 'data model').replace('current_mark', 'current mark')} {auc(s.dropna(subset=[c]).y, s.dropna(subset=[c])[c]):.3f}" for c in ['boosting', 'rule', 'current_mark'] + list(SETUPS)) + '.', '',
        '## One added line: the true base rate', '', f"AUC with the line minus without it: 120B {diff(interval(d, '120B analyst, base rate stated', '120B analyst'))}, 20B {diff(interval(d, '20B analyst, base rate stated', '20B analyst'))}. Both setups were pre-registered; their difference was not a registered test.", '']
out += ['## Bound for the full holdouts', '', 'If every LP interest that fell had been ranked perfectly, and 2% of the other loans too, removing them would move the AUC as follows.', '',
        '| Holdout | Reported AUC | Falls | LP interests among them | Worst case |', '|---|---|---|---|---|']
for n, a, falls, lp in [('First', 0.905, 96, 5), ('Second quarter', 0.902, 93, 0)]:
    out.append(f'| {n} | {a:.3f} | {falls} | {lp} | {((a * falls - lp) / (falls - lp) - 0.02) / 0.98:.3f} |')
g = lambda c: (d.loc[healthy, c].dropna().round(4) == 0.05).mean()
out += ['', '## How often the plain analysts answer exactly 5% on loans still marked at 90% or more', '', f"120B {g('120B analyst'):.0%}, 20B {g('20B analyst'):.0%}.", '']
d[['rule'] + list(raw)].round(6).to_csv('results/fair_control/rule_scores.csv')
open('results/fair_control/no_training_rule.md', 'w').write('\n'.join(out)); print('\n'.join(out))
