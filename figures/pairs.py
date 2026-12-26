"""Which of two healthy-looking loans is about to fall? 100 pairs per forecaster, from the 400 LLM test cases."""
import json, os
import numpy as np, pandas as pd
from svg import ROOT, Canvas, both

ROWS = [('boosting', 'Data model'), ('120b_committee_br', 'LLM committee, 120B'), ('20b_committee_br', 'LLM committee, 20B'), ('rule', 'Simple rule'),
        ('current_mark', 'Current mark'), ('120b_single', 'LLM analyst, 120B'), ('20b_single', 'LLM analyst, 20B')]


def shares():
    """% of pairs (one loan that fell, one that did not, both marked at 90% of cost or more) judged right, the same, wrong."""
    path = lambda p: os.path.join(ROOT, p)
    d = pd.read_csv(path('llm2/labels.csv')).set_index('case_id').join(pd.read_csv(path('results/fair_control/rule_scores.csv'), index_col=0)[['rule']])
    for key in [k for k, _ in ROWS if k.startswith(('120b', '20b'))]:
        m, setup = key.split('_', 1); answers = map(json.loads, open(path(f'llm2/out/openai__gpt-oss-{m}/{setup}.jsonl')))
        d[key] = pd.Series({r['case_id']: float(r['final']['p1']) for r in answers if r['final'].get('ok') and r['final'].get('p1') is not None})
    h = d[d.current_mark <= -0.90]; out = {}                      # current_mark is stored as minus the mark
    for key, _ in ROWS:
        x = h.dropna(subset=[key]); g = x[x.y == 1][key].values[:, None] - x[x.y == 0][key].values[None, :]
        v = 100 * np.array([(g > 1e-12).mean(), (abs(g) <= 1e-12).mean(), (g < -1e-12).mean()]); n = np.floor(v).astype(int)
        n[np.argsort(n - v)[:100 - n.sum()]] += 1; out[key] = tuple(int(i) for i in n)      # whole numbers that add up to 100
    return out


def draw(theme):
    s = shares(); top, step, left, dx, tall = 146, 44, 266, 5.3, 26
    css = '@keyframes in{from{opacity:.08}to{opacity:1}}' + ''.join(f'.b{i}{{animation:in .5s {.4 + .16 * i:.2f}s both}}' for i in range(10))
    c = Canvas(880, 436, theme, 'Which of two healthy-looking loans is about to fall?', 'Out of 100 pairs: ' + '; '.join(f'{n}: {s[k][0]} right, {s[k][1]} same answer for both, {s[k][2]} wrong' for k, n in ROWS), css)
    c.text(20, 40, 'Which of two healthy-looking loans is about to fall?', 31, face='Display-Medium', track=-0.01)
    x = 20
    for kind, label in [(0, 'right'), (1, 'same answer for both'), (2, 'wrong')]:
        for k in range(3): c.path(tick(x + k * dx, 82, kind, tall), *look(kind))
        x += 24; x += c.text(x, 82, label, 20, 'soft') + 30
    c.text(860, 82, 'right, of 100', 20, 'soft', anchor='end')
    for r, (key, label) in enumerate(ROWS):
        y = top + r * step + (12 if r else 0); lead = r == 0
        c.text(20, y, label, 21, face='-SemiBold' if lead else '-Regular'); kinds = [k for k in range(3) for _ in range(s[key][k])]
        for block in range(10):
            for k in sorted(set(kinds[10 * block:10 * block + 10])):
                d = ''.join(tick(left + i * dx, y, k, tall) for i in range(10 * block, 10 * block + 10) if kinds[i] == k); c.path(d, *look(k), cls=f'b{block}')
        c.text(860, y + 1, str(s[key][0]), 26 if lead else 24, face='-SemiBold' if lead else '-Regular', anchor='end')
        if lead: c.path(f'M20 {y + 26}H860', 'faint', 1)
    return c


def tick(x, y, kind, tall):                       # "same answer" is a short tick, so colour is never the only cue
    return f'M{x:.1f} {y - 7 - tall / 2:.1f}v{tall}' if kind != 1 else f'M{x:.1f} {y - 10:.1f}v6'


def look(kind): return [('ink', 2.4), ('soft', 2.4), ('mark', 2.4)][kind]


if __name__ == '__main__': both(draw, 'pairs')
