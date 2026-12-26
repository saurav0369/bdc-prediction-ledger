"""What is sealed, and when it will be scored. Dates and counts come from the manifests in ledger/."""
import json, os
from datetime import datetime, timedelta
from svg import ROOT, Canvas, both


def sealed():
    m = {k: json.load(open(os.path.join(ROOT, 'ledger', p))) for k, p in dict(r1='ledger_round1_manifest.json', r1c='round1c_full/manifest.json', r2='round2/manifest.json', r3='round3/manifest.json').items()}
    return {k: (datetime.fromisoformat(v['sealed_utc'][:19]), v['rows']) for k, v in m.items()}


def draw(theme):
    s = sealed(); day = lambda k: f'{s[k][0].day} {s[k][0]:%b}'; assert s['r2'][0].date() == s['r3'][0].date()
    stops = [(day('r1'), 'Round 1 sealed', f'{s["r1"][1]:,} names'), (day('r1c'), 'Round 1c sealed', f'{s["r1c"][1]:,} holdings'), (day('r3'), 'Rounds 2 and 3', f'{s["r3"][1]:,} names'),
             ('31 Dec', 'Quarter ends', ''), ('30 Apr 2027', 'Scored in public', 'at the latest')]
    x = [27, 200, 392, 578, 727]; y = 104
    css = '@keyframes go{0%{transform:translateX(0);opacity:0}8%,88%{opacity:1}100%{transform:translateX(' + str(x[4] - x[2]) + 'px);opacity:0}}'
    css += '.go{animation:go 6s infinite cubic-bezier(.4,0,.6,1)}@keyframes in{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}.in{stroke-dasharray:1;animation:in 1.6s .3s both cubic-bezier(.4,0,.2,1)}'
    c = Canvas(880, 196, theme, 'The sealed forecasts and when they are scored', '. '.join(' '.join(t).strip() for t in stops), css)
    c.text(20, 36, 'Sealed before the quarter ended', 31, face='Display-Medium', track=-0.01)
    c.path(f'M{x[2]} {y}H{x[4] - 9}', 'soft', 2, extra=' stroke-dasharray="2 7" stroke-linecap="round"'); c.path(f'M{x[0]} {y}H{x[2]}', 'ink', 2.4, 'in', extra=' pathLength="1"')
    c.dot(x[2], y, 4, 'mark', cls='go', style='opacity:0')
    for i, (when, what, more) in enumerate(stops):
        if i < 3: c.dot(x[i], y, 7)
        else: c.path(f'M{x[3]} {y - 9}v18', 'soft', 2) if i == 3 else (c.dot(x[i], y, 8, None, 'mark', width=2.6))
        c.text(x[i] - 7, y - 20, when, 19, 'soft'); c.text(x[i] - 7, y + 38, what, 20, face='-Medium'); c.text(x[i] - 7, y + 64, more, 19, 'soft') if more else None
    return c


if __name__ == '__main__': both(draw, 'timeline')
