"""Figure 1 of the results page: the marks of the loans tested, and how well each forecaster ranked those that still looked healthy.

    ARCHIVO=path/to/folder python figures/figure1.py

Everything is read from the repository's result files. Same colours as the 3D pictures (spiral.py): blue to magenta for the
loans that held, orange for the ones that fell. The falls are drawn once from left to right, unless the reader asks for
reduced motion; the still picture is the finished figure. ARCHIVO is a folder with archivo-400.ttf and archivo-500.ttf."""
import csv, json, os, re
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PAGE, INK, SOFT, GRID, FELL, MODEL, HELD = '#07070f', '#ffffff', '#a3a5c4', '#2a2b45', '#ff4d1c', '#ffffff', ('#4b6bff', '#e0429a')
RUN = '#123456'                                             # stands for the running colour from HELD[0] to HELD[1] until the file is written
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


def draw():
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.font_manager import FontProperties
    regular, medium = (FontProperties(fname=os.path.join(os.environ.get('ARCHIVO', '.'), f'archivo-{w}.ttf')) for w in (400, 500))
    plt.rcParams.update({'svg.fonttype': 'path', 'svg.hashsalt': 'figure1', 'path.simplify': False}); n = numbers(); data = loans()
    fig = plt.figure(figsize=(12.8, 11.6), facecolor=PAGE); a = fig.add_axes([.055, .530, .755, .380]); b = fig.add_axes([.300, .070, .510, .320])
    word = lambda x, y, s, size=17, color=INK, font=regular, ax=None, **k: (ax.text if ax else fig.text)(x, y, s, fontproperties=font, fontsize=size, color=color, va=k.pop('va', 'center'), **k)

    held = [p for x in data if not (x['fell'] and x['healthy']) for p in pieces(x['marks'])]
    a.add_collection(LineCollection(held, colors=RUN, linewidths=.9, alpha=.42, zorder=2, capstyle='round', joinstyle='round'))
    fell = [p for x in data if x['fell'] and x['healthy'] for p in pieces(x['marks'])]
    for gid, width, alpha in [('glow', 9, .10), ('soft', 4.5, .16), ('line', 1.4, 1)]: a.add_collection(LineCollection(fell, colors=FELL, linewidths=width, alpha=alpha, zorder=3, capstyle='round', joinstyle='round', gid=f'marks-{gid}'))
    for y in (0, 25, 50, 100): a.axhline(y, color=GRID, lw=.8, zorder=0); word(-5.09, y, y, 15, SOFT, ax=a, ha='right')
    a.axhline(70, color=INK, lw=1, ls=(0, (2, 4)), zorder=1); word(-5.09, 70, '70', 15, INK, ax=a, ha='right'); a.set(xlim=(-5, 1), ylim=(0, TOP)); a.axis('off')
    for x, t in zip(range(-5, 2), ['−5', '−4', '−3', '−2', '−1', 'forecast', '+1 quarter']): word(x, -9, t, 15, SOFT, ax=a, ha='left' if x == -5 else 'center')
    word(1.07, 99, f"{n['others']} other loans", 17, '#d884c4', ax=a); word(1.07, 70, '70% of cost', 17, ax=a); word(1.07, 40, f"{n['fell']} loans that\nlooked healthy,\nthen fell", 17, FELL, medium, ax=a, linespacing=1.35)
    word(.018, .962, 'a', 24, font=medium); word(.055, .962, 'What lenders said each loan was worth, % of cost', 24, font=medium)

    for i, (label, auc, lo, hi) in enumerate(ranking()):
        first = i == 0; color = INK if first else '#8f93d9'
        b.plot([lo, hi], [-i, -i], color=color, lw=2.2 if first else 1.6, solid_capstyle='round', zorder=2); b.plot(auc, -i, 'o', ms=13 if first else 10, color=color, zorder=3)
        word(.262, -i, label, 18, INK if first else '#c9cbe8', medium if first else regular, b, ha='right'); word(.955, -i, f'{auc:.2f}', 18, INK if first else '#c9cbe8', medium if first else regular, b)
    for x in (.3, .4, .6, .7, .8, .9): b.axvline(x, color=GRID, lw=.8, zorder=0); word(x, -7.15, f'{x:.1f}', 15, SOFT, ax=b, ha='center')
    b.axvline(.5, color=INK, lw=1, ls=(0, (2, 4)), zorder=1); word(.5, -7.15, '0.5 guessing', 15, INK, ax=b, ha='center'); b.set(xlim=(.29, .92), ylim=(-6.6, .6)); b.axis('off')
    word(.018, .437, 'b', 24, font=medium); word(.055, .437, f"Ranking accuracy on the {n['healthy']} healthy-looking loans, AUC", 24, font=medium)
    return fig, a


def reveal(svg, fig, ax):
    """Add the title and description, and draw the falls once from left to right with a short stop at the forecast date."""
    w, h = 72 * fig.get_figwidth(), 72 * fig.get_figheight(); box = ax.get_position(); x0, x1 = box.x0 * w, box.x1 * w; lo, hi = ax.get_xlim(); stop = (0 - lo) / (hi - lo)
    style = (f'<style>@keyframes draw{{0%{{transform:scaleX(0)}}62%,74%{{transform:scaleX({stop:.4f})}}100%{{transform:scaleX(1.02)}}}}#sweep{{transform-origin:{x0:.1f}px 0;animation:draw 3.2s .3s both linear}}'
             '@media (prefers-reduced-motion:reduce){#sweep{animation:none}}</style>'
             f'<linearGradient id="held" gradientUnits="userSpaceOnUse" x1="{x0:.1f}" y1="0" x2="{x1:.1f}" y2="0"><stop stop-color="{HELD[0]}"/><stop offset="1" stop-color="{HELD[1]}"/></linearGradient>'
             f'<clipPath id="shown"><rect id="sweep" x="{x0:.1f}" y="0" width="{x1 - x0:.1f}" height="{h:.1f}"/></clipPath>')
    svg = svg[svg.index('<svg'):].replace(RUN, 'url(#held)'); end = svg.index('>') + 1; meta = svg.find('<metadata>')
    if meta > 0: svg = svg[:meta] + svg[svg.index('</metadata>') + 11:]
    svg = svg[:end - 1] + ' role="img" aria-labelledby="t d"><title id="t">Marks of the loans tested, and how each forecaster ranked them</title>' + f'<desc id="d">{escape(describe())}</desc>' + style + svg[end:]
    return re.sub(r'<g id="(marks-\w+)">', r'<g id="\1" clip-path="url(#shown)">', svg)


def main():
    import io
    import matplotlib.pyplot as plt
    fig, ax = draw(); buf = io.StringIO(); fig.savefig(buf, format='svg', facecolor=PAGE, metadata={'Date': None})
    if os.environ.get('CHECK'): fig.savefig(os.environ['CHECK'], dpi=90, facecolor=PAGE)
    plt.close(fig); out = re.sub(r' d="[^"]*"', lambda m: re.sub(r'(\d+\.\d)\d+', r'\1', m.group()), reveal(buf.getvalue(), fig, ax))      # one decimal is enough for paths
    open(os.path.join(HERE, 'figure1.svg'), 'w', encoding='utf-8').write(out); print('figure1.svg', len(out) // 1024, 'kB', numbers())


if __name__ == '__main__': main()
