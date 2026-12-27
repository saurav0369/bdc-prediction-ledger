"""Draw the three figures of the paper. Run from the repo root, after results/fair_control/no_training_rule.py:
    python figures/paper_figures.py [output folder]
"""
import itertools, json, os, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from matplotlib.patches import Patch
from scipy.stats import rankdata

OUT = (sys.argv[1] if len(sys.argv) > 1 else 'paper').rstrip('/') + '/'; os.makedirs(OUT, exist_ok=True)
INK, SOFT, BLUE, PALE, EDGE, RUST = '#1A1D21', '#5A616A', '#1B4F8A', '#E4E6E9', '#7A818A', '#B5541C'
plt.rcParams.update({'font.family': ['Inter', 'DejaVu Sans'], 'font.size': 7.5, 'axes.labelsize': 8.5, 'xtick.labelsize': 7, 'ytick.labelsize': 7, 'axes.linewidth': 0.7, 'xtick.major.size': 3,
                     'ytick.major.size': 3, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'savefig.dpi': 600, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})

rule = pd.read_csv('results/fair_control/rule_scores.csv', index_col=0); cues = [c for c in rule if c != 'rule']
d = pd.read_csv('llm2/labels.csv').set_index('case_id').join(rule)
for m, s in itertools.product(['120b', '20b'], ['single', 'single_br', 'committee_br']):
    d[f'{m}_{s}'] = pd.Series({r['case_id']: float(r['final']['p1']) for r in map(json.loads, open(f'llm2/out/openai__gpt-oss-{m}/{s}.jsonl')) if r['final'].get('ok') and r['final'].get('p1') is not None})
healthy = d[d.current_mark <= -0.90]     # current_mark is minus the mark, so higher means riskier

def auc(y, s):
    n1 = y.sum(); n0 = len(y) - n1
    return (rankdata(s)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan

def interval(x, c, draws=2000):          # resamples borrower names, as in llm2/score.py
    x = x.dropna(subset=[c]); y, s = x.y.values.astype(int), x[c].values; where = {k: i for i, k in enumerate(x.index)}
    g = [np.array([where[k] for k in v.index]) for _, v in x.groupby('borrower_key')]; rng = np.random.default_rng(0)
    b = [auc(y[i], s[i]) for i in (np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))]) for _ in range(draws))]
    return (auc(y, s), *np.nanpercentile(b, [2.5, 97.5]))

def pairs(x, c):                         # % of pairs judged right, the same, wrong
    x = x.dropna(subset=[c]); gap = x[x.y == 1][c].values[:, None] - x[x.y == 0][c].values[None, :]
    return [100 * v.mean() for v in (gap > 1e-12, abs(gap) <= 1e-12, gap < -1e-12)]

def canvas(w, h): return plt.figure(figsize=(w, h)), lambda x, y, a, b: [x / w, y / h, a / w, b / h]

# Figure 1: one loan, and pairs of healthy-looking loans
e = pd.read_csv('results/audit/events_rows.csv'); loan = e[e.event_key.str.contains('runzy') & (e.quarter == '2026Q2')].iloc[0]
v = [100] * 6 + [100 * loan.fair_value / loan.cost]        # case c275: 100% in every quarter from 2024Q4 to 2026Q1
fig, box = canvas(6.5, 3.02); ax, bx = fig.add_axes(box(0.40, 0.50, 1.66, 2.02)), fig.add_axes(box(3.60, 0.50, 1.86, 2.02))
ax.plot(range(6), v[:6], '-o', color=INK, lw=1.6, ms=3.6, clip_on=False, zorder=3); ax.plot([5, 6], v[5:], '-', color=RUST, lw=1.6); ax.plot(6, v[6], 'o', color=RUST, ms=5, zorder=4)
ax.text(6, 13, f'{v[6]:.0f}%', color=RUST, fontsize=8.5, fontweight='semibold', ha='center', va='center'); ax.set(xlim=(-0.35, 6.35), ylim=(0, 107), yticks=[0, 25, 50, 75, 100])
ax.set_xticks(range(7), ['Q4', 'Q1', 'Q2', 'Q3', 'Q4', 'Q1', 'Q2']); ax.set_ylabel('Fair value, % of cost', labelpad=3)
for x, year in [(0, '2024'), (2.5, '2025'), (5.5, '2026')]: ax.text(x, -0.14, year, transform=ax.get_xaxis_transform(), ha='center', va='top', fontsize=7, color=INK)
ax.text(-0.1, 90, '“… strong credit quality,\nmaking a sharp decline\nunlikely in the near\nterm.”', style='italic', va='top', color=INK, linespacing=1.32)
ax.text(-0.1, 47, 'LLM analyst, 2026 Q1.\nRisk of a deep cut: 5%', va='top', color=SOFT, linespacing=1.32)
rows = [('boosting', 'Data model', 0.75), ('120b_committee_br', 'LLM committee, 120B', 2.6), ('20b_committee_br', 'LLM committee, 20B', 3.6), ('rule', 'Simple rule', 4.6), ('current_mark', 'Current mark alone', 5.6),
        ('20b_single', 'LLM analyst, 20B', 6.6), ('120b_single', 'LLM analyst, 120B', 7.6)]
for c, label, y in rows:
    right, same, wrong = pairs(healthy, c); a, lo, hi = interval(healthy, c); wt = 'semibold' if c == 'boosting' else 'normal'
    bx.barh(y, right, color=BLUE, height=0.66, zorder=3); bx.barh(y, same, left=right, color=PALE, height=0.66, edgecolor=EDGE, lw=0.5, zorder=2); bx.barh(y, wrong, left=right + same, color=RUST, height=0.66, zorder=3)
    bx.text(3, y, f'{right:.0f}', color='white', va='center', fontweight='semibold', zorder=5)
    if same > 20: bx.text(right + same / 2, y, f'{same:.0f}', color=INK, va='center', ha='center', fontweight='semibold', zorder=5)
    bx.text(-4, y, label, ha='right', va='center', fontsize=8.5, color=INK, fontweight=wt); bx.text(105, y, f'{a:.2f}', va='center', fontsize=8.5, color=INK, fontweight=wt); bx.text(122, y, f'[{lo:.2f}, {hi:.2f}]', va='center', color=SOFT)
for y, t in [(-0.02, 'Learned from past loans'), (1.80, 'No past examples')]: bx.text(-68, y, t, fontsize=7, color=SOFT, va='center')
bx.set(ylim=(8.05, -0.35), xlim=(0, 100.5), yticks=[], xticks=[0, 25, 50, 75, 100]); bx.spines['left'].set_visible(False); bx.set_xlabel('% of pairs, both loans marked at 90%+ of cost', labelpad=2)
bx.text(105, -0.02, 'AUC [95% interval]', fontsize=7, color=SOFT, va='center')
bx.legend(handles=[Patch(color=BLUE, label='right one'), Patch(facecolor=PALE, edgecolor=EDGE, lw=0.5, label='same answer for both'), Patch(color=RUST, label='wrong one')], ncols=3, loc='lower left',
          bbox_to_anchor=(-0.68, 1.008), fontsize=7.5, handlelength=0.9, handleheight=0.9, handletextpad=0.4, columnspacing=1.0, borderaxespad=0, borderpad=0)
for x, let, t in [(0.03, 'a', 'One private loan'), (2.33, 'b', 'Which of two healthy-looking loans is about to fall?')]:
    fig.text(x / 6.5, 2.90 / 3.02, let, fontsize=9.5, fontweight='bold', va='center'); fig.text((x + 0.16) / 6.5, 2.90 / 3.02, t, fontsize=8.5, va='center')
fig.savefig(OUT + 'fig1_healthy_looking_loans.png'); plt.close(fig)

# Figure 2: one borrower's two positions, and their plain average
s = e[e.event_key.str.contains('smartronix')].sort_values(['investment', 'quarter']); marks = [100 * g.fair_value.values / g.cost.values for _, g in s.groupby('investment')]; mean = sum(marks) / 2
fig, box = canvas(6.5, 1.95); ax = fig.add_axes(box(0.42, 0.32, 2.35, 1.50)); ax.axhline(70, color='#A9AFB6', lw=0.8, ls=(0, (3, 3)), zorder=0)
ax.plot([0, 1], marks[0], color=BLUE, lw=5, solid_capstyle='butt', zorder=2); ax.plot([0, 1], marks[1], '-o', color=EDGE, lw=1.0, ms=3.5, zorder=2); ax.plot([0, 1], mean, '--o', color=RUST, lw=1.6, ms=4.5, zorder=3)
ax.set(xlim=(-0.08, 1.05), ylim=(30, 108), yticks=[40, 55, 70, 85, 100]); ax.set_xticks([0, 1], ['2026 Q1', '2026 Q2']); ax.set_ylabel('Fair value, % of cost', labelpad=3)
for y, t1, t2, col in [(marks[0][1], 'The $292 million loan', f'barely moved: {marks[0][1]:.1f}%', BLUE), (mean[1], 'Plain average of the two', 'falls below 70%, so our first label called it a fall', RUST), (marks[1][1], 'A $1.1 million tranche', f'dropped to {marks[1][1]:.0f}%', SOFT)]:
    ax.text(1.09, y + 2.6, t1, color=col, fontsize=8.5, fontweight='semibold', va='center'); ax.text(1.09, y - 5.6, t2, color=INK, va='center')
fig.savefig(OUT + 'fig3_fall_that_never_happened.png'); plt.close(fig)

# Figure 3: the LLM analysts among 255 simple rules
subsets = [list(c) for k in range(1, 9) for c in itertools.combinations(cues, k)]; jitter = np.random.RandomState(0).uniform(-.36, .36, len(subsets))
rows = [('boosting', 'Data model', 0.7, 'o', BLUE), ('120b_committee_br', 'LLM committee, 120B', 2.35, 'D', RUST), ('20b_committee_br', 'LLM committee, 20B', 3.2, 'D', RUST), ('rule', '255 simple rules', 4.25, '^', INK), ('current_mark', 'Current mark alone', 5.3, 's', INK),
        ('120b_single', 'LLM analyst, 120B', 6.15, 'o', RUST), ('20b_single', 'LLM analyst, 20B', 7.0, 'o', RUST), ('120b_single_br', 'told the base rate, 120B', 7.85, 'o', RUST), ('20b_single_br', 'told the base rate, 20B', 8.7, 'o', RUST)]
fig, box = canvas(6.5, 3.0)
for k, (x, title) in enumerate([(d, 'All 400 cases'), (healthy, 'Loans still marked at 90%+ of cost')]):
    ax = fig.add_axes(box(1.62 + 2.5 * k, 0.46, 2.30, 2.16)); ax.axvline(.5, color='#A9AFB6', lw=0.8, ls=(0, (3, 3)), zorder=0)
    ax.scatter([auc(x.y.values, x[c].mean(axis=1)) for c in subsets], 4.25 + jitter, s=3.2, color='#A3A9B1', lw=0, zorder=1)
    for c, label, y, mark, col in rows:
        a, lo, hi = interval(x, c); ax.plot([lo, hi], [y, y], color=col, lw=1.3, zorder=3, solid_capstyle='butt')
        ax.plot(a, y, mark, ms={'D': 4.6, '^': 5.6, 's': 4.6}.get(mark, 5.4), mfc='white' if 'single_br' in c else col, mec=col, mew=1.2, zorder=4)
        if k == 0: ax.text(-0.03, y, label, transform=ax.get_yaxis_transform(), ha='right', va='center', fontsize=8.5, color=INK, fontweight='semibold' if c == 'boosting' else 'normal')
    if k == 0:
        for y, t in [(-0.12, 'Learned from past loans'), (1.55, 'No past examples')]: ax.text(-0.70, y, t, transform=ax.get_yaxis_transform(), va='center', fontsize=7, color=SOFT)
    ax.set(ylim=(9.2, 0.1), xlim=(0.30, 1.0), yticks=[]); ax.spines['left'].set_visible(False); ax.set_xticks([.3, .4, .5, .6, .7, .8, .9, 1.0], ['0.3', '', '0.5', '', '0.7', '', '0.9', '']); ax.set_xlabel('AUC (0.5 is guessing)', labelpad=2)
    ax.text(0, 1.045, title, transform=ax.transAxes, fontsize=8.5, va='bottom'); ax.text(-0.055, 1.045, 'ab'[k], transform=ax.transAxes, fontsize=9.5, fontweight='bold', va='bottom', ha='right')
fig.savefig(OUT + 'fig2_llm_among_simple_rules.png'); plt.close(fig); print('three figures written to', OUT)
