"""The two charts of the front page, each for light and dark pages.

    ARCHIVO=fonts python figures/charts.py        # fonts/ holds archivo-400.ttf and archivo-500.ttf, free on Google Fonts

ranking: walk down each forecaster's list of the healthy-looking loans, riskiest first, and count the falls found so far.
         The lists are the ones behind the 3D pictures (spiral.py). Animated, unless the reader asks for reduced motion.
accuracy: how well each forecaster ranked all 400 loans, with 95% intervals, from results/fair_control/no_training_rule.md."""
import io, os, re, sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import spiral      # noqa: E402

THEMES = {'light': dict(ink='#1f2328', soft='#59636e', grid='#d8dee4', band='#eef1f6', model='#2f5bea', committee='#b8328a', analyst='#7d8590', fell='#f0531c'),
          'dark': dict(ink='#f0f6fc', soft='#9198a1', grid='#2f3742', band='#171d27', model='#6d8cff', committee='#e667b2', analyst='#9aa4af', fell='#ff6a33')}
LISTS = [('model', 'Data model'), ('committee', 'LLM committee'), ('analyst', 'Single LLM')]
ROWS = [('Data model', 'Data model', 'model'), ('120B committee', 'LLM committee, 120B', 'committee'), ('Current mark alone', "Lender's current mark", 'analyst'), ('Simple rule, no training', 'Simple rule, no training', 'analyst'),
        ('20B committee', 'LLM committee, 20B', 'committee'), ('120B analyst', 'Single LLM, 120B', 'committee'), ('20B analyst', 'Single LLM, 20B', 'committee'),
        ('120B analyst, base rate stated', '… told the base rate, 120B', 'committee'), ('20B analyst, base rate stated', '… told the base rate, 20B', 'committee')]


def accuracy():
    text = open(spiral.path('results/fair_control/no_training_rule.md'), encoding='utf-8').read(); text = text[text.index('## All 400 cases'):text.index('## Loans still marked')]
    rows = {m[0]: tuple(map(float, m[1:])) for m in re.findall(r'^\| ([^|]+?) \| ([\d.]+) \[([\d.]+), ([\d.]+)\]', text, re.M)}
    return [(label, *rows[key], color) for key, label, color in ROWS]


def found(who):
    """Share of the list checked, falls found so far, and the places of the falls."""
    o = spiral.order(who); n = len(o); hits = [i for i, x in enumerate(o) if x['fell']]; x, y = [0], [0]
    for k, i in enumerate(hits): x += [(i + 1) / n] * 2; y += [k, k + 1]
    return x + [1], y + [len(hits)], [(i + .5) / n for i in hits]


def describe(name):
    if name == 'ranking': return 'Three lists of the same loans, riskiest first, with the loans that fell marked, above the number of falls found while walking down each list. ' + ' '.join(f'{label}: {spiral.counts(who)[2]} of {spiral.counts(who)[1]} in the first fifth of the list.' for who, label in LISTS)
    return 'AUC with 95% interval on all 400 loans. ' + '; '.join(f'{label} {a:.2f} [{lo:.2f}, {hi:.2f}]' for label, a, lo, hi, _ in accuracy()) + '.'


def start(theme, size):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    plt.rcParams.update({'svg.fonttype': 'path', 'svg.hashsalt': 'charts', 'path.simplify': False}); fonts = {w: FontProperties(fname=os.path.join(os.environ.get('ARCHIVO', '.'), f'archivo-{w}.ttf')) for w in (400, 500)}
    fig = plt.figure(figsize=(size[0] / 72, size[1] / 72)); ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, size[0]), ylim=(size[1], 0)); ax.axis('off'); c = THEMES[theme]
    word = lambda x, y, s, size=21, color='ink', weight=400, **k: ax.text(x, y, s, fontproperties=fonts[weight], fontsize=size, color=c.get(color, color), va=k.pop('va', 'baseline'), **k)
    return fig, ax, c, word


def ranking(theme):
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Rectangle
    fig, ax, c, word = start(theme, (900, 758)); left, right = 34, 866; X = lambda s: left + s * (right - left)
    word(left, 34, 'Walk down each list and count the falls', 29, weight=500); word(left, 66, 'The same loans, riskiest first according to each forecaster. Orange marks a loan that fell.', 18.5, 'soft')
    top, bottom, most = 372, 716, spiral.counts('model')[1]; Y = lambda k: bottom - k / most * (bottom - top)
    ax.add_patch(Rectangle((X(0), 88), X(.2) - X(0), bottom - 88, color=c['band'], lw=0, zorder=0)); word(X(.1), bottom + 27, 'riskiest fifth', 18, 'soft', ha='center'); word(X(1), bottom + 27, 'end of the list', 18, 'soft', ha='right'); word(X(.6), bottom + 27, 'loans checked', 18, 'soft', ha='center')
    ax.plot([X(0), X(1)], [Y(0), Y(0)], color=c['soft'], lw=1, zorder=1); ax.plot([X(0), X(1)], [Y(0), Y(most)], color=c['soft'], lw=1.3, ls=(0, (2, 4)), zorder=1); word(X(.735), Y(17.4), 'guessing', 18, 'soft')
    for k in (7, 14, 21, 28): ax.plot([X(0), X(1)], [Y(k)] * 2, color=c['grid'], lw=.9, zorder=.5); word(X(1), Y(k) - 6, f'{k} falls found' if k == 28 else k, 17, 'soft', ha='right')
    for i, (who, label) in enumerate(LISTS):
        x, y, hits = found(who); h = 108 + 86 * i; word(X(0) + 2, h + 14, label, 20, who, 500)
        ax.add_patch(Rectangle((X(0), h + 24), X(1) - X(0), 32, color=c[who], alpha=.20, lw=0, zorder=1)); ax.add_collection(LineCollection([[(X(s), h + 24), (X(s), h + 56)] for s in hits], colors=c['fell'], linewidths=3.4, zorder=2, gid=f'draw-list-{who}'))
        ax.plot([X(s) for s in x], [Y(k) for k in y], color=c[who], lw=4 if who == 'model' else 3, solid_joinstyle='round', solid_capstyle='round', zorder=5 - i, gid=f'draw-line-{who}')
        n = spiral.counts(who)[2]; ax.plot(X(.2), Y(n), 'o', ms=13, color=c[who], zorder=8, gid=f'late-dot-{who}'); side = dict(x=X(.2) - 14, y=Y(n) - 9, ha='right') if i == 0 else dict(x=X(.2) + 13, y=Y(n) + 33, ha='left'); word(s=n, size=33, color=who, weight=500, zorder=9, gid=f'late-number-{who}', **side)
    ax.plot([X(0), X(0)], [132, bottom], color=c['ink'], lw=1.6, zorder=10, gid='sweep')
    return fig, X(0), X(1)


def chart(theme):
    fig, ax, c, word = start(theme, (900, 622)); data = accuracy(); X = lambda a: 330 + (a - .5) / .5 * 490; mark = next(r[1] for r in data if 'mark' in r[0])
    word(34, 34, "Only the trained model clearly beat the lender's own mark", 29, weight=500); word(34, 66, 'Ranking accuracy on all 400 loans (AUC, 95% interval). 0.5 is guessing.', 18.5, 'soft')
    for a in (.5, .6, .7, .8, .9, 1): ax.plot([X(a)] * 2, [96, 578], color=c['grid'], lw=.9, zorder=0); word(X(a), 608, f'{a:.1f}', 18, 'soft', ha='center')
    ax.plot([X(mark)] * 2, [96, 578], color=c['soft'], lw=1.4, ls=(0, (2, 4)), zorder=1)
    for i, (label, a, lo, hi, who) in enumerate(data):
        y = 126 + 53 * i; first = i == 0; ax.plot([X(lo), X(hi)], [y, y], color=c[who], lw=4 if first else 3, alpha=1 if first else .55, solid_capstyle='round', zorder=2); ax.plot(X(a), y, 'o', ms=17 if first else 13, color=c[who], zorder=3)
        word(306, y + 7, label, 20, 'ink' if first or who != 'analyst' else 'soft', 500 if first else 400, ha='right'); word(866, y + 7, f'{a:.2f}', 20, 'ink', 500 if first else 400, ha='right')
    return fig, None, None


def finish(name, theme, fig, x0, x1):
    import matplotlib.pyplot as plt
    buf = io.StringIO(); fig.savefig(buf, format='svg', transparent=True, metadata={'Date': None}); plt.close(fig); svg = buf.getvalue(); svg = svg[svg.index('<svg'):]
    svg = re.sub(r'<metadata>.*?</metadata>', '', svg, flags=re.S); extra = ''
    if x0 is not None:        # one loop: to the first fifth, a pause, to the end, a long look
        w = x1 - x0; still = '#sweep{opacity:0}'
        extra = ('<style>@keyframes open{0%,4%{transform:scaleX(0)}30%,46%{transform:scaleX(.2)}66%,100%{transform:scaleX(1)}}@keyframes run{0%,4%{transform:none;opacity:1}30%,46%{transform:translateX(' + f'{.2 * w:.1f}' + 'px);opacity:1}66%{transform:translateX(' + f'{w:.1f}' + 'px);opacity:1}69%,100%{transform:translateX(' + f'{w:.1f}' + 'px);opacity:0}}'
                 '@keyframes late{0%,29%{opacity:0}33%,97%{opacity:1}100%{opacity:0}}' + f'#window{{transform-origin:{x0 - 8:.1f}px 0;animation:open 11s infinite cubic-bezier(.4,0,.4,1)}}#sweep{{animation:run 11s infinite cubic-bezier(.4,0,.4,1)}}[id^=late]{{animation:late 11s infinite}}'
                 '@media (prefers-reduced-motion:reduce){#window,#sweep,[id^=late]{animation:none}' + still + '}</style>' + f'<clipPath id="open"><rect id="window" x="{x0 - 8:.1f}" y="0" width="{w + 16:.1f}" height="2000"/></clipPath>')
        svg = re.sub(r'<g id="(draw-[\w-]+)"', r'<g clip-path="url(#open)" id="\1"', svg)
    head = re.match(r'<svg[^>]*>', svg).group(); svg = head[:-1] + f' role="img" aria-labelledby="t d"><title id="t">{escape(name)}</title><desc id="d">{escape(describe(name))}</desc>' + extra + svg[len(head):]
    svg = re.sub(r' d="[^"]*"', lambda m: re.sub(r'(\d+\.\d)\d+', r'\1', m.group()), svg); open(os.path.join(HERE, f'{name}-{theme}.svg'), 'w', encoding='utf-8').write(svg); print(name, theme, len(svg) // 1024, 'kB')


if __name__ == '__main__':
    for theme in THEMES:
        finish('ranking', theme, *ranking(theme)); finish('accuracy', theme, *chart(theme))
