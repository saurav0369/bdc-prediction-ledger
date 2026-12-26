"""Every test with a bar set in advance, one mark each, from docs/scoreboard.csv."""
import csv, os
from svg import ROOT, Canvas, both

KINDS = [('passed', ('pass', 'shown')), ('passed, not blind', ('pass, not blind',)), ('no difference', ('no difference',)), ('failed', ('fail',))]


def tests():
    """Verdicts by claim, each as an index into KINDS, best first."""
    out = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'docs', 'scoreboard.csv'))):
        out.setdefault(r['claim'], []).append(next(k for k, (_, names) in enumerate(KINDS) if r['verdict'] in names))
    return {claim: sorted(v) for claim, v in out.items()}


def draw(theme):
    t = tests(); every = [k for v in t.values() for k in v]; count = lambda v: ', '.join(f'{v.count(k)} {name}' for k, (name, _) in enumerate(KINDS) if k in v)
    css = '@keyframes in{from{opacity:0}to{opacity:1}}' + ''.join(f'.m{i}{{animation:in .4s {.3 + .07 * i:.2f}s both}}' for i in range(12))
    c = Canvas(880, 392, theme, f'{len(every)} tests, each with a bar set in advance', f'In all: {count(every)}. ' + '. '.join(f'{claim}: {count(v)}' for claim, v in t.items()), css)
    c.text(20, 40, f'{len(every)} tests, each with a bar set in advance', 31, face='Display-Medium', track=-0.01); x = 27
    for k, (name, _) in enumerate(KINDS): glyph(c, x, 76, k); x += 17; x += c.text(x, 82, f'{every.count(k)} {name}', 20, 'soft') + 32
    for r, (claim, marks) in enumerate(t.items()):
        y = 134 + 46 * r; c.text(20, y, claim, 21)
        for i, k in enumerate(marks): glyph(c, 443 + 37 * i, y - 7, k, f'm{i}')
        if r: c.path(f'M20 {y - 31}H860', 'faint', 1)
    return c


def glyph(c, x, y, kind, cls=''):                 # shape carries the verdict, so colour is never the only cue
    if kind == 0: c.dot(x, y, 7.6, 'ink', cls=cls)
    elif kind == 1: c.dot(x, y, 6.8, None, 'ink', cls, width=1.8); c.dot(x, y, 3.2, 'ink', cls=cls)
    elif kind == 2: c.dot(x, y, 6.8, None, 'soft', cls, width=1.8)
    else: c.path(f'M{x - 6} {y - 6}l12 12M{x + 6} {y - 6}l-12 12', 'mark', 2.6, cls)


if __name__ == '__main__': both(draw, 'scoreboard')
