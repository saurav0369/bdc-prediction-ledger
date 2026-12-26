"""Figure 1 of the README: the marks of the loans tested, and how well each forecaster ranked those that still looked healthy.

    python figures/figure1.py

Everything is read from the repository's result files. Set in Latin Modern, the paper's typeface, which comes with TeX;
set LM_DIR if it is somewhere else. Written for light and dark pages. The marks are drawn once from left to right,
unless the reader asks for reduced motion; the still picture is the finished figure."""
import csv, json, os, re
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
LM_DIR = os.environ.get('LM_DIR', '/usr/share/texmf/fonts/opentype/public/lm')
THEMES = {'light': dict(ink='#000000', soft='#555555', page='#ffffff', blue='#1F4E8C', other='#9a9a9a', low='#6b6b6b'),
          'dark': dict(ink='#E6EDF3', soft='#9198A1', page='#0d1117', blue='#79A8E0', other='#5b636d', low='#8b949e')}
FORECASTERS = [('Data model', 'Data model'), ('120B committee', 'LLM committee, 120B'), ('20B committee', 'LLM committee, 20B'), ('20B analyst', 'LLM analyst, 20B'),
               ('Simple rule, no training', 'Simple rule'), ('Current mark alone', 'Current mark'), ('120B analyst', 'LLM analyst, 120B')]
TOP = 118                                                   # upper end of the axis; a few marks lie above it


def path(p): return os.path.join(ROOT, p)
def quarter(q): return int(q[:4]) * 4 + int(q[5])


def loans():
    """One record per tested loan: mark by quarter relative to the forecast date, whether it fell, and whether it was at 90 or more."""
    labels = {r['case_id']: r for r in csv.DictReader(open(path('llm2/labels.csv')))}
    after = {(r['borrower_key'], r['quarter']): 100 * float(r['mean_t1']) for f in ('results/audit/both_quarters/events_audit.csv', 'results/audit/events_audit.csv') for r in csv.DictReader(open(path(f)))}
    out = []
    for case in map(json.loads, open(path('llm2/cases.jsonl'))):
        now = quarter(re.search(r'as of quarter end (\d{4}Q\d)', case['text']).group(1)); marks = {}; row = labels[case['case_id']]
        for line in re.findall(r'^- .*$', case['text'], re.M):
            for q, v in re.findall(r'(\d{4}Q\d): (-?\d+)%', line): marks.setdefault(quarter(q) - now, []).append(float(v))
        marks = {k: sum(v) / len(v) for k, v in marks.items() if k >= -5}; fell = int(row['y']) == 1
        marks[0] = 100 * float(row['mark_mean'])            # the average mark that the label uses
        if fell: marks[1] = after[row['borrower_key'], row['quarter']]
        out.append(dict(marks=marks, fell=fell, healthy=float(row['mark_mean']) >= 0.90))
    return out


def ranking():
    """AUC and 95% interval on loans still marked at 90% or more, from the published table."""
    text = open(path('results/fair_control/no_training_rule.md'), encoding='utf-8').read(); text = text[text.index('## Loans still marked at 90% or more'):text.index('## Loans marked below 90%')]
    rows = {m[0]: tuple(map(float, m[1:])) for m in re.findall(r'^\| ([^|]+?) \| ([\d.]+) \[([\d.]+), ([\d.]+)\]', text, re.M)}
    return [(label, *rows[key]) for key, label in FORECASTERS]


def pieces(marks):
    """Runs of consecutive quarters. A missing quarter leaves a gap."""
    runs = []
    for k in sorted(marks):
        if runs and runs[-1][-1][0] == k - 1: runs[-1].append((k, marks[k]))
        else: runs.append([(k, marks[k])])
    return [r for r in runs if len(r) > 1]


def numbers():
    d = loans(); fine = [x for x in d if x['fell'] and x['healthy']]
    return dict(loans=len(d), healthy=sum(x['healthy'] for x in d), fell=len(fine), others=len(d) - len(fine),
                not_drawn=sum(not pieces(x['marks']) for x in d), above=sum(max(x['marks'].values()) > TOP for x in d))


def describe():
    n = numbers()
    return (f"Panel a: marks of {n['loans']} private loans as a percentage of cost, up to five quarters before the forecast date and, for those that fell, one quarter after. "
            f"{n['fell']} loans stood at 90 or more and were below 70 a quarter later. Panel b: AUC with 95% interval on the {n['healthy']} loans at 90 or more. "
            + '; '.join(f'{label} {a:.2f} [{lo:.2f}, {hi:.2f}]' for label, a, lo, hi in ranking()) + '.')


def draw(theme):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.font_manager import FontProperties
    face = lambda name: FontProperties(fname=os.path.join(LM_DIR, f'lmroman10-{name}.otf')); roman, italic, bold = face('regular'), face('italic'), face('bold')
    plt.rcParams.update({'svg.fonttype': 'path', 'svg.hashsalt': 'figure1', 'path.simplify': False}); c = THEMES[theme]; n = numbers(); size = 15
    word = lambda ax, x, y, s, color='ink', font=roman, size=size, **k: ax.text(x, y, s, fontproperties=font, fontsize=size, color=c[color], va='center', **k)
    fig = plt.figure(figsize=(8.8, 7.35)); a = fig.add_axes([.082, .560, .735, .392]); b = fig.add_axes([.282, .083, .535, .350])

    groups = [('other', 'other', .6, .35, lambda x: not x['fell']), ('low', 'low', .7, .5, lambda x: x['fell'] and not x['healthy']), ('fell', 'blue', 1.4, .95, lambda x: x['fell'] and x['healthy'])]
    data = loans()
    for z, (gid, color, width, alpha, keep) in enumerate(groups):
        a.add_collection(LineCollection([p for x in data if keep(x) for p in pieces(x['marks'])], colors=c[color], linewidths=width, alpha=alpha, zorder=2 + z, capstyle='round', joinstyle='round', gid=f'marks-{gid}'))
    a.axhline(70, color=c['soft'], lw=.8, ls=(0, (4, 3)), zorder=1); a.set(xlim=(-5.05, 1.05), ylim=(0, TOP), yticks=[0, 25, 50, 70, 100]); a.set_xticks(range(-5, 2), ['−5', '−4', '−3', '−2', '−1', '0', '+1'])
    a.set_xlabel('Quarters from the forecast date', fontproperties=roman, fontsize=size, color=c['ink']); a.set_ylabel('Mark (% of cost)', fontproperties=roman, fontsize=size, color=c['ink'])
    word(a, 1.17, 99, f"{n['others']} other loans", 'soft', size=13.5); word(a, 1.17, 70, 'deep markdown', 'soft', italic, 13.5); word(a, 1.17, 38, f"{n['fell']} loans at 90\nor more, then\nbelow 70", 'blue', size=13.5, linespacing=1.3)

    for i, (label, auc, lo, hi) in enumerate(ranking()):
        color = 'blue' if i == 0 else 'ink'
        b.errorbar(auc, -i, xerr=[[auc - lo], [hi - auc]], fmt='s' if i == 0 else 'o', ms=6, color=c[color], mfc=c[color] if i == 0 else c['page'], mew=1.2, lw=1.1, capsize=3, capthick=1.1)
        word(b, .272, -i, label, color, ha='right'); word(b, .955, -i, f'{auc:.2f}', color)
    b.axvline(.5, color=c['soft'], lw=.8, ls=(0, (4, 3)), zorder=0); b.set(xlim=(.29, .92), ylim=(-6.6, .6), yticks=[], xticks=[.3, .4, .5, .6, .7, .8, .9])
    b.set_xlabel('AUC with 95% interval (0.5 is guessing)', fontproperties=roman, fontsize=size, color=c['ink'])

    for ax in (a, b):
        ax.patch.set_visible(False)
        for s in ax.spines.values(): s.set_color(c['ink']); s.set_linewidth(.8)
        ax.tick_params(colors=c['ink'], direction='in', length=5, width=.8, top=True, right=ax is a, pad=6)
        for t in ax.get_xticklabels() + ax.get_yticklabels(): t.set_fontproperties(roman); t.set_fontsize(size - 1)
    for y, s in [(.962, '(a)'), (.443, '(b)')]: fig.text(0, y, s, fontproperties=bold, fontsize=size + 1, color=c['ink'], va='center')
    return fig, a


def reveal(svg, fig, ax):
    """Add the title and description, and draw the marks once from left to right with a short stop at the forecast date."""
    w, h = 72 * fig.get_figwidth(), 72 * fig.get_figheight(); box = ax.get_position(); x0, x1 = box.x0 * w, box.x1 * w; lo, hi = ax.get_xlim(); stop = (0 - lo) / (hi - lo)
    style = (f'<style>@keyframes draw{{0%{{transform:scaleX(0)}}62%,74%{{transform:scaleX({stop:.4f})}}100%{{transform:scaleX(1)}}}}#sweep{{transform-origin:{x0:.1f}px 0;animation:draw 3.2s .3s both linear}}'
             '@media (prefers-reduced-motion:reduce){#sweep{animation:none}}</style>'
             f'<clipPath id="shown"><rect id="sweep" x="{x0:.1f}" y="0" width="{x1 - x0:.1f}" height="{h:.1f}"/></clipPath>')
    svg = svg[svg.index('<svg'):]; end = svg.index('>') + 1; meta = svg.find('<metadata>')
    if meta > 0: svg = svg[:meta] + svg[svg.index('</metadata>') + 11:]
    svg = svg[:end - 1] + ' role="img" aria-labelledby="t d">' + f'<title id="t">Marks of the loans tested, and how each forecaster ranked them</title><desc id="d">{escape(describe())}</desc>' + style + svg[end:]
    return re.sub(r'<g id="(marks-\w+)">', r'<g id="\1" clip-path="url(#shown)">', svg)


def main():
    import io
    import matplotlib.pyplot as plt
    for theme in THEMES:
        fig, ax = draw(theme); buf = io.StringIO(); fig.savefig(buf, format='svg', transparent=True, metadata={'Date': None}); plt.close(fig)
        out = re.sub(r' d="[^"]*"', lambda m: re.sub(r'(\d+\.\d{2})\d+', r'\1', m.group()), reveal(buf.getvalue(), fig, ax))      # two decimals are enough for paths
        open(os.path.join(HERE, f'figure1-{theme}.svg'), 'w', encoding='utf-8').write(out); print(f'figure1-{theme}.svg', len(out) // 1024, 'kB')
    print(numbers())


if __name__ == '__main__': main()
